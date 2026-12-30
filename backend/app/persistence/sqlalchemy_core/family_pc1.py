"""Local v2 adapter sharing the existing family Store transaction and solver."""

from dataclasses import asdict
from datetime import timedelta
from decimal import Decimal as D
import json
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.domain.households import HouseholdMember, update_household_member, validate_birth_date_not_future
from app.domain.pantry import PantryMovementType
from app.persistence.sqlalchemy_core.family_week import Session, query
from app.persistence.sqlalchemy_core.household_repositories import (
    SqlAlchemyHouseholdMemberRepository, SqlAlchemyHouseholdRepository,
)
from app.services.family_catalogue import digest
from app.services.family_profiles import (
    CommandV2, HistoryV2, MemberSettings, MemberSnapshot, PreviewV2, ProfileV2,
    WeekSnapshot, project_family, snapshot_token,
)
from app.services.family_reference_targets import select_objectives, update_confirmation
from app.services.family_week import Plan, Problem, calculate, eligible, solve
from app.services.household_contracts import HouseholdPersistenceError
from app.services.pantry_contracts import PantryPersistenceError


MEMBER_FIELDS = ("name", "birth_date", "sex", "height_cm", "weight_kg", "activity_level", "goal")
SETTINGS_FIELDS = ("mode", "servings", "goals", "avoid", "like", "allergies")
REFERENCE_ERRORS = {
    "INACTIVE_MEMBER": "Участник недоступен.",
    "CONTEXT_NOT_CONFIRMED": "Подтвердите применимость ориентиров или выберите другой режим.",
    "UNSUPPORTED_GOAL": "Автоматический ориентир для этой цели пока недоступен.",
    "UNSUPPORTED_AGE": "Автоматические ориентиры доступны для взрослых от 19 лет.",
    "REFERENCE_UNAVAILABLE": "Уточните рост, вес, дату рождения, пол и активность.",
}


def stored_version(raw):
    if raw is None:
        return None
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            if "schema_version" not in obj:
                return 1
            if type(obj["schema_version"]) is int and obj["schema_version"] in (2, 3):
                return obj["schema_version"]
    except (ValueError, TypeError):
        pass
    raise Problem("Версия семейных данных недоступна. Восстановите данные из резервной копии.")


def stored_plan(raw):
    try:
        version = stored_version(raw)
        if version == 3:
            from app.services.family_profiles_v3 import HistoryV3
            return HistoryV3.model_validate_json(raw).snapshot.projection()
        if version == 2:
            return HistoryV2.model_validate_json(raw).snapshot.projection()
        return Plan.model_validate_json(raw)
    except (ValidationError, ValueError) as exc:
        raise Problem("Сохранённая неделя недоступна.") from exc


def session_for(db, *, upgrade=False, upgrade_v3=False):
    profile = query(db, "SELECT profile FROM family_space").scalar()
    last = query(db, "SELECT revision,plan,closed FROM family_history ORDER BY revision DESC LIMIT 1").first()
    pv, hv = stored_version(profile), stored_version(last.plan if last else None)
    older_v2 = (hv is None or hv < 2) and query(db, """SELECT EXISTS(SELECT 1 FROM family_history
        WHERE CASE WHEN json_valid(plan) THEN json_extract(plan, '$.schema_version') END = 2)""").scalar()
    older_v3 = hv != 3 and query(db, """SELECT EXISTS(SELECT 1 FROM family_history
        WHERE CASE WHEN json_valid(plan) THEN json_extract(plan, '$.schema_version') END = 3)""").scalar()
    if (older_v2 or older_v3 or (pv is not None and hv is not None and pv < hv)
            or (pv is not None and hv is not None and pv > hv and not last.closed)):
        raise Problem("Несовместимые версии семейных данных.")
    if pv == 3 or hv == 3 or upgrade_v3:
        if hv is not None and hv < 3 and not last.closed:
            raise Problem("Сначала завершите текущую неделю в прежнем режиме.")
        from app.persistence.sqlalchemy_core.family_pc2 import V3Session
        return V3Session(db, profile, last, pv, hv)
    if pv == 2 or hv == 2 or upgrade:
        if hv == 1 and not last.closed:
            raise Problem("Сначала завершите текущую неделю в прежнем режиме.")
        return V2Session(db, profile if pv == 2 else None, last, hv)
    return Session(db)


