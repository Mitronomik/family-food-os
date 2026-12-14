"""Generate one internal DRAFT from current Household schedules and qualified lunch options."""

import json
from collections import Counter
from collections.abc import Mapping
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from decimal import Decimal, localcontext
from types import MappingProxyType
from uuid import UUID, uuid4

from app.domain.composite_lunch_selection import (
    LunchSelection,
    LunchSelectionStatus,
    select_initial_lunch,
)
from app.domain.errors import DomainValidationError
from app.domain.initial_admission_projection import member_snapshot_digest
from app.domain.initial_admission_receipt import (
    InitialAdmissionReceiptError,
    read_initial_receipt,
)
from app.domain.initial_week_schedule import (
    AcceptedScheduleError,
    ordered_accepted_slots,
)
from app.domain.meal_plans import (
    HouseholdMealEvent,
    MealPlan,
    MealPlanDetail,
    MealPlanMemberReferenceMethodologyPin,
    MealPlanMemberSelection,
    MealPlanStatus,
    MealSourceKind,
    MemberMealPatternSelectionDetail,
    Serving,
    validate_complete_plan,
)
from app.domain.nutrition_config import calculation_context
from app.domain.nutrition_targets import calculate_member_reference_target
from app.services.culinary_lunch import SelectedRole, qualify_culinary_options
from app.services.initial_admission_history import (
    HistoricalPin,
    InitialAdmissionHistoryInvalid,
    InitialAdmissionHistoryUnavailable,
    verify_historical_admission,
)
from app.services.initial_week_pool import slot_pool_projection, verify_scored_pools
from app.services.initial_week_qualification import (
    CurrentAdmissionUnavailable,
    InitialMemberScope,
    InitialWeekSlot,
    current_receipt,
    hold_current_admission,
)
from app.services.initial_week_recipe_facts import (
    validate_initial_assignments,
    validate_initial_options,
)
from app.services.meal_plan_composition_admission import (
    _effective_foods,
    validate_diagnostic_components,
)
from app.services.meal_plan_composition_revisions import materialize_composition
from app.services.meal_plan_contracts import MealPlanPersistenceConflictError
from app.services.meal_plans import pin_member_reference
from app.services.reference_methodology import (
    BASELINE_NUTRITION_CONFIG_VERSION,
    RUSSIAN_GROUP_REFERENCE_VERSION,
    ReferenceMethodologyUnsupportedError,
    validate_russian_group_reference_applicability,
)

PLANNER_VERSION = "initial-composite-lunch-v1"
CONFIG_VERSION = "initial-composite-week-v1"


class InitialSlotUnavailable(CurrentAdmissionUnavailable):
    """Keep structured diagnostics without embedding source or member data in the message."""

    def __init__(self, slot: InitialWeekSlot, selection: LunchSelection):
        self.day = slot.day
        self.position = slot.position
        self.status = selection.status
        self.reasons = selection.reasons
        messages = {
            LunchSelectionStatus.INVALID_INPUT: "Проверьте исходные данные для подбора.",
            LunchSelectionStatus.UNSUPPORTED_ROLE: "Этот вид приёма пищи пока не поддерживается.",
            LunchSelectionStatus.UNSUPPORTED_REPRESENTATION: "Такой состав приёма пищи пока не поддерживается.",
            LunchSelectionStatus.SEARCH_LIMIT: "Достигнут предел перебора вариантов.",
            LunchSelectionStatus.INFEASIBLE: "Нет сочетания, подходящего всем участникам.",
            LunchSelectionStatus.MISSING_EVIDENCE: "Недостаточно данных для подтверждения варианта.",
        }
        message = messages.get(self.status, "Не удалось подобрать вариант.")
        if self.reasons == ("NO_QUALIFIED_STRUCTURE",):
            message = "Источник не предоставил ни одного подтверждённого варианта."
        elif self.reasons == ("CULINARY_EVIDENCE_UNAVAILABLE",):
            message = "Не удалось подтвердить применимость кулинарного правила."
        super().__init__(f"{self.day:%d.%m.%Y}, приём пищи №{self.position}. {message}")


