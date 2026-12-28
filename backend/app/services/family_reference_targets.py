"""PC1 reference objectives; no new nutrition method or persisted profile authority."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from hashlib import sha256
import json
from typing import Literal
from uuid import UUID

from app.domain.households import HouseholdMember
from app.domain.nutrition_targets import (
    MemberReferenceNutritionTarget,
    calculate_member_reference_target,
)

CONTEXT_POLICY = "ADULT_MAINTENANCE_CONTEXT_V1"
Mode = Literal["reference", "manual", "unscored"]


@dataclass(frozen=True)
class Objective:
    """Point (lower == upper) or closed positive reference interval."""

    lower: Decimal
    upper: Decimal

    def __post_init__(self):
        if not all(isinstance(v, Decimal) and v.is_finite() for v in (self.lower, self.upper)):
            raise ValueError("Invalid reference bounds.")
        if not 0 < self.lower <= self.upper:
            raise ValueError("Invalid reference bounds.")

    def distance(self, value: Decimal, count: int = 1) -> Decimal:
        lower, upper = self.lower * count, self.upper * count
        if value < lower:
            return value - lower
        if value > upper:
            return value - upper
        return Decimal(0)

    def loss(self, value: Decimal) -> Decimal:
        delta = self.distance(value)
        bound = self.lower if delta < 0 else self.upper
        return (delta / bound) ** 2


Objectives = tuple[Objective | None, ...]


def context_basis(member: HouseholdMember) -> str:
    data = [str(member.id), member.birth_date.isoformat() if member.birth_date else None,
            member.sex, member.goal]
    return sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class ContextConfirmation:
    member_id: UUID
    policy: str
    confirmed_at: datetime
    basis: str

    def applies_to(self, member: HouseholdMember) -> bool:
        return (self.member_id == member.id and self.policy == CONTEXT_POLICY
                and self.confirmed_at.tzinfo is not None
                and self.confirmed_at.utcoffset() is not None
                and self.basis == context_basis(member))


def update_confirmation(member: HouseholdMember, previous: ContextConfirmation | None,
                        *, previous_mode: Mode | None, mode: Mode,
                        confirm: bool | None, now: datetime) -> ContextConfirmation | None:
    """Called by the server after resolving a canonical member, never from a client record."""
    if mode != "reference" or confirm is False:
        return None
    if confirm is True:
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Confirmation requires an aware timestamp.")
        return ContextConfirmation(member.id, CONTEXT_POLICY, now, context_basis(member))
    if previous_mode == "reference" and previous and previous.applies_to(member):
        return previous
    return None


@dataclass(frozen=True)
class MemberObjectives:
    mode: Mode
    status: str
    objectives: Objectives
    confirmation: ContextConfirmation | None
    reference: MemberReferenceNutritionTarget | None = None


def select_objectives(member: HouseholdMember, *, as_of_date: date, mode: Mode,
                      manual: tuple[Decimal | None, ...],
                      confirmation: ContextConfirmation | None) -> MemberObjectives:
    """No fallback by inference: unsupported reference mode never supplies objectives.

    The caller must enforce household/food eligibility before invoking the planner.
    The four positions match the existing family solver: energy, protein, fat, carb.
    """
    empty = (None,) * 4
    if not member.active:
        return MemberObjectives(mode, "INACTIVE_MEMBER", empty, confirmation)
    if mode == "manual":
        if len(manual) != 4:
            raise ValueError("Expected four manual goals.")
        points = tuple(None if v is None or v == 0 else Objective(v, v) for v in manual)
        return MemberObjectives(mode, "MANUAL", points, None)
    if mode == "unscored":
        return MemberObjectives(mode, "UNSCORED", empty, None)
    if mode != "reference":
        raise ValueError("Unknown target mode.")
    if not confirmation or not confirmation.applies_to(member):
        return MemberObjectives(mode, "CONTEXT_NOT_CONFIRMED", empty, confirmation)
    if member.goal != "maintain":
        return MemberObjectives(mode, "UNSUPPORTED_GOAL", empty, confirmation)
    reference = calculate_member_reference_target(member, as_of_date=as_of_date)
    if reference.age_years is None or reference.age_years < 19:
        return MemberObjectives(mode, "UNSUPPORTED_AGE", empty, confirmation)
    energy = reference.reference_energy_kcal
    ranges = (reference.protein, reference.fat, reference.carbohydrate)
    if energy is None or any(r is None for r in ranges):
        return MemberObjectives(mode, "REFERENCE_UNAVAILABLE", empty, confirmation)
    objectives = (Objective(energy, energy),) + tuple(
        Objective(r.min_g, r.max_g) for r in ranges if r is not None
    )
    return MemberObjectives(mode, "REFERENCE_ESTIMATE", objectives, confirmation, reference)
