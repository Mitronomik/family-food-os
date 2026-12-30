"""Dated household opportunities and allocation accounting for the local planner.

Consumes canonical accepted selections. This module neither creates a schedule
nor invents nutrition or serving authority. It is shared by the dated planner
and its calculation/validation path; legacy plans retain their old shape.
"""

from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal as D
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MemberMealPatternSelectionDetail
from app.domain.planner import (
    MemberPlannerConstraints, PlannerRequest, _ordered_slots_v05,
)
from app.services.family_reference_targets import Objectives


class EventError(ValueError):
    """Explicit domain outcome, separate from a feasible planned allocation."""


class FrozenEventModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Attendance(FrozenEventModel):
    member_id: UUID
    selection_id: UUID
    selection_version: int = Field(ge=1)
    position: int = Field(ge=1, le=6)
    share: D = Field(gt=0, le=1, allow_inf_nan=False)
    source: Literal["COOK_RECIPE", "EAT_OUT"] = "COOK_RECIPE"
    energy_target: D | None = Field(default=None, gt=0, allow_inf_nan=False)


class Event(FrozenEventModel):
    day: date
    role: MealRole
    occurrence: int = Field(ge=1, le=6)
    attendees: tuple[Attendance, ...] = Field(min_length=1, max_length=30)

    @property
    def key(self):
        return self.day, self.role, self.occurrence

    @property
    def cooking_members(self):
        return frozenset(a.member_id for a in self.attendees if a.source == "COOK_RECIPE")

    @model_validator(mode="after")
    def unique_members(self):
        if len({a.member_id for a in self.attendees}) != len(self.attendees):
            raise ValueError("Duplicate attendance")
        return self


class DayAllocation(FrozenEventModel):
    day: date
    member_id: UUID
    planned_share: D
    fixed_share: D
    outside_share: D
    reference_energy: D | None
    planned_energy: D | None
    fixed_energy: D | None
    outside_energy: D | None

    @property
    def full_day(self):
        return self.planned_share == 1


class DatedSchedule(FrozenEventModel):
    start: date
    member_ids: tuple[UUID, ...] = Field(min_length=1, max_length=30)
    selections: tuple[MemberMealPatternSelectionDetail, ...]
    events: tuple[Event, ...]
    allocations: tuple[DayAllocation, ...]

    def day_allocation(self, day, member):
        return self.allocations[(day - self.start).days * len(self.member_ids) + member]

    def planned_week_energy(self, member):
        values = [self.day_allocation(self.start + timedelta(days=i), member).planned_energy for i in range(7)]
        return None if None in values else sum(values, D(0))

    def cooking_indices(self, event):
        return tuple(i for i, member in enumerate(self.member_ids) if member in event.cooking_members)


def order_member_slots(start, household_id, selections, weekday_for_date, slots, slot_order):
    """Adapt a local seven-day window to the pinned strict v0.5 ordering helper.

    The helper's date coordinates are Monday-relative. Each actual date maps
    bijectively to its ISO weekday in that coordinate week. Restore actual
    dates and chronological day order afterwards, preserving the helper's
    within-day order and cycle detection. Never generate a strict plan or
    change canonical selections, targets, dates or the frozen source blob.
    """
    monday = start - timedelta(days=start.isoweekday() - 1)
    actual_to_coordinate = {
        start + timedelta(days=i): monday + timedelta(days=weekday_for_date(start + timedelta(days=i)) - 1)
        for i in range(7)
    }
    coordinate_to_actual = {coordinate: actual for actual, coordinate in actual_to_coordinate.items()}
    if len(coordinate_to_actual) != 7:
        raise EventError("INVALID_SCHEDULE")

    def coordinate_key(key):
        day, role, occurrence = key
        return actual_to_coordinate[day], role, occurrence

    request = PlannerRequest(
        household_id=household_id,
        week_start=monday,
        members=tuple(MemberPlannerConstraints(member_id=mid, selection=selection,
                                               reference_energy_kcal=None)
                      for mid, selection in selections.items()),
        candidates=(),
    )
    ordered = _ordered_slots_v05(
        request,
        {coordinate_key(key): members for key, members in slots.items()},
        {coordinate_key(key): position for key, position in slot_order.items()},
    )
    if ordered is None:
        return None
    restored = [(coordinate_to_actual[day], role, occurrence) for day, role, occurrence in ordered]
    return tuple(sorted(restored, key=lambda key: key[0]))