@dataclass(frozen=True)
class _MemberInputs:
    selection: MemberMealPatternSelectionDetail
    reference_pin: MealPlanMemberReferenceMethodologyPin
    daily_kcal: Decimal
    receipt_row: dict


def _target(code, unit, value):
    return {
        "code": code,
        "period": "DAY",
        "unit": unit,
        "value": None if value is None else format(value, ".6f"),
    }


def _member_inputs(scope, plan, person, stored, extra, russian_reference_tables):
    household, member = plan.household_id, person.id
    selection = scope.selections.get_current(household, member)
    method = scope.reference_methodologies.get_current(household, member)
    if (
        selection is None
        or method is None
        or selection.selection.household_id != household
        or selection.selection.member_id != member
        or method.household_id != household
        or method.member_id != member
        or max(selection.selection.accepted_at, method.accepted_at, person.updated_at)
        > plan.created_at
        or method.nutrition_config_version != BASELINE_NUTRITION_CONFIG_VERSION
        or method.group_reference_methodology_version
        not in (None, RUSSIAN_GROUP_REFERENCE_VERSION)
    ):
        raise CurrentAdmissionUnavailable(
            "Отсутствует применимое расписание или методика участника."
        )
    if method.group_reference_methodology_version is not None:
        validate_russian_group_reference_applicability(
            person,
            reference_date=plan.week_start,
            methodology_version=method.group_reference_methodology_version,
            russian_reference_tables=russian_reference_tables,
        )
    target = calculate_member_reference_target(person, as_of_date=plan.week_start)
    if (
        target.reference_energy_kcal is None
        or target.config.version != method.nutrition_config_version
    ):
        raise CurrentAdmissionUnavailable("Энергетическая цель участника недоступна.")
    targets = [
        _target("ENERGY_KCAL", "kcal", target.reference_energy_kcal),
        _target("FIBER_AI", "g", target.fiber_ai_g),
    ]
    for code, amounts in (
        ("PROTEIN", target.protein),
        ("FAT", target.fat),
        ("CARBOHYDRATE", target.carbohydrate),
    ):
        targets.append(
            _target(code + "_MIN", "g", None if amounts is None else amounts.min_g)
        )
        targets.append(
            _target(code + "_MAX", "g", None if amounts is None else amounts.max_g)
        )
    return _MemberInputs(
        selection,
        pin_member_reference(plan.id, person, method),
        target.reference_energy_kcal,
        {
            "member_id": str(member),
            "selection_id": str(selection.selection.id),
            "methodology_id": str(method.id),
            "stored": sorted(map(str, stored)),
            "additional": sorted(map(str, extra)),
            "targets": targets,
        },
    )


def _meal_target(person, day, role, occurrence, position):
    opportunities = person.selection.opportunities_for_weekday(day.isoweekday())
    slots = [slot for slot in opportunities if slot.role is role]
    share = slots[occurrence - 1].energy_share
    if share is None or share <= 0:
        raise CurrentAdmissionUnavailable("Доля энергии для приёма пищи не определена.")
    with localcontext(calculation_context()):
        amount = person.daily_kcal * share
    person.receipt_row["targets"].append(
        {
            "code": "ENERGY_KCAL",
            "period": "MEAL",
            "unit": "kcal",
            "day": day.isoformat(),
            "event_position": position,
            "value": format(amount, ".12f"),
        }
    )
    return amount


