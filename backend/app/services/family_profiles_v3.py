"""Explicit version three local settings and immutable dated week snapshots."""

from collections import Counter
from datetime import date, timedelta
from decimal import Decimal as D
from typing import Literal
from uuid import UUID

from pydantic import Field, StrictBool, UUID4, model_validator

from app.domain.meal_patterns import MealRole
from app.services.family_catalogue import digest
from app.services.family_events import DatedSchedule, compile_schedule
from app.services.family_profiles import (
    LotReconciliation, MemberInput, MemberSettings, MemberSnapshot, project_family,
)
from app.services.family_week import Choice, DatedPlan, Request


class V3(Request):
    schema_version: Literal[3]

    @model_validator(mode="before")
    @classmethod
    def explicit_version(cls, value):
        if isinstance(value, dict) and (type(value.get("schema_version")) is not int or value["schema_version"] != 3):
            raise ValueError("Explicit schema version 3 required.")
        return value


class OpportunityInput(Request):
    role: MealRole
    share: D = Field(gt=0, le=1, allow_inf_nan=False)


class FixedPosition(Request):
    weekday: int = Field(ge=1, le=7)
    position: int = Field(ge=1, le=6)


class ScheduleInput(Request):
    kind: Literal["current", "custom", "program"]
    expected_token: str | None = Field(default=None, min_length=64, max_length=64)
    weekdays: list[list[OpportunityInput]] | None = Field(default=None, min_length=7, max_length=7)
    program_version_id: UUID4 | None = None
    eat_out: list[FixedPosition] = Field(default_factory=list, max_length=42)
    confirm_eat_out: StrictBool = False

    @model_validator(mode="after")
    def shape(self):
        if (self.kind == "custom") != (self.weekdays is not None) or (self.kind == "program") != (self.program_version_id is not None):
            raise ValueError("Select one schedule source.")
        if self.weekdays is not None and any(not 1 <= len(day) <= 6 for day in self.weekdays):
            raise ValueError("One to six daily opportunities required.")
        if len({(x.weekday,x.position) for x in self.eat_out}) != len(self.eat_out):
            raise ValueError("Duplicate fixed opportunity.")
        return self


class MemberInputV3(MemberInput):
    schedule: ScheduleInput


class WeekSettingsV3(V3):
    start: date
    serving_mode: Literal["manual", "automatic"]
    batch_grams: int | None = Field(default=None, gt=0, le=10000)
    batch_share: D | None = Field(default=None, gt=0, le=1, decimal_places=3)


class ProfileInputV3(WeekSettingsV3):
    people: list[MemberInputV3] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def unique_links(self):
        ids = [p.member_id for p in self.people if p.member_id is not None]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate member.")
        return self


