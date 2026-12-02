"""Finite engineering controls. No test fixture is a source of catalogue policy."""

from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

import pytest
from app.domain.composite_lunch_selection import (
    LunchComponentFacts,
    LunchSelectionStatus,
    QualifiedLunchStructure,
    select_composite_lunch,
)
from app.domain.meal_compositions import (
    CourseCardinality,
    DraftMealStructureRule,
    MealCourseKind,
    RequiredCourseCoverage,
)
from app.domain.meal_patterns import MealRole
from app.tests.test_meal_compositions import _case


def _control(members=2):
    plan, people, (_, anchor, _) = _case(members=members)
    first, lean, rich = anchor, uuid4(), uuid4()
    rule = DraftMealStructureRule(
        "TEST_COMPATIBLE_LUNCH",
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
            version,
            course,
            f"test-source/{name}/v1",
            Decimal(kcal),
            frozenset({uuid4()}),
            True,
            frozenset({Decimal(1), Decimal(2)}),
        )
        for version, course, name, kcal in (
            (first, MealCourseKind.FIRST, "shared", 100),
            (lean, MealCourseKind.SECOND, "lean", 200),
            (rich, MealCourseKind.SECOND, "rich", 350),
        )
    )
    structure = QualifiedLunchStructure(
        plan.plan.id,
        plan.events[0].id,
        rule,
        "test-reviewed-pool",
        facts,
        {
            member: {row.recipe_version_id: Decimal(1) for row in facts}
            for member in people
        },
        {
            member: {MealCourseKind.FIRST: 1, MealCourseKind.SECOND: 1}
            for member in people
        },
    )
    return plan, people, structure


def _select(plan, people, structure, *, targets=None, exclusions=None, **kw):
    return select_composite_lunch(
        plan,
        plan.events[0].id,
        targets_kcal=dict(
            zip(people, targets or [Decimal(300)] * len(people), strict=True)
        ),
        options=(structure,),
        exclusions_by_member=exclusions
        if exclusions is not None
        else {m: frozenset() for m in people},
        **kw,
    )


def test_whole_lunch_selects_shared_first_and_individual_seconds_from_pool():
    plan, people, pool = _control()
    first, lean, rich = pool.components
    a, b = people
    exclusions = {a: rich.present_food_ids, b: frozenset()}
    result = _select(
        plan, people, pool, targets=[Decimal(300), Decimal(450)], exclusions=exclusions
    )
    assert result.status == LunchSelectionStatus.PROPOSED
    assert dict(result.residuals_kcal) == {a: 0, b: 0}
    proposal = result.proposal
    versions = {c.position: c.recipe_version_id for c in proposal.components}
    assert {
        (s.member_id, versions[s.component_position]) for s in proposal.servings
    } == {
        (a, first.recipe_version_id),
        (b, first.recipe_version_id),
        (a, lean.recipe_version_id),
        (b, rich.recipe_version_id),
    }
    # Reversed candidate/offer ordering yields the same semantic proposal.
    reordered = replace(
        pool,
        components=tuple(reversed(pool.components)),
        fixed_factors_by_member={
            m: dict(reversed(tuple(v.items())))
            for m, v in reversed(tuple(pool.fixed_factors_by_member.items()))
        },
    )
    assert (
        _select(
            plan,
            people,
            reordered,
            targets=[Decimal(300), Decimal(450)],
            exclusions=exclusions,
        )
        == result
    )
    lighter = _select(
        plan, people, pool, targets=[Decimal(300), Decimal(300)], exclusions=exclusions
    )
    assert {c.recipe_version_id for c in lighter.proposal.components} == {
        first.recipe_version_id,
        lean.recipe_version_id,
    }


