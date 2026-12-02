"""Finite engineering controls for a new scheduled slot, before a plan exists."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from app.domain.composite_lunch_selection import (
    JointLunchPortions,
    LunchComponentFacts,
    LunchMassBounds,
    LunchPortionChoice,
    LunchSelectionStatus,
    QualifiedLunchStructure,
    select_composite_lunch,
    select_initial_lunch,
)
from app.domain.initial_week_schedule import (
    AcceptedScheduleError,
    ordered_accepted_slots,
)
from app.domain.meal_compositions import (
    CourseCardinality,
    DraftMealStructureRule,
    MealCourseKind,
    RequiredCourseCoverage,
)
from app.domain.meal_patterns import MealRole
from app.domain.planner import PlannerFailureCode
from app.tests.test_meal_compositions import _case
from app.tests.test_planner_ordering_v05 import WEEK_START, selection, uid


def _initial_input(members):
    rule = DraftMealStructureRule(
        "technical-lunch",
        1,
        MealRole.LUNCH,
        (
            CourseCardinality(MealCourseKind.FIRST, 1, 1),
            CourseCardinality(MealCourseKind.SECOND, 1, 2),
        ),
        RequiredCourseCoverage.PER_PARTICIPANT,
    )
    facts = tuple(
        LunchComponentFacts(
            uuid4(),
            kind,
            name,
            Decimal(energy),
            frozenset({uuid4()}),
            True,
            frozenset({Decimal(1), Decimal(2)}),
            "technical-nutrition",
        )
        for kind, name, energy in (
            (MealCourseKind.FIRST, "first", 100),
            (MealCourseKind.SECOND, "lean", 200),
            (MealCourseKind.SECOND, "rich", 350),
        )
    )
    pool = QualifiedLunchStructure(
        uuid4(),
        uuid4(),
        rule,
        "technical-compatible-lunch",
        facts,
        {member: {} for member in members},
        {
            member: {MealCourseKind.FIRST: 1, MealCourseKind.SECOND: 1}
            for member in members
        },
        joint_portions=JointLunchPortions(
            {
                member: {
                    c.recipe_version_id: (LunchPortionChoice(Decimal(1), Decimal(80)),)
                    for c in facts
                }
                for member in members
            },
            {member: LunchMassBounds(Decimal(100), Decimal(200)) for member in members},
        ),
    )
    return {
        "plan_id": pool.plan_id,
        "event_id": pool.event_id,
        "member_ids": members,
        "role": MealRole.LUNCH,
        "options": (pool,),
        "targets_kcal": {m: Decimal(450) for m in members},
        "exclusions_by_member": {m: frozenset() for m in members},
    }


def test_choose_initial_lunch_from_recipient_specific_joint_options_before_plan_exists():
    a, b = uuid4(), uuid4()
    args = _initial_input((a, b))
    (pool,) = args["options"]
    first, lean, rich = pool.components
    args["exclusions_by_member"][a] = rich.present_food_ids
    result = select_initial_lunch(**args)
    assert result.status == LunchSelectionStatus.PROPOSED
    assert (result.proposal.plan_id, result.proposal.event_id) == (
        pool.plan_id,
        pool.event_id,
    )
    versions = {c.position: c.recipe_version_id for c in result.proposal.components}
    assert {
        (s.member_id, versions[s.component_position]) for s in result.proposal.servings
    } == {
        (a, first.recipe_version_id),
        (a, lean.recipe_version_id),
        (b, first.recipe_version_id),
        (b, rich.recipe_version_id),
    }
    assert dict(result.edible_mass_g_by_member) == {a: Decimal(160), b: Decimal(160)}
    assert (
        select_initial_lunch(
            **{
                **args,
                "member_ids": (b, a),
                "options": (
                    replace(pool, components=tuple(reversed(pool.components))),
                ),
            }
        )
        == result
    )


def test_new_slot_does_not_weaken_predecessors_required_recipe():
    plan, people, _ = _case()
    args = _initial_input(tuple(people))
    pool = replace(args["options"][0], plan_id=plan.plan.id, event_id=plan.events[0].id)
    assert plan.events[0].recipe_version_id not in {
        c.recipe_version_id for c in pool.components
    }
    assert select_initial_lunch(**args).status == LunchSelectionStatus.PROPOSED
    assert (
        select_composite_lunch(
            plan,
            plan.events[0].id,
            targets_kcal=args["targets_kcal"],
            options=(pool,),
            exclusions_by_member=args["exclusions_by_member"],
            require_joint_portions=True,
        ).status
        == LunchSelectionStatus.INFEASIBLE
    )


def test_missing_joint_authority_and_known_impossible_options_remain_distinct():
    member = uuid4()
    args = _initial_input((member,))
    (pool,) = args["options"]
    assert (
        select_initial_lunch(**{**args, "options": ()}).status
        == LunchSelectionStatus.MISSING_EVIDENCE
    )
    assert (
        select_initial_lunch(**{**args, "exclusions_by_member": None}).status
        == LunchSelectionStatus.MISSING_EVIDENCE
    )
    assert (
        select_initial_lunch(
            **{**args, "options": (replace(pool, qualification_pin=""),)}
        ).status
        == LunchSelectionStatus.MISSING_EVIDENCE
    )
    assert (
        select_initial_lunch(
            **{**args, "options": (replace(pool, joint_portions=None),)}
        ).status
        == LunchSelectionStatus.MISSING_EVIDENCE
    )
    assert (
        select_initial_lunch(**{**args, "event_id": uuid4()}).status
        == LunchSelectionStatus.INVALID_INPUT
    )
    assert (
        select_initial_lunch(**{**args, "member_ids": (member, member)}).status
        == LunchSelectionStatus.INVALID_INPUT
    )
    assert (
        select_initial_lunch(**{**args, "role": MealRole.DINNER}).status
        == LunchSelectionStatus.UNSUPPORTED_ROLE
    )
    blocked_first = {member: pool.components[0].present_food_ids}
    assert (
        select_initial_lunch(**{**args, "exclusions_by_member": blocked_first}).status
        == LunchSelectionStatus.INFEASIBLE
    )


def test_accepted_schedule_orders_repeated_roles_and_preserves_exact_attendance():
    a, b = uid(2), uid(3)
    sel_a = selection(
        a,
        (
            (MealRole.LUNCH, Decimal(".20")),
            (MealRole.SNACK, Decimal(".1")),
            (MealRole.LUNCH, Decimal(".2")),
        ),
    )
    sel_b = selection(b, ((MealRole.SNACK, Decimal(".1")),))
    args = {
        "household_id": uid(1),
        "week_start": WEEK_START,
        "selections": (sel_a, sel_b),
    }
    expected = tuple(
        (WEEK_START + timedelta(days=d), role, occ, attendees)
        for d in range(7)
        for role, occ, attendees in (
            (MealRole.LUNCH, 1, (a,)),
            (MealRole.SNACK, 1, (a, b)),
            (MealRole.LUNCH, 2, (a,)),
        )
    )
    assert ordered_accepted_slots(**args) == expected
    assert ordered_accepted_slots(**{**args, "selections": (sel_b, sel_a)}) == expected
    for changes, reason in (
        (
            {"week_start": WEEK_START + timedelta(days=1)},
            PlannerFailureCode.INVALID_WEEK_START,
        ),
        ({"household_id": uid(9)}, PlannerFailureCode.MISSING_ACCEPTED_PATTERN),
        ({"selections": (sel_a, sel_a)}, PlannerFailureCode.MISSING_ACCEPTED_PATTERN),
        ({"selections": ()}, PlannerFailureCode.NO_MEMBERS),
        (
            {
                "selections": (
                    sel_a,
                    selection(
                        b,
                        (
                            (MealRole.SNACK, Decimal(".1")),
                            (MealRole.LUNCH, Decimal(".2")),
                        ),
                    ),
                )
            },
            PlannerFailureCode.INCOMPATIBLE_SLOT_ORDER,
        ),
    ):
        with pytest.raises(AcceptedScheduleError) as caught:
            ordered_accepted_slots(**{**args, **changes})
        assert caught.value.code == reason


def test_initial_complex_single_dish_returns_only_an_ordinary_serving():
    member = uuid4()
    args = _initial_input((member,))
    (pool,) = args["options"]
    first = pool.components[0]
    single = replace(
        pool,
        rule=replace(pool.rule, requirements=(CourseCardinality(first.course, 1, 1),)),
        components=(first,),
        member_course_maxima={member: {first.course: 1}},
        standalone=True,
        joint_portions=JointLunchPortions(
            {
                member: {
                    first.recipe_version_id: (
                        LunchPortionChoice(Decimal(1), Decimal(80)),
                    )
                }
            },
            {member: LunchMassBounds(Decimal(75), Decimal(85))},
        ),
    )
    result = select_initial_lunch(**{**args, "options": (single,)})
    assert result.status == LunchSelectionStatus.PROPOSED
    assert result.proposal is None
    assert result.standalone_recipe_version_id == first.recipe_version_id
    (serving,) = result.standalone_servings
    assert (serving.member_id, serving.portion_servings) == (member, Decimal(1))
    assert (
        select_initial_lunch(**{**args, "options": (single,), "search_limit": 1}).status
        == LunchSelectionStatus.SEARCH_LIMIT
    )


def test_initial_qualification_withholds_unresolved_composition_for_a_selected_course():
    member = uuid4()
    args = _initial_input((member,))
    (pool,) = args["options"]
    first, lean, rich = pool.components
    pool = replace(
        pool, components=(replace(first, membership_complete=False), lean, rich)
    )
    result = select_initial_lunch(**{**args, "options": (pool,)})
    assert result.status == LunchSelectionStatus.MISSING_EVIDENCE
    assert "INGREDIENT_MEMBERSHIP_UNRESOLVED" in result.reasons


def test_initial_qualification_uses_complete_alternative_to_unknown_ingredient_list():
    member = uuid4()
    args = _initial_input((member,))
    (pool,) = args["options"]
    first, lean, rich = pool.components
    pool = replace(
        pool, components=(first, lean, replace(rich, membership_complete=False))
    )
    result = select_initial_lunch(**{**args, "options": (pool,)})
    assert result.status == LunchSelectionStatus.PROPOSED
    assert {c.recipe_version_id for c in result.proposal.components} == {
        first.recipe_version_id,
        lean.recipe_version_id,
    }
