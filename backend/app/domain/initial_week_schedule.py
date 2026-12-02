"""Accepted household schedule ordering for primary composed weeks."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from uuid import UUID

from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MemberMealPatternSelectionDetail
from app.domain.planner import (
    MemberPlannerConstraints,
    PlannerFailureCode,
    PlannerRequest,
    _ordered_slots_v05,
)


class AcceptedScheduleError(ValueError):
    def __init__(self, code: PlannerFailureCode) -> None:
        self.code = code
        super().__init__(code.value)


def _accepted_opportunities(week_start, selections):
    slots: dict[tuple[date, MealRole, int], set[UUID]] = defaultdict(set)
    slot_order: dict[tuple[date, MealRole, int], int] = {}
    for selection in selections:
        for offset in range(7):
            seen: Counter[MealRole] = Counter()
            for order, role in enumerate(selection.roles_for_weekday(offset + 1), 1):
                seen[role] += 1
                key = (week_start + timedelta(days=offset), role, seen[role])
                slots[key].add(selection.selection.member_id)
                slot_order[key] = min(slot_order.get(key, order), order)

    return slots, slot_order


def ordered_accepted_slots(
    *,
    household_id: UUID,
    week_start: date,
    selections: tuple[MemberMealPatternSelectionDetail, ...],
) -> tuple[tuple[date, MealRole, int, tuple[UUID, ...]], ...]:
    """Apply the accepted v0.5 ordering before any recipe or generated plan exists."""
    if type(week_start) is not date or week_start.isoweekday() != 1:
        raise AcceptedScheduleError(PlannerFailureCode.INVALID_WEEK_START)
    if not selections:
        raise AcceptedScheduleError(PlannerFailureCode.NO_MEMBERS)
    if (
        not isinstance(selections, tuple)
        or not all(
            isinstance(s, MemberMealPatternSelectionDetail)
            and s.selection.household_id == household_id
            for s in selections
        )
        or len({s.selection.member_id for s in selections}) != len(selections)
        or len({s.selection.id for s in selections}) != len(selections)
    ):
        raise AcceptedScheduleError(PlannerFailureCode.MISSING_ACCEPTED_PATTERN)
    slots, slot_order = _accepted_opportunities(week_start, selections)
    # This pure v0.5 operation uses schedules only. It never needs a recipe
    # candidate, a fabricated kcal target or a previously generated MealPlan.
    request = PlannerRequest(
        household_id=household_id,
        week_start=week_start,
        members=tuple(
            MemberPlannerConstraints(
                s.selection.member_id, s, reference_energy_kcal=None
            )
            for s in selections
        ),
        candidates=(),
    )
    ordered = _ordered_slots_v05(request, slots, slot_order)
    if ordered is None:
        raise AcceptedScheduleError(PlannerFailureCode.INCOMPATIBLE_SLOT_ORDER)
    return tuple((*key, tuple(sorted(slots[key]))) for key in ordered)
