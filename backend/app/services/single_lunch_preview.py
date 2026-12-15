"""Read-only, source-pinned selection of one scheduled lunch."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from types import MappingProxyType, SimpleNamespace
from uuid import UUID, uuid4

from app.domain.composite_lunch_selection import (
    LunchSelectionStatus,
    select_initial_lunch,
)
from app.domain.errors import DomainValidationError
from app.domain.initial_admission_projection import member_snapshot_digest
from app.domain.initial_admission_receipt import HistoricalMaterial, HistoricalPin
from app.domain.initial_week_schedule import (
    AcceptedScheduleError,
    ordered_accepted_slots,
)
from app.domain.meal_patterns import MealRole
from app.domain.nutrient_vector import NutrientVectorUnavailableError
from app.domain.recipe_nutrition_v2 import REGISTRY_VERSION, CanonicalNutrientAmount
from app.services.culinary_lunch import (
    CHICKEN_POTATO,
    PITTA_LUNCH,
    SelectedRole,
    qualify_culinary_options,
)
from app.services.initial_composite_week import (
    PLANNER_VERSION,
    _meal_target,
    _member_inputs,
)
from app.services.initial_week_pool import (
    _canonical,
    _unique_pairs,
    slot_pool_projection,
)
from app.services.initial_week_qualification import (
    CurrentAdmissionUnavailable,
    CurrentDecision,
    InitialMemberScope,
    InitialWeekSlot,
)
from app.services.initial_week_recipe_facts import (
    validate_active_assignments,
    validate_initial_options,
)
from app.services.meal_plan_composition_admission import _effective_foods
from app.services.meal_plan_contracts import (
    MealPlanIngredientResolutionError,
    MealPlanPersistenceConflictError,
)
from app.services.reference_methodology import ReferenceMethodologyUnsupportedError


class PreviewFailure(StrEnum):
    INVALID = "INVALID"
    UNSUPPORTED = "UNSUPPORTED"
    NO_SOURCE = "NO_SOURCE"
    BUSY = "BUSY"
    EVIDENCE = "EVIDENCE"
    EDITION = "EDITION"
    SEARCH_LIMIT = "SEARCH_LIMIT"
    INFEASIBLE = "INFEASIBLE"


_MESSAGES = {
    PreviewFailure.INVALID: "Проверьте исходные данные для подбора.",
    PreviewFailure.UNSUPPORTED: "Этот вид приёма пищи пока не поддерживается.",
    PreviewFailure.NO_SOURCE: "Нет подтверждённых данных для подбора обеда.",
    PreviewFailure.BUSY: "Источник занят, повторите подбор позже.",
    PreviewFailure.EVIDENCE: "Недостаточно данных для подтверждения варианта.",
    PreviewFailure.EDITION: "Основания подбора расходятся с текущей редакцией.",
    PreviewFailure.SEARCH_LIMIT: "Достигнут предел перебора вариантов.",
    PreviewFailure.INFEASIBLE: "Нет сочетания, подходящего всем участникам.",
}


class LunchPreviewUnavailable(CurrentAdmissionUnavailable):
    def __init__(self, reason, *, stage, location=None):
        self.reason = reason
        self.stage = stage
        self.day, self.position = location or (None, None)
        prefix = (
            ""
            if location is None
            else f"{self.day:%d.%m.%Y}, приём пищи №{self.position}. "
        )
        super().__init__(prefix + _MESSAGES[reason])


@dataclass(frozen=True)
class PreviewPortion:
    member_id: UUID
    component_position: int
    course: str
    recipe_version_id: UUID
    factor: Decimal
    edible_mass_g: Decimal


@dataclass(frozen=True)
class PreviewNutrition:
    member_id: UUID
    edible_mass_g: Decimal
    target_kcal: Decimal
    deviation_kcal: Decimal
    amounts: tuple[tuple[CanonicalNutrientAmount, str], ...]


@dataclass(frozen=True)
class LunchPreview:
    day: date
    position: int
    portions: tuple[PreviewPortion, ...]
    batch_factors: tuple[tuple[UUID, Decimal], ...]
    nutrition: tuple[PreviewNutrition, ...]
    planner_version: str
    policy: HistoricalPin
    candidates: HistoricalPin
    member_scopes: tuple[tuple[UUID, InitialMemberScope], ...]
    bases: tuple[HistoricalPin, ...]


def _json_bytes(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def _scope_document(household, week, slot, *, rule=PITTA_LUNCH):
    return _canonical(
        {
            "household": household,
            "week": week.isoformat(),
            "day": slot.day.isoformat(),
            "position": slot.position,
            "occurrence": slot.occurrence,
            "role": slot.role,
            "class": (rule.code, rule.version),
            "planner_version": PLANNER_VERSION,
            "members": {
                member: {
                    "selection": snapshot.selection_id,
                    "method": snapshot.methodology_id,
                    "profile": snapshot.profile_digest,
                    "target_kcal": slot.targets_kcal[member],
                    "excluded": slot.exclusions_by_member[member],
                }
                for member, snapshot in slot.member_scopes.items()
            },
        }
    )


def _verified_json(material, pin):
    if not _same(material, pin):
        raise ValueError("Material does not reproduce its committed edition")
    return json.loads(material.content, object_pairs_hook=_unique_pairs)


def _same(material, pin):
    return (
        isinstance(material, HistoricalMaterial)
        and isinstance(pin, HistoricalPin)
        and all(isinstance(s, str) and s.strip() for s in (pin.id, pin.revision))
        and material.matches(pin)
    )


def _id(value):
    return isinstance(value, UUID) and value.version == 4


def _read_slot(scope, household, week, day, position, additional, clock, tables):
    people = {p.id: p for p in scope.members.list_members(household) if p.active}
    selections = tuple(scope.selections.get_current(household, i) for i in people)
    ordered = ordered_accepted_slots(
        household_id=household, week_start=week, selections=selections
    )
    daily = tuple(x for x in ordered if x[0] == day)
    if position > len(daily):
        raise LunchPreviewUnavailable(PreviewFailure.INVALID, stage="schedule")
    _, role, occurrence, attending = daily[position - 1]
    location = day, position
    if role is not MealRole.LUNCH:
        raise LunchPreviewUnavailable(
            PreviewFailure.UNSUPPORTED, stage="schedule", location=location
        )
    if not set(additional) <= set(attending):
        raise LunchPreviewUnavailable(
            PreviewFailure.INVALID, stage="recipients", location=location
        )
    stored = {i: scope.members.list_excluded_food_ids(household, i) for i in attending}
    try:
        effective = _effective_foods(scope.plans, stored, additional, None)
        identity = SimpleNamespace(
            household_id=household, week_start=week, id=uuid4(), created_at=clock()
        )
        targets, profiles = {}, {}
        for member in attending:
            current = _member_inputs(
                scope,
                identity,
                people[member],
                stored[member],
                additional.get(member, frozenset()),
                tables,
            )
            profiles[member] = InitialMemberScope(
                current.selection.selection.id,
                current.reference_pin.reference_methodology_selection_id,
                member_snapshot_digest(current.reference_pin),
                tuple(
                    (r["code"], r["unit"], r["value"])
                    for r in current.receipt_row["targets"]
                ),
            )
            targets[member] = _meal_target(current, day, role, occurrence, position)
    except (
        CurrentAdmissionUnavailable,
        MealPlanIngredientResolutionError,
        ReferenceMethodologyUnsupportedError,
    ) as exc:
        raise LunchPreviewUnavailable(
            PreviewFailure.EVIDENCE, stage="recipients", location=location
        ) from exc
    return InitialWeekSlot(
        identity.id,
        uuid4(),
        day,
        position,
        occurrence,
        role,
        attending,
        MappingProxyType(targets),
        MappingProxyType(effective),
        MappingProxyType(profiles),
    )


def _rank(slot, options, open_evidence=(), *, distributions=None):
    return select_initial_lunch(
        plan_id=slot.plan_id,
        event_id=slot.event_id,
        role=slot.role,
        member_ids=slot.member_ids,
        targets_kcal=slot.targets_kcal,
        options=options,
        exclusions_by_member=slot.exclusions_by_member,
        open_evidence=open_evidence,
        distributions=distributions,
    )


def _validate_pool_masses(eligible):
    """Reject conflicting physical masses across all admitted offers."""
    masses = {}
    for option in eligible:
        for member, offers in option.joint_portions.choices_by_member.items():
            for version, choices in offers.items():
                if choices is None:
                    continue
                for choice in choices:
                    key = (member, version, choice.factor)
                    if (
                        masses.setdefault(key, choice.edible_mass_g)
                        != choice.edible_mass_g
                    ):
                        raise ValueError("Conflicting edible masses in admitted pool")


def _project(slot, selected, eligible, *, rule=PITTA_LUNCH):
    proposal = selected.proposal
    if (
        proposal is None
        or rule not in (PITTA_LUNCH, CHICKEN_POTATO)
        or selected.rule != rule
        or any(option.rule != rule for option in eligible)
        or len(proposal.components) != 2
    ):
        raise ValueError("Unsupported lunch proposal")
    if len(proposal.servings) != 2 * len(slot.member_ids):
        raise ValueError("Incomplete lunch proposal")
    by_position = {c.position: c for c in proposal.components}
    options = [
        o
        for o in eligible
        if o.qualification_pin == selected.evidence_pins[0]
        and {c.recipe_version_id for c in proposal.components}.issubset(
            c.recipe_version_id for c in o.components
        )
    ]
    portions = []
    for row in proposal.servings:
        component = by_position[row.component_position]
        masses = {
            c.edible_mass_g
            for o in options
            for c in o.joint_portions.choices_by_member[row.member_id].get(
                component.recipe_version_id, ()
            )
            if c.factor == row.portion_servings
        }
        if len(masses) != 1 or None in masses:
            raise ValueError("Ambiguous portion mass")
        portions.append(
            PreviewPortion(
                row.member_id,
                row.component_position,
                component.course.value,
                component.recipe_version_id,
                row.portion_servings,
                masses.pop(),
            )
        )
    batch = tuple(
        (
            c.recipe_version_id,
            sum(
                (p.factor for p in portions if p.component_position == c.position),
                Decimal(0),
            ),
        )
        for c in proposal.components
    )
    return tuple(portions), batch


class SingleLunchPreviewService:
    _rule = PITTA_LUNCH

    def _qualify(self, scope, epoch, slot, options):
        validate_initial_options(scope.plans, scope, self._nutrition, options, cache={})
        eligible, evidence = qualify_culinary_options(epoch, slot, options)
        return eligible, evidence, None

    def _selected_role(self, scope, epoch, slot, options, portions, selected, evidence):
        validate_active_assignments(
            scope.plans,
            tuple((p.recipe_version_id, p.member_id) for p in portions),
            members=set(slot.member_ids),
            effective=slot.exclusions_by_member,
        )
        return SelectedRole(
            selected.evidence_pins[0], evidence.get(selected.evidence_pins[0])
        )

    def __init__(
        self,
        read_scope_factory,
        nutrition,
        authority=None,
        *,
        clock=None,
        russian_reference_tables=None,
    ):
        self._read = read_scope_factory
        self._nutrition = nutrition
        self._authority = authority
        self._clock = clock or (lambda: datetime.now(UTC))
        self._tables = russian_reference_tables

    def preview_lunch(
        self, household_id, local_date, position, additional_exclusions_by_member=None
    ):
        extra = (
            {}
            if additional_exclusions_by_member is None
            else additional_exclusions_by_member
        )
        if (
            not _id(household_id)
            or type(local_date) is not date
            or type(position) is not int
            or position < 1
            or not isinstance(extra, Mapping)
            or not all(
                _id(i) and isinstance(v, frozenset) and all(_id(food) for food in v)
                for i, v in extra.items()
            )
        ):
            raise LunchPreviewUnavailable(PreviewFailure.INVALID, stage="request")
        try_hold = getattr(self._authority, "try_hold_current", None)
        if not callable(try_hold):
            raise LunchPreviewUnavailable(PreviewFailure.NO_SOURCE, stage="source")
        try:
            week = local_date - timedelta(days=local_date.weekday())
            with self._read() as scope:
                slot = _read_slot(
                    scope,
                    household_id,
                    week,
                    local_date,
                    position,
                    extra,
                    self._clock,
                    self._tables,
                )
                return self._preview(scope, household_id, week, slot, try_hold)
        except (AcceptedScheduleError, OverflowError) as exc:
            raise LunchPreviewUnavailable(
                PreviewFailure.INVALID, stage="schedule"
            ) from exc

    def _preview(self, scope, household, week, slot, try_hold):
        location = slot.day, slot.position
        stage = "source"
        try:
            with try_hold(household, week) as epoch:
                if epoch is None:
                    raise LunchPreviewUnavailable(
                        PreviewFailure.BUSY, stage=stage, location=location
                    )
                stage = "options"
                if not all(
                    callable(getattr(epoch, name, None))
                    for name in (
                        "preview_materials",
                        "preview_decisions",
                    )
                ):
                    raise LunchPreviewUnavailable(
                        PreviewFailure.NO_SOURCE, stage=stage, location=location
                    )
                policy, candidates, assignments = (
                    epoch.policy,
                    epoch.candidates,
                    epoch.assignments,
                )
                policy_material, candidate_material = epoch.preview_materials(slot)
                scope_document = _scope_document(household, week, slot, rule=self._rule)
                declared_scope = _verified_json(policy_material, policy)
                if _json_bytes(declared_scope) != _json_bytes(scope_document):
                    raise LunchPreviewUnavailable(
                        PreviewFailure.EDITION, stage=stage, location=location
                    )
                options = epoch.options_for_slot(slot)
                declared = _verified_json(candidate_material, candidates)
                actual = slot_pool_projection(slot, options)
                if len({_json_bytes(item) for item in actual["options"]}) != len(
                    options
                ):
                    raise LunchPreviewUnavailable(
                        PreviewFailure.EDITION, stage=stage, location=location
                    )
                if _json_bytes(declared["slot_pool"]) != _json_bytes(actual):
                    raise LunchPreviewUnavailable(
                        PreviewFailure.EDITION, stage=stage, location=location
                    )
                if any(
                    o.rule != self._rule or o.standalone or o.joint_portions is None
                    for o in options
                ):
                    raise LunchPreviewUnavailable(
                        PreviewFailure.UNSUPPORTED, stage=stage, location=location
                    )
                eligible, evidence, distributions = self._qualify(
                    scope, epoch, slot, options
                )
                if _json_bytes(declared["eligible_pool"]) != _json_bytes(
                    slot_pool_projection(slot, eligible)
                ):
                    raise LunchPreviewUnavailable(
                        PreviewFailure.EDITION, stage=stage, location=location
                    )
                stage = "selection"
                _validate_pool_masses(eligible)
                selected = _rank(
                    slot,
                    eligible,
                    ("CULINARY_EVIDENCE_UNAVAILABLE",) if eligible != options else (),
                    distributions=distributions,
                )
                if selected.status is not LunchSelectionStatus.PROPOSED:
                    reason = {
                        LunchSelectionStatus.SEARCH_LIMIT: PreviewFailure.SEARCH_LIMIT,
                        LunchSelectionStatus.INFEASIBLE: PreviewFailure.INFEASIBLE,
                        LunchSelectionStatus.UNSUPPORTED_REPRESENTATION: PreviewFailure.UNSUPPORTED,
                        LunchSelectionStatus.INVALID_INPUT: PreviewFailure.INVALID,
                    }.get(selected.status, PreviewFailure.EVIDENCE)
                    raise LunchPreviewUnavailable(
                        reason, stage=stage, location=location
                    )
                portions, batch = _project(slot, selected, eligible, rule=self._rule)
                stage = "assignments"
                role = self._selected_role(
                    scope, epoch, slot, eligible, portions, selected, evidence
                )
                context = {
                    "scope": scope_document,
                    "policy": _canonical(policy),
                    "candidates": _canonical(candidates),
                    "portions": _canonical(portions),
                    "batch": _canonical(batch),
                }
                bases = self._bases(epoch, assignments, context, portions, role)
                if (epoch.policy, epoch.candidates, epoch.assignments) != (
                    policy,
                    candidates,
                    assignments,
                ):
                    raise LunchPreviewUnavailable(
                        PreviewFailure.EDITION, stage=stage, location=location
                    )
                masses, deviations = (
                    dict(selected.edible_mass_g_by_member),
                    dict(selected.residuals_kcal),
                )
                nutrition = []
                for member, amounts in selected.nutrients_by_member:
                    units = tuple(
                        (a, scope.nutrient_registry.get(REGISTRY_VERSION, a.code).unit)
                        for a in amounts
                    )
                    nutrition.append(
                        PreviewNutrition(
                            member,
                            masses[member],
                            slot.targets_kcal[member],
                            deviations[member],
                            units,
                        )
                    )
                if len(nutrition) != len(slot.member_ids):
                    raise ValueError("Missing complete nutrition result")
                return LunchPreview(
                    slot.day,
                    slot.position,
                    portions,
                    batch,
                    tuple(nutrition),
                    PLANNER_VERSION,
                    policy,
                    candidates,
                    tuple(slot.member_scopes.items()),
                    bases,
                )
        except LunchPreviewUnavailable:
            raise
        except (
            AttributeError,
            MealPlanPersistenceConflictError,
            MealPlanIngredientResolutionError,
            DomainValidationError,
            KeyError,
            TypeError,
            ValueError,
            RecursionError,
            OSError,
            NutrientVectorUnavailableError,
        ) as exc:
            raise LunchPreviewUnavailable(
                PreviewFailure.EVIDENCE, stage=stage, location=location
            ) from exc

    @staticmethod
    def _bases(epoch, assignment_pin, context, portions, role):
        material, grants = epoch.preview_decisions(_json_bytes(context))
        declared = _verified_json(material, assignment_pin)
        expected = {
            "COMPOSITION",
            "ROLE_COMPATIBILITY",
            "TECHNOLOGY",
            "PORTION",
            "NUTRITION",
            "STRUCTURE",
        }
        distinct, pins, bindings = set(), {}, []
        decision_bindings = {}
        for index, grant, decision, evidence in grants:
            if (
                not isinstance(grant, CurrentDecision)
                or type(index) is not int
                or not 0 <= index < len(portions)
                or grant.axis not in expected
                or (index, grant.axis) in distinct
                or not _same(decision, grant.decision)
                or not _same(evidence, grant.evidence)
                or (
                    grant.decision.id in (PITTA_LUNCH.code, CHICKEN_POTATO.code)
                    and grant.axis != "ROLE_COMPATIBILITY"
                )
                or (
                    grant.axis == "ROLE_COMPATIBILITY"
                    and not role.matches(grant.decision, grant.evidence)
                )
            ):
                raise ValueError("Invalid preview decision")
            decision_key = (grant.decision.id, grant.decision.revision)
            binding = (grant.decision, grant.axis, grant.evidence)
            if decision_bindings.setdefault(decision_key, binding) != binding:
                raise ValueError("Conflicting scope or evidence for a decision edition")
            distinct.add((index, grant.axis))
            bindings.append(
                {
                    "index": index,
                    "axis": grant.axis,
                    "decision": _canonical(grant.decision),
                    "evidence": _canonical(grant.evidence),
                }
            )
            for pin in (grant.decision, grant.evidence):
                if pins.setdefault((pin.id, pin.revision), pin) != pin:
                    raise ValueError("Inconsistent preview decision editions")
        if distinct != {(i, axis) for i in range(len(portions)) for axis in expected}:
            raise ValueError("Incomplete preview decisions")
        expected_document = {
            "context": context,
            "bindings": sorted(bindings, key=lambda row: (row["index"], row["axis"])),
        }
        if _json_bytes(declared) != _json_bytes(expected_document):
            raise ValueError("Preissued decisions do not cover the exact assignments")
        key = (assignment_pin.id, assignment_pin.revision)
        if pins.setdefault(key, assignment_pin) != assignment_pin:
            raise ValueError("Assignment manifest collides with an evidence edition")
        return tuple(sorted(pins.values(), key=lambda p: (p.id, p.revision, p.sha256)))