class InitialCompositeWeekService:
    def __init__(
        self,
        write_scope_factory,
        catalogue_scope_factory,
        nutrition,
        authority,
        *,
        clock=None,
        id_factory=uuid4,
        russian_reference_tables=None,
    ):
        self._write = write_scope_factory
        self._catalogue = catalogue_scope_factory
        self._nutrition = nutrition
        self._authority = authority
        self._clock = clock or (lambda: datetime.now(UTC))
        self._id = id_factory
        self._russian_tables = russian_reference_tables

    def _select_slot(self, plans, catalogue, epoch, slot, cache):
        try:
            options = epoch.options_for_slot(slot)
        except OSError as exc:
            raise CurrentAdmissionUnavailable(
                "Недоступен источник вариантов приёма пищи."
            ) from exc
        validate_initial_options(
            plans, catalogue, self._nutrition, options, cache=cache
        )
        scored_pool = slot_pool_projection(slot, options)
        try:
            eligible, culinary_evidence = qualify_culinary_options(epoch, slot, options)
        except (
            AttributeError,
            KeyError,
            TypeError,
            ValueError,
            RecursionError,
            OSError,
        ) as exc:
            raise CurrentAdmissionUnavailable(
                "Не подтверждены редакция кулинарного правила, участник или форма блюда."
            ) from exc

        def rank(pool, open_evidence=()):
            return select_initial_lunch(
                plan_id=slot.plan_id,
                event_id=slot.event_id,
                role=slot.role,
                member_ids=slot.member_ids,
                targets_kcal=slot.targets_kcal,
                options=pool,
                open_evidence=open_evidence,
                exclusions_by_member=slot.exclusions_by_member,
            )

        narrowed = eligible != options
        selected = rank(
            eligible, ("CULINARY_EVIDENCE_UNAVAILABLE",) if narrowed else ()
        )
        # Bind a fallback which changes the winning assignment to the source's
        # independently archived candidate edition. An irrelevant withdrawn offer
        # need not invalidate an identical, still-qualified Shopping result.
        if (
            narrowed
            and selected.status is LunchSelectionStatus.PROPOSED
            and selected != rank(options)
        ):
            scored_pool["culinary_scored_options"] = slot_pool_projection(
                slot, eligible
            )["options"]
        if selected.status is not LunchSelectionStatus.PROPOSED:
            raise InitialSlotUnavailable(slot, selected)
        reference = selected.evidence_pins[0]
        return (
            selected,
            scored_pool,
            SelectedRole(reference, culinary_evidence.get(reference)),
        )

    def _build(
        self,
        scope,
        catalogue,
        epoch,
        household,
        week,
        additional,
        *,
        saved_receipt=None,
    ):
        if not isinstance(epoch.policy, HistoricalPin) or not isinstance(
            epoch.candidates, HistoricalPin
        ):
            raise CurrentAdmissionUnavailable(
                "Отсутствуют закреплённые версии политики или кандидатов."
            )
        policy, candidates = asdict(epoch.policy), asdict(epoch.candidates)
        plan = MealPlan(
            self._id(),
            household,
            week,
            1,
            MealPlanStatus.DRAFT,
            CONFIG_VERSION,
            None,
            self._clock(),
        )
        people = sorted(
            (p for p in scope.members.list_members(household) if p.active),
            key=lambda p: p.id.hex,
        )
        ids = frozenset(p.id for p in people)
        if not ids or not isinstance(additional, Mapping) or not set(additional) <= ids:
            raise CurrentAdmissionUnavailable(
                "Участники или дополнительные исключения не соответствуют семье."
            )
        stored = scope.read_member_exclusions(household_id=household, member_ids=ids)
        if set(stored) != ids:
            raise CurrentAdmissionUnavailable(
                "Сохранённые исключения участников недоступны."
            )
        effective = _effective_foods(scope.plans, stored, additional, None)
        members = {
            p.id: _member_inputs(
                scope,
                plan,
                p,
                stored[p.id],
                additional.get(p.id, frozenset()),
                self._russian_tables,
            )
            for p in people
        }
        selections = tuple(m.selection for m in members.values())
        member_scopes = {
            member: InitialMemberScope(
                person.selection.selection.id,
                person.reference_pin.reference_methodology_selection_id,
                member_snapshot_digest(person.reference_pin),
                tuple(
                    (r["code"], r["unit"], r["value"])
                    for r in person.receipt_row["targets"]
                ),
            )
            for member, person in members.items()
        }
        ordered = ordered_accepted_slots(
            household_id=household, week_start=week, selections=selections
        )
        events, servings, compositions = [], [], []
        positions = Counter()
        cache = {}
        selected_pins = {}
        scored_slots = []
        for day, role, occurrence, attending in ordered:
            positions[day] += 1
            position = positions[day]
            targets = {
                m: _meal_target(members[m], day, role, occurrence, position)
                for m in attending
            }
            slot = InitialWeekSlot(
                plan.id,
                self._id(),
                day,
                position,
                occurrence,
                role,
                attending,
                MappingProxyType(targets),
                MappingProxyType({m: effective[m] for m in attending}),
                MappingProxyType({m: member_scopes[m] for m in attending}),
            )
            selected, scored_pool, selected_role = self._select_slot(
                scope.plans, catalogue, epoch, slot, cache
            )
            scored_slots.append(scored_pool)
            selected_pins[day.isoformat(), position] = selected_role
            kind = MealSourceKind.COOK_RECIPE
            if selected.proposal is not None:
                kind = MealSourceKind.COOK_COMPOSITION
                compositions.append(
                    materialize_composition(
                        selected.proposal,
                        selected.rule,
                        event_id=slot.event_id,
                        created_at=plan.created_at,
                        id_factory=self._id,
                    )
                )
            else:
                servings.extend(
                    Serving(
                        self._id(),
                        slot.event_id,
                        s.member_id,
                        s.portion_servings,
                        plan.created_at,
                    )
                    for s in selected.standalone_servings
                )
            events.append(
                HouseholdMealEvent(
                    slot.event_id,
                    plan.id,
                    day,
                    position,
                    role,
                    kind,
                    selected.standalone_recipe_version_id,
                    None,
                    plan.created_at,
                )
            )
        if not compositions:
            raise CurrentAdmissionUnavailable(
                "В новой неделе отсутствует допущенный составной приём пищи."
            )
        detail = MealPlanDetail(
            plan,
            tuple(
                MealPlanMemberSelection(plan.id, m, p.selection.selection.id)
                for m, p in members.items()
            ),
            tuple(events),
            tuple(servings),
            tuple(p.reference_pin for p in members.values()),
            tuple(compositions),
        )
        validate_complete_plan(detail, {s.selection.id: s for s in selections})
        validate_diagnostic_components(
            scope.plans,
            detail,
            stored=stored,
            additional_ids=additional,
            additional_codes=None,
            allergen_codes=None,
        )
        validate_initial_assignments(scope.plans, detail, effective=effective)
        inputs = {
            "planner_version": PLANNER_VERSION,
            "config_version": CONFIG_VERSION,
            "canonical_version": 1,
            "household_id": str(household),
            "week_start": week.isoformat(),
            "members": [p.receipt_row for p in members.values()],
            "policy": policy,
            "candidates": candidates,
        }
        receipt = current_receipt(detail, inputs, epoch, selected_pins)
        original = verify_historical_admission(detail, receipt, self._authority)
        verify_scored_pools(
            original.content, scored_slots, same_saved_receipt=receipt == saved_receipt
        )
        return detail, receipt

    @contextmanager
    def hold_current_shopping_admission(self, scope, plan: MealPlanDetail):
        """Recheck a fresh plan in the Shopping reservation and hold its source through commit."""
        catalogue = getattr(scope, "admission_catalogue", None)
        if (
            not callable(getattr(self._authority, "hold_current", None))
            or catalogue is None
        ):
            raise CurrentAdmissionUnavailable(
                "Текущий источник или транзакционный каталог для покупки недоступен."
            )
        household, week = plan.plan.household_id, plan.plan.week_start
        with hold_current_admission(self._authority, household, week) as epoch:
            stored = scope.plans.get_initial_admission_receipt(household, plan.plan.id)
            if stored is None:
                raise CurrentAdmissionUnavailable(
                    "Отсутствует основание первичной недели."
                )
            # The repository authenticates the archive. Bind that receipt to the
            # exact persisted graph which Shopping will use for demand.
            try:
                bound = read_initial_receipt(
                    plan, stored.payload_json, stored.payload_sha256
                )
            except InitialAdmissionReceiptError as exc:
                raise InitialAdmissionHistoryInvalid(
                    "Основание не соответствует назначениям первичной недели."
                ) from exc
            if bound != stored:
                raise InitialAdmissionHistoryInvalid(
                    "Дайджесты основания первичной недели расходятся."
                )
            inputs = json.loads(stored.payload_json)["inputs"]
            additional = {
                UUID(row["member_id"]): frozenset(
                    UUID(item) for item in row["additional"]
                )
                for row in inputs["members"]
            }
            try:
                _, rebuilt = self._build(
                    scope,
                    catalogue,
                    epoch,
                    household,
                    week,
                    additional,
                    saved_receipt=stored,
                )
            except CurrentAdmissionUnavailable:
                raise
            except (
                AcceptedScheduleError,
                DomainValidationError,
                InitialAdmissionReceiptError,
                InitialAdmissionHistoryInvalid,
                InitialAdmissionHistoryUnavailable,
                MealPlanPersistenceConflictError,
                ReferenceMethodologyUnsupportedError,
            ) as exc:
                raise CurrentAdmissionUnavailable(
                    "Текущее основание назначений первичной недели не подтверждено."
                ) from exc
            if rebuilt != stored:
                raise CurrentAdmissionUnavailable(
                    "Изменились условия допуска или назначения первичной недели."
                )
            yield

    def generate(
        self, *, household_id: UUID, week_start: date, additional_exclusions=None
    ) -> MealPlanDetail:
        if self._authority is None:
            raise CurrentAdmissionUnavailable(
                "Действующий источник допуска первичной недели отсутствует."
            )
        if (
            type(week_start) is not date
            or week_start.isoweekday() != 1
            or not isinstance(household_id, UUID)
            or household_id.version != 4
        ):
            raise CurrentAdmissionUnavailable("Некорректная семья или начало недели.")
        if additional_exclusions is not None and not isinstance(
            additional_exclusions, Mapping
        ):
            raise CurrentAdmissionUnavailable(
                "Некорректное представление дополнительных исключений."
            )
        additional = dict(additional_exclusions or {})
        try:
            return self._generate(household_id, week_start, additional)
        except (
            InitialAdmissionReceiptError,
            AcceptedScheduleError,
            DomainValidationError,
            ReferenceMethodologyUnsupportedError,
        ) as exc:
            raise CurrentAdmissionUnavailable(
                "Проверка условий первичной недели не пройдена."
            ) from exc

    def _generate(self, household_id, week_start, additional):
        # Both planning and downstream current use lock SQLite before the source.
        # The source owner must prevent revocation until commit actually returns.
        with (
            self._write() as scope,
            hold_current_admission(self._authority, household_id, week_start) as epoch,
        ):
            existing = scope.plans.get_current(household_id, week_start)
            old = (
                scope.plans.get_initial_admission_receipt(
                    household_id, existing.plan.id
                )
                if existing is not None
                else None
            )
            with self._catalogue() as catalogue:
                detail, receipt = self._build(
                    scope,
                    catalogue,
                    epoch,
                    household_id,
                    week_start,
                    additional,
                    saved_receipt=old,
                )
            if existing is not None:
                if old != receipt:
                    raise MealPlanPersistenceConflictError(
                        "Эта неделя уже занята другой операцией."
                    )
                return existing
            persisted = scope.plans._insert_validated_initial_detail(detail, receipt)
            scope.commit()
            return persisted
