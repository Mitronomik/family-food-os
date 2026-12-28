"""Explicit PC1 request and snapshot formats. V1 models remain unchanged."""

from datetime import date
from decimal import Decimal as D
from typing import Literal
from uuid import UUID

from pydantic import Field, StrictBool, UUID4, model_validator

from app.domain.households import HouseholdMember
from app.services.family_catalogue import digest
from app.services.family_reference_targets import ContextConfirmation, MemberObjectives, Mode
from app.services.family_week import Choice, Family, Person, Plan, Problem, Request


class V2(Request):
    schema_version: Literal[2]

    @model_validator(mode="before")
    @classmethod
    def explicit_version(cls, value):
        if isinstance(value, dict) and (type(value.get("schema_version")) is not int
                                        or value["schema_version"] != 2):
            raise ValueError("Explicit schema version 2 required.")
        return value


class LocalSettings(Request):
    mode: Mode
    servings: D = Field(gt=0, le=100, decimal_places=3)
    goals: list[D | None] = Field(default_factory=lambda: [None] * 4, min_length=4, max_length=4)
    avoid: str = Field(default="", max_length=800)
    like: str = Field(default="", max_length=800)
    allergies: str = Field(default="", max_length=800)


class MemberInput(LocalSettings):
    member_id: UUID4 | None = None
    member_token: str | None = Field(default=None, min_length=64, max_length=64)
    name: str = Field(min_length=1, max_length=80)
    birth_date: date | None = None
    sex: str | None = None
    height_cm: D | None = None
    weight_kg: D | None = None
    activity_level: str = Field(min_length=1, max_length=200)
    goal: str = Field(min_length=1, max_length=200)
    confirm: StrictBool | None = None

    @model_validator(mode="after")
    def linked_token(self):
        if (self.member_id is None) != (self.member_token is None):
            raise ValueError("Linked member requires its current token.")
        return self


class MemberSettings(LocalSettings):
    member_id: UUID4
    confirmation: ContextConfirmation | None = None


class WeekSettings(V2):
    start: date
    batch_grams: int | None = Field(default=None, gt=0, le=10000)
    batch_share: D | None = Field(default=None, gt=0, le=1, decimal_places=3)


class ProfileInput(WeekSettings):
    people: list[MemberInput] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def unique_links(self):
        ids = [p.member_id for p in self.people if p.member_id is not None]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate member.")
        return self


class ProfileV2(WeekSettings):
    people: list[MemberSettings] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def unique_links(self):
        if len({p.member_id for p in self.people}) != len(self.people):
            raise ValueError("Duplicate member.")
        return self


class MemberSnapshot(Request):
    member: HouseholdMember
    selection: MemberObjectives


class WeekSnapshot(V2):
    profile: ProfileV2
    members: list[MemberSnapshot] = Field(min_length=1, max_length=30)
    meals: list[list[Choice]] = Field(min_length=21, max_length=21)

    @model_validator(mode="after")
    def aligned(self):
        if [p.member_id for p in self.profile.people] != [m.member.id for m in self.members]:
            raise ValueError("Snapshot member order differs from roster.")
        if any(len(m.selection.objectives) != 4 or p.mode != m.selection.mode
               for p, m in zip(self.profile.people, self.members, strict=True)):
            raise ValueError("Snapshot objective mismatch.")
        return self

    def projection(self):
        return Plan(**project_family(self.profile, self.members).model_dump(), meals=self.meals)

    def objectives(self):
        return tuple(m.selection.objectives for m in self.members)

    def token(self):
        return snapshot_token(self.profile, self.members)

    def display(self):
        return dict(self.projection().model_dump(mode="json"), schema_version=2,
                    token=self.token(), targets=[m.model_dump(mode="json")["selection"]
                                                for m in self.members])


def project_family(profile: ProfileV2, members: list[MemberSnapshot]) -> Family:
    if [p.member_id for p in profile.people] != [m.member.id for m in members]:
        raise Problem("Состав семьи изменился.")
    return Family(start=profile.start, batch_grams=profile.batch_grams,
                  batch_share=profile.batch_share, people=[
        Person(name=m.member.name, servings=p.servings,
               goals=p.goals if p.mode == "manual" else [None] * 4,
               avoid=p.avoid, like=p.like, allergies=p.allergies)
        for p, m in zip(profile.people, members, strict=True)
    ])


def snapshot_token(profile, members):
    return digest([profile.model_dump(mode="json"), [m.model_dump(mode="json") for m in members]])


class CandidateV2(V2):
    token: str = Field(min_length=64, max_length=64)
    meals: list[list[Choice]] = Field(min_length=21, max_length=21)


class PreviewV2(V2):
    revision: int
    plan: CandidateV2 | None = None


class LotReconciliation(Request):
    lot_id: UUID4
    unit: Literal["g", "ml", "pcs"]
    kind: Literal["unchanged", "consumption", "count"]
    amount: D | None = Field(default=None, ge=0, le=D("999999999999.999"), decimal_places=3,
                             allow_inf_nan=False)

    @model_validator(mode="after")
    def valid_amount(self):
        if self.kind == "unchanged":
            if self.amount is not None:
                raise ValueError("Unchanged lot must not carry a quantity.")
        elif self.amount is None or (self.kind == "consumption" and self.amount <= 0):
            raise ValueError("A confirmed amount is required.")
        return self


class SettlementInput(V2):
    open_revision: int
    plan_digest: str = Field(min_length=64, max_length=64)
    pantry_token: str = Field(min_length=64, max_length=64)
    all_unchanged: StrictBool = False
    lots: list[LotReconciliation] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_lots(self):
        if self.all_unchanged and self.lots:
            raise ValueError("Choose one reconciliation method.")
        if len({x.lot_id for x in self.lots}) != len(self.lots):
            raise ValueError("Duplicate lot.")
        return self


class HistoryV2(V2):
    snapshot: WeekSnapshot
    settlement: dict | None = None


class CommandV2(V2):
    key: UUID
    revision: int
    action: Literal["profile", "save", "settle_held_week"]
    family: ProfileInput | None = None
    plan: CandidateV2 | None = None
    settlement: SettlementInput | None = None

    @model_validator(mode="after")
    def matching_action(self):
        fields = {"profile": self.family, "save": self.plan, "settle_held_week": self.settlement}
        if fields[self.action] is None or sum(v is not None for v in fields.values()) != 1:
            raise ValueError("Operation and payload do not match.")
        return self