def test_unknown_optional_can_be_omitted_but_unknown_required_blocks():
    plan, people, pool = _control(members=1)
    first, lean, rich = pool.components
    rule = replace(
        pool.rule,
        requirements=(
            *pool.rule.requirements,
            CourseCardinality(MealCourseKind.DESSERT, 0, 1),
        ),
    )
    dessert = replace(rich, course=MealCourseKind.DESSERT, kcal_per_serving=None)
    pool = replace(
        pool,
        rule=rule,
        components=(first, lean, dessert),
        member_course_maxima={
            m: {**limits, MealCourseKind.DESSERT: 1}
            for m, limits in pool.member_course_maxima.items()
        },
    )
    result = _select(plan, people, pool)
    assert {p.recipe_version_id for p in result.proposal.components} == {
        first.recipe_version_id,
        lean.recipe_version_id,
    }
    hole = replace(pool, components=(first, replace(lean, batch_factors=None), dessert))
    outcome = _select(plan, people, hole)
    assert outcome.status == LunchSelectionStatus.MISSING_EVIDENCE
    assert "BATCH_SCALE_UNKNOWN" in outcome.reasons


def test_standalone_preserves_one_recipe_and_one_serving_per_member():
    plan, people, pool = _control()
    first = pool.components[0]
    single = replace(
        pool,
        standalone=True,
        member_course_maxima={m: {MealCourseKind.FIRST: 1} for m in people},
        components=(first,),
        rule=replace(pool.rule, requirements=pool.rule.requirements[:1]),
        fixed_factors_by_member={
            m: {first.recipe_version_id: Decimal(1)} for m in people
        },
    )
    result = _select(plan, people, single)
    assert result.proposal is None
    assert result.standalone_recipe_version_id == plan.events[0].recipe_version_id
    assert len(result.standalone_servings) == len(people)
    assert dict(result.residuals_kcal) == {m: Decimal(-200) for m in people}


def test_unknown_membership_exact_energy_and_out_of_scope_portions():
    plan, people, pool = _control(members=1)
    a = people[0]
    first, lean, rich = pool.components
    exclusions = {a: frozenset({uuid4()})}
    unknown = replace(
        pool, components=(replace(first, membership_complete=False), lean, rich)
    )
    assert (
        _select(plan, people, unknown, exclusions=exclusions).status
        == LunchSelectionStatus.MISSING_EVIDENCE
    )
    # Fixed scale 1 is qualified per member, but the prepared batch has no
    # applicable scale. Even 100+200 == 300 cannot admit this combination.
    not_applicable = replace(
        pool,
        components=(replace(first, batch_factors=frozenset({Decimal(2)})), lean, rich),
    )
    assert (
        _select(plan, people, not_applicable).status == LunchSelectionStatus.INFEASIBLE
    )
    assert (
        _select(
            plan, people, not_applicable, open_evidence=("OTHER_LUNCH_UNASSESSED",)
        ).status
        == LunchSelectionStatus.MISSING_EVIDENCE
    )


def test_anchor_attendance_scope_budget_and_preference_snapshot():
    plan, people, pool = _control(members=1)
    member = people[0]
    assert (
        _select(plan, people, pool, search_limit=1).status
        == LunchSelectionStatus.SEARCH_LIMIT
    )
    assert (
        _select(plan, people, replace(pool, plan_id=uuid4())).status
        == LunchSelectionStatus.INVALID_INPUT
    )
    assert (
        select_composite_lunch(
            plan,
            plan.events[0].id,
            targets_kcal={member: Decimal(300)},
            options=(pool,),
        ).status
        == LunchSelectionStatus.MISSING_EVIDENCE
    )
    no_anchor = replace(
        pool,
        fixed_factors_by_member={
            member: {r.recipe_version_id: Decimal(1) for r in pool.components[1:]}
        },
    )
    assert _select(plan, people, no_anchor).status == LunchSelectionStatus.INFEASIBLE
    breakfast = replace(
        plan, events=(replace(plan.events[0], role=MealRole.BREAKFAST),)
    )
    assert (
        _select(breakfast, people, pool).status == LunchSelectionStatus.UNSUPPORTED_ROLE
    )