def compile_schedule(start: date, household_id: UUID, member_ids: tuple[UUID, ...],
                     selections: tuple[MemberMealPatternSelectionDetail, ...],
                     objectives: tuple[Objectives, ...], *, eat_out=frozenset()) -> DatedSchedule:
    """Compile actual calendar weekdays, retaining each accepted occurrence.

    eat_out contains explicitly assigned (member, date, role, occurrence) keys.
    No food is planned or credited as intake for a fixed out-of-home event.
    """
    if (not member_ids or len(set(member_ids)) != len(member_ids)
            or len(member_ids) != len(selections) or len(objectives) != len(member_ids)
            or start > date(9999, 12, 17)):
        raise EventError("INVALID_SCHEDULE")
    selected = {s.selection.member_id: s for s in selections}
    if set(selected) != set(member_ids) or any(s.selection.household_id != household_id for s in selections):
        raise EventError("INVALID_SCHEDULE_SCOPE")
    slots, slot_order, attendees = defaultdict(set), {}, defaultdict(list)
    allocations = []
    consumed_fixed = set()
    for offset in range(7):
        day = start + timedelta(days=offset)
        for i, member in enumerate(member_ids):
            selection = selected[member]
            points = objectives[i]
            if len(points) != 4:
                raise EventError("INVALID_OBJECTIVES")
            energy = points[0]
            if energy is not None and energy.lower != energy.upper:
                raise EventError("INVALID_ENERGY_POINT")
            energy = energy.lower if energy is not None else None
            opportunities = selection.opportunities_for_weekday(day.isoweekday())
            if not opportunities or any(x.energy_share is None for x in opportunities):
                raise EventError("MISSING_ENERGY_ALLOCATION")
            share = sum((x.energy_share for x in opportunities), D(0))
            if share > 1:
                raise EventError("MISSING_ENERGY_ALLOCATION")
            seen, planned, fixed = Counter(), D(0), D(0)
            for x in opportunities:
                seen[x.role] += 1
                key = day, x.role, seen[x.role]
                fixed_key = member, *key
                outside = fixed_key in eat_out
                if outside:
                    fixed += x.energy_share
                    consumed_fixed.add(fixed_key)
                else:
                    planned += x.energy_share
                slots[key].add(member)
                slot_order[key] = min(slot_order.get(key, x.position), x.position)
                attendees[key].append(Attendance(member_id=member, selection_id=selection.selection.id,
                    selection_version=selection.selection.version_number, position=x.position,
                    share=x.energy_share, source="EAT_OUT" if outside else "COOK_RECIPE",
                    energy_target=None if energy is None else energy*x.energy_share))
            def allocation(s):
                return None if energy is None else energy*s
            allocations.append(DayAllocation(day=day, member_id=member, planned_share=planned,
                fixed_share=fixed, outside_share=1-share, reference_energy=energy,
                planned_energy=allocation(planned), fixed_energy=allocation(fixed), outside_energy=allocation(1-share)))
    if consumed_fixed != eat_out:
        raise EventError("INVALID_FIXED_EVENT")
    ordered = order_member_slots(start, household_id, selected, date.isoweekday, slots, slot_order)
    if ordered is None:
        raise EventError("INCOMPATIBLE_SLOT_ORDER")
    events = tuple(Event(day=day, role=role, occurrence=occurrence, attendees=tuple(attendees[day, role, occurrence]))
                   for day, role, occurrence in ordered)
    return DatedSchedule(start=start, member_ids=member_ids, selections=tuple(selected[m] for m in member_ids),
                         events=events, allocations=tuple(allocations))