class ScheduleRefs(Request):
    selection_ids: dict[UUID4, UUID4]
    eat_out: dict[UUID4, list[FixedPosition]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def scoped(self):
        if not set(self.eat_out) <= set(self.selection_ids):
            raise ValueError("Fixed schedule member not selected.")
        if any(len({(p.weekday,p.position) for p in row}) != len(row) for row in self.eat_out.values()):
            raise ValueError("Duplicate fixed opportunity.")
        return self


class PendingSchedule(Request):
    effective_start: date
    refs: ScheduleRefs


class ProfileV3(WeekSettingsV3):
    people: list[MemberSettings] = Field(min_length=1, max_length=30)
    refs: ScheduleRefs
    pending: PendingSchedule | None = None

    @model_validator(mode="after")
    def unique_links(self):
        ids = {p.member_id for p in self.people}
        if len(ids) != len(self.people) or ids != set(self.refs.selection_ids):
            raise ValueError("Schedule scope differs from roster.")
        if self.pending and set(self.pending.refs.selection_ids) != ids:
            raise ValueError("Pending schedule scope differs from roster.")
        return self

    def effective(self):
        return self.model_copy(update={"pending":None})


class ScheduleUpdate(V3):
    people: dict[UUID4, ScheduleInput]


def compile_profile_schedule(profile, household_id, selections, objectives):
    fixed = set()
    if profile.refs.selection_ids != {d.selection.member_id: d.selection.id for d in selections}:
        raise ValueError("Fixed assignments must use their exact accepted selection.")
    for detail in selections:
        mid = detail.selection.member_id
        configured = {(p.weekday, p.position) for p in profile.refs.eat_out.get(mid, [])}
        if not configured <= {(o.weekday, o.position) for o in detail.opportunities}:
            raise ValueError("Fixed schedule position is not available.")
        for offset in range(7):
            day = profile.start + timedelta(days=offset)
            seen = Counter()
            for o in detail.opportunities_for_weekday(day.isoweekday()):
                seen[o.role] += 1
                if (o.weekday, o.position) in configured:
                    fixed.add((mid, day, o.role, seen[o.role]))
    return compile_schedule(profile.start, household_id,
                            tuple(p.member_id for p in profile.people), tuple(selections),
                            objectives, eat_out=frozenset(fixed))


class WeekSnapshotV3(V3):
    profile: ProfileV3
    members: list[MemberSnapshot] = Field(min_length=1, max_length=30)
    schedule: DatedSchedule
    meals: list[list[Choice]] = Field(max_length=1260)
    catalogue_pin: str = Field(min_length=64,max_length=64)
    offer_pin: str | None = Field(default=None,min_length=64,max_length=64)
    solver_version: Literal[
        "local-dated-finite-v1", "local-dated-finite-v2", "local-dated-finite-v3",
        "local-dated-finite-v4", "local-dated-finite-v5", "local-dated-finite-v6",
    ] = "local-dated-finite-v1"
    trace: dict

    @model_validator(mode="after")
    def aligned(self):
        ids = [p.member_id for p in self.profile.people]
        if (ids != [m.member.id for m in self.members] or tuple(ids) != self.schedule.member_ids
                or self.profile.start != self.schedule.start or self.profile.pending is not None
                or len(self.meals) != len(self.schedule.events)):
            raise ValueError("Snapshot scope mismatch.")
        if any(p.mode != m.selection.mode or len(m.selection.objectives) != 4 for p,m in zip(self.profile.people,self.members,strict=True)):
            raise ValueError("Snapshot objective mismatch.")
        if self.profile.refs.selection_ids != {s.selection.member_id:s.selection.id for s in self.schedule.selections}:
            raise ValueError("Snapshot selection mismatch.")
        household_id = self.members[0].member.household_id
        if any(m.member.household_id != household_id for m in self.members):
            raise ValueError("Snapshot household mismatch.")
        if compile_profile_schedule(self.profile, household_id, self.schedule.selections,
                                    self.objectives()) != self.schedule:
            raise ValueError("Snapshot event/allocation mismatch.")
        return self

    def objectives(self):
        return tuple(m.selection.objectives for m in self.members)

    def projection(self):
        family = project_family(self.profile,self.members)
        return DatedPlan(**family.model_dump(), schedule=self.schedule, meals=self.meals,
                         automatic=self.profile.serving_mode == "automatic")

    def token(self):
        return v3_token(self.profile,self.members,self.schedule,self.catalogue_pin,self.offer_pin,self.solver_version)

    def display(self):
        return dict(self.projection().model_dump(mode="json"),schema_version=3,serving_mode=self.profile.serving_mode,
                    token=self.token(),targets=[m.model_dump(mode="json")["selection"] for m in self.members],trace=self.trace)


def v3_token(profile,members,schedule,catalogue_pin,offer_pin=None,solver_version="local-dated-finite-v6"):
    fields = [profile.effective().model_dump(mode="json"),[m.model_dump(mode="json") for m in members],
              schedule.model_dump(mode="json"),catalogue_pin,solver_version]
    if offer_pin is not None:
        fields.append(offer_pin)
    return digest(fields)


class CandidateV3(V3):
    token: str = Field(min_length=64,max_length=64)
    meals: list[list[Choice]] = Field(max_length=1260)


class PreviewV3(V3):
    revision: int
    plan: CandidateV3 | None = None


class SettlementV3(V3):
    open_revision: int
    plan_digest: str = Field(min_length=64,max_length=64)
    pantry_token: str = Field(min_length=64,max_length=64)
    intent: Literal["held", "schedule_change"]
    confirm: StrictBool
    future_token: str | None = Field(default=None,min_length=64,max_length=64)
    all_unchanged: StrictBool = False
    lots: list[LotReconciliation] = Field(default_factory=list)

    @model_validator(mode="after")
    def valid(self):
        if not self.confirm or (self.intent == "schedule_change") != (self.future_token is not None):
            raise ValueError("Explicit settlement intent required.")
        if self.all_unchanged and self.lots or len({x.lot_id for x in self.lots}) != len(self.lots):
            raise ValueError("Choose one complete reconciliation method.")
        return self


class HistoryV3(V3):
    snapshot: WeekSnapshotV3
    settlement: dict | None = None


class CommandV3(V3):
    key: UUID
    revision: int
    action: Literal["profile", "schedule", "save", "settle_held_week"]
    family: ProfileInputV3 | None = None
    schedule: ScheduleUpdate | None = None
    plan: CandidateV3 | None = None
    settlement: SettlementV3 | None = None

    @model_validator(mode="after")
    def matching_action(self):
        fields={"profile":self.family,"schedule":self.schedule,"save":self.plan,"settle_held_week":self.settlement}
        if fields[self.action] is None or sum(v is not None for v in fields.values()) != 1:
            raise ValueError("Operation and payload do not match.")
        return self