@pytest.mark.parametrize(
    "factor",
    [
        Decimal("1.0000001"),
        Decimal("1.0000000"),
        Decimal(1_000_000_000_000),
        Decimal("NaN"),
        Decimal(-1),
    ],
)
def test_bad_factor_cannot_be_rounded_into_an_admissible_result(factor):
    plan, people, pool = _control(members=1)
    member = people[0]
    amounts = {
        **pool.fixed_factors_by_member[member],
        pool.components[0].recipe_version_id: factor,
    }
    assert (
        _select(
            plan, people, replace(pool, fixed_factors_by_member={member: amounts})
        ).status
        == LunchSelectionStatus.INVALID_INPUT
    )


def test_family_course_maximum_cannot_give_both_second_variants_to_one_member():
    plan, people, pool = _control(members=1)
    result = _select(plan, people, pool, targets=[Decimal(650)])
    assert len(result.proposal.components) == 2
    assert dict(result.residuals_kcal) == {people[0]: Decimal(-200)}


def test_conflicting_versions_cannot_vote_for_different_energy_values():
    plan, people, pool = _control(members=1)
    first, lean, rich = pool.components
    changed = replace(
        pool, components=(replace(first, kcal_per_serving=Decimal(99)), lean, rich)
    )
    choice = select_composite_lunch(
        plan,
        plan.events[0].id,
        targets_kcal={people[0]: Decimal(300)},
        options=(pool, changed),
        exclusions_by_member={people[0]: frozenset()},
    )
    assert choice.status == LunchSelectionStatus.INVALID_INPUT
    assert "CONFLICTING_RECIPE_VERSION" in choice.reasons


def test_known_zero_energy_component_and_shared_preparation_break_ties():
    plan, people, pool = _control()
    anchor, lean, rich = pool.components
    pool = replace(
        pool,
        components=(
            replace(anchor, kcal_per_serving=Decimal(0)),
            lean,
            replace(rich, kcal_per_serving=lean.kcal_per_serving),
        ),
    )
    # Only the second member must avoid the earlier-sorting second course.
    # Both members can share the other second at exactly the energy target.
    a, b = people
    result = _select(
        plan,
        people,
        pool,
        targets=[Decimal(200), Decimal(200)],
        exclusions={a: frozenset(), b: lean.present_food_ids},
    )
    assert result.status == LunchSelectionStatus.PROPOSED
    assert dict(result.residuals_kcal) == {a: 0, b: 0}
    assert [c.recipe_version_id for c in result.proposal.components] == [
        anchor.recipe_version_id,
        rich.recipe_version_id,
    ]


def test_one_applicability_pin_cannot_broaden_the_approved_batch_scale():
    plan, people, pool = _control(members=1)
    first, lean, rich = pool.components
    restricted = replace(
        pool,
        components=(replace(first, batch_factors=frozenset({Decimal(2)})), lean, rich),
    )
    assert _select(plan, people, restricted).status == LunchSelectionStatus.INFEASIBLE
    for options in ((restricted, pool), (pool, restricted)):
        result = select_composite_lunch(
            plan,
            plan.events[0].id,
            targets_kcal={people[0]: Decimal(300)},
            options=options,
            exclusions_by_member={people[0]: frozenset()},
        )
        assert result.status == LunchSelectionStatus.INVALID_INPUT
        assert result.reasons == ("CONFLICTING_QUALIFICATION_PIN",)


@pytest.mark.parametrize("field", ["member_course_maxima", "fixed_factors_by_member"])
@pytest.mark.parametrize("nested", [False, True])
def test_malformed_member_maps_return_a_typed_error(field, nested):
    plan, people, pool = _control(members=1)
    bad = replace(pool, **{field: {people[0]: None} if nested else None})
    assert _select(plan, people, bad).status == LunchSelectionStatus.INVALID_INPUT