def member_token(member):
    return digest(asdict(member))


def member_view(member):
    return dict({k: getattr(member, k) for k in MEMBER_FIELDS}, active=member.active,
                member_id=str(member.id), member_token=member_token(member))


class V2Session(Session):
    def __init__(self, db, raw_profile, last, history_version):
        super().__init__(db, load_week=False)
        self.repo = SqlAlchemyHouseholdMemberRepository(db)
        self.households = SqlAlchemyHouseholdRepository(db)
        self.plan = self.profile = None  # legacy projection only during buy/normal close
        self.last = last
        self.closed = bool(last and last.closed)
        self.history = None
        self.staged = None
        try:
            if history_version == 2:
                self.history = HistoryV2.model_validate_json(last.plan)
                if bool(self.history.settlement) and not self.closed:
                    raise Problem("Несовместимый статус сохранённой недели.")
                if any(m.member.household_id != self.h for m in self.history.snapshot.members):
                    raise Problem("Сохранённая неделя принадлежит другой семье.")
            if raw_profile is not None:
                self.staged = ProfileV2.model_validate_json(raw_profile)
        except ValidationError as exc:
            raise Problem("Сохранённые настройки семьи недоступны.") from exc
        old_plan = stored_plan(last.plan) if last else None
        self.required_start = (old_plan.start + timedelta(days=7 if self.closed else 0)
                               if old_plan else None)
        self.current = self.staged
        if self.current is None and self.history is not None:
            self.current = self.history.snapshot.profile.model_copy(update={"start": self.required_start})
        if self.current is not None and self.required_start is not None and self.current.start != self.required_start:
            raise Problem("Дата сохранённых настроек не совпадает с текущей неделей.")
        self.open_week = self.history.snapshot if self.history and not self.closed else None
        if self.history:
            self.load_pinned_cards(self.history.snapshot.projection())

    def hold_reason(self):
        ids = set()
        for profile in (self.current, self.open_week.profile if self.open_week else None):
            if profile:
                ids.update(p.member_id for p in profile.people)
        try:
            for ident in sorted(ids, key=str):
                member = self.repo.get_member(self.h, ident)
                if member is None or not member.active:
                    return "MEMBER_UNAVAILABLE"
                if self.repo.list_excluded_food_ids(self.h, ident):
                    return "CANONICAL_EXCLUSIONS_UNSUPPORTED"
        except (HouseholdPersistenceError, OperationalError, ValueError):
            return "EXCLUSIONS_UNAVAILABLE"
        for profile in (self.current, self.open_week.profile if self.open_week else None):
            reason = self.local_hold_reason(profile)
            if reason:
                return reason
        return None

    def local_hold_reason(self, profile):
        if profile is None:
            return None
        if any(p.allergies for p in profile.people):
            return "LOCAL_ALLERGY_UNSUPPORTED"
        if self.open_week and any(p.avoid for p in profile.people):
            # The existing local exclusion rules apply to the shared menu, including
            # immutable editions pinned in the open week. Never recalculate past use.
            pinned = {choice.id for meal in self.open_week.meals for choice in meal}
            allowed = eligible({cid: self.cards[cid] for cid in pinned if cid in self.cards}, profile)
            if not pinned <= allowed.keys():
                return "LOCAL_EXCLUSIONS_CONFLICT"
        return None

    @staticmethod
    def hold_message(reason):
        return {
            "MEMBER_UNAVAILABLE": "Участник недоступен. Проверьте состав семьи.",
            "CANONICAL_EXCLUSIONS_UNSUPPORTED": "Подбор с этими обязательными исключениями пока не поддерживается.",
            "EXCLUSIONS_UNAVAILABLE": "Не удалось проверить обязательные исключения.",
            "LOCAL_ALLERGY_UNSUPPORTED": "Для аллергии эти карты не подтверждают полный состав. Автоподбор и покупка отключены.",
            "LOCAL_EXCLUSIONS_CONFLICT": "Сохранённое меню не соответствует текущим обязательным исключениям.",
        }[reason]

    def resolve(self):
        if self.current is None:
            raise Problem("Сначала сохраните семейные настройки.")
        members = []
        for p in self.current.people:
            member = self.repo.get_member(self.h, p.member_id)
            if member is None or not member.active:
                raise Problem("Участник недоступен.")
            try:
                selection = select_objectives(member, as_of_date=self.current.start, mode=p.mode,
                                              manual=tuple(p.goals), confirmation=p.confirmation)
                members.append(MemberSnapshot(member=member, selection=selection))
            except ValueError as exc:
                raise Problem("Уточните ориентиры питания.") from exc
        return members

    def profile_view(self):
        if self.current is None:
            return None
        people = []
        for p in self.current.people:
            member = self.repo.get_member(self.h, p.member_id)
            row = p.model_dump(mode="json", exclude={"confirmation"})
            if member is not None:
                row.update(member_view(member))
                row["context_confirmed"] = bool(p.confirmation and p.confirmation.applies_to(member))
                try:
                    selection = select_objectives(member, as_of_date=self.current.start, mode=p.mode,
                                                  manual=tuple(p.goals), confirmation=p.confirmation)
                    row["reference_status"] = selection.status
                    row["reference_message"] = REFERENCE_ERRORS.get(selection.status)
                except ValueError:
                    row["reference_message"] = "Уточните ориентиры питания."
            else:
                row.update(name="Недоступный участник", active=False, context_confirmed=False,
                           reference_message="Участник недоступен.")
            people.append(row)
        return dict(self.current.model_dump(mode="json", exclude={"people"}), people=people)

    def state(self):
        state = super().view()
        state.update(schema_version=2, cards=self.cards,
                     canonical_members=[member_view(m) for m in self.repo.list_members(self.h) if m.active],
                     family=self.profile_view())
        reason = self.hold_reason()
        if self.history:
            state["historical_plan"] = self.history.snapshot.display()
            if self.history.settlement:
                state["settled_held"] = self.history.settlement
        if reason:
            state["warning"] = self.hold_message(reason)
            if self.open_week:
                state["held_week"] = self.settlement_view(reason)
            return state
        if self.open_week and self.staged is None:
            snapshot = self.open_week
            try:
                state["stale_reference"] = snapshot_token(self.current, self.resolve()) != snapshot.token()
                self.present(state, snapshot)
            except Problem as exc:
                state["warning"] = str(exc)
                state.pop("plan", None)
        return state

    def validate_assignments(self, snapshot):
        """Historical visibility is not authority for a fresh assignment."""
        pinned = (self.open_week.meals if self.open_week and
                  self.open_week.profile.start == snapshot.profile.start else None)
        for slot, meal in enumerate(snapshot.meals):
            for position, choice in enumerate(meal):
                if choice.id in self.available:
                    continue
                if (pinned is None or position >= len(pinned[slot])
                        or pinned[slot][position].id != choice.id or choice.id not in self.cards):
                    raise Problem("Эта редакция блюда доступна только в сохранённой позиции открытой недели.")

    def present(self, state, snapshot):
        self.validate_assignments(snapshot)
        plan = snapshot.projection()
        result, _ = calculate(self.cards, plan, self.inventory(), self.today,
                              objectives=snapshot.objectives())
        # Replacement choices are current cards only. The original pinned card can
        # still be displayed and retained at its saved position.
        state.update(plan=snapshot.display(), allowed=[cid for cid in eligible(self.cards, plan)
                                                       if cid in self.available], result=result)
        return state

    def candidate(self, requested):
        reason = self.hold_reason()
        if reason:
            raise Problem(self.hold_message(reason))
        members = self.resolve()
        for m in members:
            if m.selection.status in REFERENCE_ERRORS:
                raise Problem(REFERENCE_ERRORS[m.selection.status])
        family = project_family(self.current, members)
        objectives = tuple(m.selection.objectives for m in members)
        if requested is not None:
            if requested.token != snapshot_token(self.current, members):
                raise Problem("Настройки изменились. Сформируйте меню заново.")
            meals = requested.meals
        else:
            meals = solve(self.cards, family, objectives=objectives).meals
        snapshot = WeekSnapshot(schema_version=2, profile=self.current, members=members, meals=meals)
        self.validate_assignments(snapshot)
        calculate(self.cards, snapshot.projection(), self.inventory(), self.today, objectives=objectives)
        return snapshot

    def preview(self, request):
        if not isinstance(request, PreviewV2):
            raise Problem("Обновите страницу для нового формата семьи.")
        if request.revision != self.revision:
            raise Problem("Данные изменились. Обновите страницу.")
        snapshot = self.candidate(request.plan)
        state = self.state()
        state.pop("cards", None)
        return self.present(state, snapshot)

    def prepare_member_settings(self, payload):
        if self.required_start and payload.start != self.required_start:
            raise Problem("Начало ближайшей недели " + str(self.required_start))
        household = self.households.get_household(self.h)
        if household is None:
            raise Problem("Семья недоступна.")
        previous = {p.member_id: p for p in self.current.people} if self.current else {}
        if self.open_week and self.current:
            # An open participant with a newly recorded local hold cannot vanish
            # from that week's restrictions through a staged roster change. Settle
            # the week first; an explicit correction of an erroneous setting is
            # still possible without altering the historical snapshot.
            pinned_ids = {p.member_id for p in self.open_week.profile.people}
            requested_ids = {p.member_id for p in payload.people}
            for ident in pinned_ids - requested_ids:
                old = previous.get(ident)
                if old and self.local_hold_reason(self.current.model_copy(update={"people": [old]})):
                    raise Problem("Сначала завершите прерванную неделю; затем измените состав семьи.")
        settings = []
        for p in payload.people:
            fields = {k: getattr(p, k) for k in MEMBER_FIELDS}
            validate_birth_date_not_future(p.birth_date, household_timezone=household.timezone,
                                           reference_instant=self.now)
            if p.member_id is None:
                member = HouseholdMember(id=uuid4(), household_id=self.h, active=True,
                                         created_at=self.now, updated_at=self.now, **fields)
                self.repo.add_member(member)
            else:
                old = self.repo.get_member(self.h, p.member_id)
                if old is None or not old.active or member_token(old) != p.member_token:
                    raise Problem("Участник изменился или недоступен. Обновите страницу.")
                candidate = update_household_member(old, fields, updated_at=old.updated_at)
                if candidate != old:
                    member = update_household_member(old, fields, updated_at=self.now)
                    self.repo.update_member(member)
                else:
                    member = old
            prev = previous.get(member.id)
            confirmation = update_confirmation(member, prev.confirmation if prev else None,
                                               previous_mode=prev.mode if prev else None,
                                               mode=p.mode, confirm=p.confirm, now=self.now)
            settings.append(MemberSettings(member_id=member.id, confirmation=confirmation,
                                           **{k: getattr(p, k) for k in SETTINGS_FIELDS}))
        return settings

    def update_profile(self, payload):
        settings = self.prepare_member_settings(payload)
        profile = ProfileV2(schema_version=2, start=payload.start, batch_grams=payload.batch_grams,
                            batch_share=payload.batch_share, people=settings)
        query(self.db, "UPDATE family_space SET profile=:p", p=profile.model_dump_json())
        return {"member_ids": [str(p.member_id) for p in settings]}

    def insert_history(self, history, closed):
        query(self.db, "INSERT INTO family_history VALUES(:r,:plan,:closed,:ts)",
              r=self.revision + 1, plan=history.model_dump_json(), closed=int(closed),
              ts=self.now.isoformat())

    def record_history(self):
        # Used only by the existing normal close after actual v2 eligibility checks.
        self.insert_history(self.history, self.closed)

    def save_candidate(self, plan):
        snapshot = self.candidate(plan)
        query(self.db, "UPDATE family_space SET profile=NULL")
        self.insert_history(HistoryV2(schema_version=2, snapshot=snapshot), False)

    def settlement_lots(self):
        names = {food: stock for stock, (food, _) in self.stocks.items()}
        return {lot.id: (names[lot.food_ingredient_id], lot)
                for lot in self.items.list_items(self.h, include_empty=True)
                if lot.food_ingredient_id in names}

    def pantry_token(self, lots):
        return digest([(stock, asdict(lot), self.stocks[stock][1])
                       for stock, lot in sorted(lots.values(), key=lambda pair: str(pair[1].id))])

    def settlement_view(self, reason):
        lots = self.settlement_lots()
        return dict(open_revision=self.last.revision, plan_digest=digest(self.last.plan),
                    pantry_token=self.pantry_token(lots), reason=reason,
                    lots=[dict(lot_id=str(lot.id), name=self.stocks[stock][1]["name"],
                               basis=self.stocks[stock][1]["basis"], quantity=lot.quantity,
                               unit=lot.unit, purchased_on=lot.purchased_on, expires=lot.expires_on)
                          for stock, lot in lots.values()])

    def settle(self, request):
        reason = self.hold_reason()
        if not self.open_week or not reason:
            raise Problem("Нет открытой прерванной недели.")
        outcome = self.reconcile_lots(request, reason)
        self.insert_history(HistoryV2(schema_version=2, snapshot=self.open_week, settlement=outcome), True)
        profile = self.current.model_copy(update={"start": self.open_week.profile.start + timedelta(days=7)})
        query(self.db, "UPDATE family_space SET profile=:p", p=profile.model_dump_json())
        return {"settled_held": outcome}

    def reconcile_lots(self, request, reason):
        """Existing scoped actual-lot reconciliation, shared by versioned terminal transitions."""
        lots = self.settlement_lots()
        if (request.open_revision != self.last.revision or request.plan_digest != digest(self.last.plan)
                or request.pantry_token != self.pantry_token(lots)):
            raise Problem("Неделя или остатки изменились. Повторите сверку.")
        entries = {x.lot_id: x for x in request.lots}
        if not request.all_unchanged and set(entries) != set(lots):
            raise Problem("Подтвердите остатки по всем партиям.")
        movements = []
        for ident, (_, lot) in lots.items():
            if request.all_unchanged:
                continue
            entry = entries[ident]
            if entry.unit != lot.unit:
                raise Problem("Единица остатка изменилась.")
            if entry.kind == "unchanged":
                continue
            delta = -entry.amount if entry.kind == "consumption" else entry.amount - lot.quantity
            if not delta:
                continue
            operation = self.items.increase_quantity if delta > 0 else self.items.decrease_quantity_if_sufficient
            if not operation(self.h, ident, abs(delta), expected_quantity=lot.quantity, updated_at=self.now):
                raise Problem("Остатки изменились или недостаточны.")
            kind = (PantryMovementType.CONSUMPTION if entry.kind == "consumption" else
                    PantryMovementType.ADJUSTMENT_IN if delta > 0 else PantryMovementType.ADJUSTMENT_OUT)
            movements.append(str(self.movement(lot, kind, abs(delta))))
        outcome = dict(outcome="settled_held", source_revision=self.last.revision,
                       plan_digest=request.plan_digest, reason=reason, occurred=self.now.isoformat(),
                       reconciliation=request.model_dump(mode="json"), movement_ids=movements)
        return outcome

    def apply(self, cmd):
        try:
            if isinstance(cmd, CommandV2):
                if cmd.action == "profile":
                    return self.update_profile(cmd.family)
                if cmd.action == "save":
                    return self.save_candidate(cmd.plan)
                return self.settle(cmd.settlement)
            if cmd.action in ("profile", "save") or cmd.family is not None or cmd.plan is not None:
                raise Problem("Обновите страницу для нового формата семьи.")
            if cmd.action == "stock":
                return super().apply(cmd)
            reason = self.hold_reason()
            if reason:
                raise Problem(self.hold_message(reason))
            if self.open_week is None or self.staged is not None:
                raise Problem("Сохраните открытую неделю с текущими настройками.")
            self.plan = self.open_week.projection()
            return super().apply(cmd)
        except Problem:
            raise
        except (ValueError, HouseholdPersistenceError, PantryPersistenceError, OperationalError) as exc:
            raise Problem("Проверьте семейные настройки и остатки. Изменения не сохранены.") from exc
