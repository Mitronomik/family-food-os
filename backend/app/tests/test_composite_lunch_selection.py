"""Finite engineering controls. No test fixture is a source of catalogue policy."""

from dataclasses import replace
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
)
from app.domain.meal_compositions import (
    CourseCardinality,
    DraftMealStructureRule,
    MealCourseKind,
    RequiredCourseCoverage,
)
from app.domain.meal_patterns import MealRole
from app.domain.recipe_nutrition_v2 import NUTRIENT_CODES, CanonicalNutrientAmount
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


def _joint_control(members=1):
    plan, people, pool = _control(members)
    # Technical, independent measured masses and per-base-Serving vectors.
    pool = replace(
        pool,
        components=tuple(
            replace(
                recipe,
                nutrition_pin=f"test-method/{recipe.recipe_version_id}",
                nutrients_per_serving=(
                    CanonicalNutrientAmount("PROTEIN", protein),
                    CanonicalNutrientAmount("SODIUM", sodium),
                ),
                batch_factors=frozenset(Decimal(i) / 2 for i in range(1, 5)),
            )
            for recipe, protein, sodium in zip(
                pool.components,
                (Decimal(2), Decimal(5), None),
                (Decimal(0), None, Decimal(3)),
                strict=True,
            )
        ),
    )
    choices = {
        row.recipe_version_id: (
            LunchPortionChoice(Decimal("0.5"), Decimal(half_mass)),
            LunchPortionChoice(Decimal(1), Decimal(full_mass)),
        )
        for row, half_mass, full_mass in zip(
            pool.components, (53, 65, 87), (105, 117, 171), strict=True
        )
    }
    return (
        plan,
        people,
        replace(
            pool,
            fixed_factors_by_member={m: {} for m in people},
            joint_portions=JointLunchPortions(
                choices_by_member={m: choices for m in people},
                mass_bounds_by_member={
                    m: LunchMassBounds(Decimal(1), Decimal(1000)) for m in people
                },
            ),
        ),
    )


def test_discrete_factors_change_joint_meal_and_return_nullable_per_recipient_nutrients():
    plan, people, pool = _joint_control(2)
    a, b = people
    first, lean, rich = pool.components
    selection = _select(
        plan,
        people,
        pool,
        targets=[Decimal(250), Decimal(400)],
        exclusions={a: rich.present_food_ids, b: lean.present_food_ids},
    )
    assert dict(selection.residuals_kcal) == {a: Decimal(0), b: Decimal(0)}
    assert dict(selection.edible_mass_g_by_member) == {a: 53 + 117, b: 53 + 171}
    totals = {
        m: {n.code: n.amount for n in values}
        for m, values in selection.nutrients_by_member
    }
    assert set(totals[a]) == set(totals[b]) == set(NUTRIENT_CODES)
    assert (totals[a]["PROTEIN"], totals[b]["PROTEIN"]) == (Decimal(6), None)
    assert (totals[a]["SODIUM"], totals[b]["SODIUM"]) == (None, Decimal(3))
    assert (totals[a]["ENERGY_KCAL"], totals[b]["ENERGY_KCAL"]) == (
        Decimal(250),
        Decimal(400),
    )
    assert all(r.nutrition_pin in selection.evidence_pins for r in (first, lean, rich))


def test_combined_measured_mass_overrides_exact_energy_before_ranking():
    plan, people, pool = _joint_control()
    m = people[0]
    joint = replace(
        pool.joint_portions,
        mass_bounds_by_member={m: LunchMassBounds(Decimal(118), Decimal(118))},
    )
    selection = _select(
        plan, people, replace(pool, joint_portions=joint), targets=[Decimal(300)]
    )
    assert dict(selection.edible_mass_g_by_member) == {m: Decimal(118)}
    assert dict(selection.residuals_kcal) == {m: Decimal(-150)}
    assert [s.portion_servings for s in selection.proposal.servings] == [
        Decimal("0.5")
    ] * 2
    # The next representable mass in the fixture lies outside this interval.
    out = replace(
        joint, mass_bounds_by_member={m: LunchMassBounds(Decimal(119), Decimal(120))}
    )
    assert (
        _select(plan, people, replace(pool, joint_portions=out)).status
        == LunchSelectionStatus.INFEASIBLE
    )


def test_unknown_selected_mass_or_missing_whole_meal_scope_does_not_prove_infeasible():
    plan, people, pool = _joint_control()
    m = people[0]
    joint = pool.joint_portions
    first = pool.components[0].recipe_version_id
    unknown = {
        **joint.choices_by_member[m],
        first: (LunchPortionChoice(Decimal("0.5"), None),),
    }
    joint = replace(joint, choices_by_member={m: unknown})
    missing = _select(plan, people, replace(pool, joint_portions=joint))
    assert missing.status == LunchSelectionStatus.MISSING_EVIDENCE
    assert "PORTION_EDIBLE_MASS_UNKNOWN" in missing.reasons
    bounds_missing = replace(pool.joint_portions, mass_bounds_by_member={})
    assert _select(
        plan, people, replace(pool, joint_portions=bounds_missing)
    ).reasons == ("MEAL_MASS_BOUNDS_UNKNOWN",)
    # A known term already exceeds the ceiling even if another term is unknown.
    exceeded = replace(
        joint, mass_bounds_by_member={m: LunchMassBounds(Decimal(1), Decimal(64))}
    )
    assert (
        _select(plan, people, replace(pool, joint_portions=exceeded)).status
        == LunchSelectionStatus.INFEASIBLE
    )


def test_budget_counts_discrete_choices_once_and_reversing_offers_replays_result():
    plan, people, pool = _joint_control()
    m = people[0]
    # Three axes, each with omit, half and full. A feasible prefix is insufficient.
    assert (
        _select(plan, people, pool, search_limit=26).status
        == LunchSelectionStatus.SEARCH_LIMIT
    )
    expected = _select(plan, people, pool, search_limit=27)
    assert expected.status == LunchSelectionStatus.PROPOSED
    joint = pool.joint_portions
    reordered = replace(
        joint,
        choices_by_member={
            m: {
                v: tuple(reversed(choices))
                for v, choices in reversed(tuple(joint.choices_by_member[m].items()))
            }
        },
    )
    assert (
        _select(
            plan,
            people,
            replace(
                pool,
                components=tuple(reversed(pool.components)),
                joint_portions=reordered,
            ),
            search_limit=27,
        )
        == expected
    )
    # The same qualification pin cannot assign a different mass to the same choice.
    v = pool.components[0].recipe_version_id
    row = dict(joint.choices_by_member[m])
    row[v] = (replace(row[v][0], edible_mass_g=Decimal(54)), row[v][1])
    other = replace(pool, joint_portions=replace(joint, choices_by_member={m: row}))
    for options in ((other, pool), (pool, other)):
        result = select_composite_lunch(
            plan,
            plan.events[0].id,
            targets_kcal={m: Decimal(300)},
            options=options,
            exclusions_by_member={m: frozenset()},
            search_limit=1,
        )
        assert result.reasons == ("CONFLICTING_QUALIFICATION_PIN",)


def test_joint_mode_requires_physical_and_nutrition_evidence():
    plan, people, legacy = _control(1)
    assert _select(plan, people, legacy, require_joint_portions=True).reasons == (
        "JOINT_PORTION_EVIDENCE_MISSING",
    )
    plan, people, pool = _joint_control()
    first, *other = pool.components
    hole = replace(pool, components=(replace(first, nutrition_pin=None), *other))
    assert _select(plan, people, hole).reasons == ("NUTRITION_METHOD_UNKNOWN",)
    disagree = replace(
        first,
        nutrients_per_serving=(CanonicalNutrientAmount("ENERGY_KCAL", Decimal(99)),),
    )
    assert (
        _select(plan, people, replace(pool, components=(disagree, *other))).status
        == LunchSelectionStatus.INVALID_INPUT
    )


def test_continuous_domain_is_distinct_from_an_empty_finite_offer():
    plan, people, pool = _joint_control()
    m = people[0]
    first, lean, rich = pool.components
    joint = pool.joint_portions

    def outcome(**changes):
        offers = {
            row.recipe_version_id: changes.get(
                row.course.value, joint.choices_by_member[m][row.recipe_version_id]
            )
            for row in pool.components
        }
        return _select(
            plan,
            people,
            replace(pool, joint_portions=replace(joint, choices_by_member={m: offers})),
        )

    assert outcome(**{first.course.value: None}).reasons == (
        "PORTION_DOMAIN_NOT_FINITE",
    )
    assert outcome(**{first.course.value: ()}).status == LunchSelectionStatus.INFEASIBLE
    unknown_rich = {**joint.choices_by_member[m], rich.recipe_version_id: None}
    selected = _select(
        plan,
        people,
        replace(
            pool, joint_portions=replace(joint, choices_by_member={m: unknown_rich})
        ),
    )
    assert {part.recipe_version_id for part in selected.proposal.components} == {
        first.recipe_version_id,
        lean.recipe_version_id,
    }


def test_unknown_explicit_energy_disagrees_with_known_kcal_and_factors_cannot_round():
    plan, people, pool = _joint_control()
    first, *other = pool.components
    unknown = replace(
        first, nutrients_per_serving=(CanonicalNutrientAmount("ENERGY_KCAL", None),)
    )
    assert (
        _select(plan, people, replace(pool, components=(unknown, *other))).status
        == LunchSelectionStatus.INVALID_INPUT
    )
    m = people[0]
    joint = pool.joint_portions
    changed = {
        **joint.choices_by_member[m],
        first.recipe_version_id: (
            LunchPortionChoice(Decimal("0.5000001"), Decimal(53)),
        ),
    }
    assert (
        _select(
            plan,
            people,
            replace(
                pool, joint_portions=replace(joint, choices_by_member={m: changed})
            ),
        ).status
        == LunchSelectionStatus.INVALID_INPUT
    )


def test_legacy_absent_profile_can_coexist_with_joint_projection_but_conflicts_cannot():
    plan, people, joint = _joint_control()
    m = people[0]
    legacy = replace(
        joint,
        qualification_pin="test-legacy",
        components=tuple(
            replace(r, nutrition_pin=None, nutrients_per_serving=())
            for r in joint.components
        ),
        fixed_factors_by_member={
            m: {r.recipe_version_id: Decimal(1) for r in joint.components}
        },
        joint_portions=None,
    )

    def run(a, b):
        return select_composite_lunch(
            plan,
            plan.events[0].id,
            targets_kcal={m: Decimal(300)},
            options=(a, b),
            exclusions_by_member={m: frozenset()},
            require_joint_portions=True,
        )

    for a, b in ((legacy, joint), (joint, legacy)):
        assert run(a, b) == _select(plan, people, joint)
    first, *rest = joint.components
    for changed in (
        replace(first, source_pin="inconsistent-source"),
        replace(first, nutrition_pin="different-method"),
        replace(
            first,
            nutrients_per_serving=(CanonicalNutrientAmount("PROTEIN", Decimal(99)),),
        ),
    ):
        other = replace(
            joint, qualification_pin="another-pool", components=(changed, *rest)
        )
        for a, b in ((other, joint), (joint, other)):
            assert run(a, b).reasons == ("CONFLICTING_RECIPE_VERSION",)


def test_non_finite_only_matters_in_an_otherwise_possible_assignment():
    plan, people, pool = _joint_control(2)
    a, b = people
    first, lean, rich = pool.components
    joint = pool.joint_portions
    offered = joint.choices_by_member[a]

    def outcome(
        first_a,
        first_b,
        seconds_a,
        seconds_b,
        *,
        exclude_a=frozenset(),
        standalone=False,
    ):
        by_member = {
            a: {first.recipe_version_id: first_a, **seconds_a},
            b: {first.recipe_version_id: first_b, **seconds_b},
        }
        candidate = replace(
            pool,
            standalone=standalone,
            joint_portions=replace(joint, choices_by_member=by_member),
        )
        return _select(
            plan, people, candidate, exclusions={a: exclude_a, b: frozenset()}
        ).status

    finite_first = offered[first.recipe_version_id]
    lean_second = {lean.recipe_version_id: offered[lean.recipe_version_id]}
    rich_continuous = {rich.recipe_version_id: None}
    # Original anchor absent for both, then missing at one of two required attendees.
    assert (
        outcome((), (), rich_continuous, lean_second) == LunchSelectionStatus.INFEASIBLE
    )
    assert (
        outcome((), finite_first, rich_continuous, lean_second)
        == LunchSelectionStatus.INFEASIBLE
    )
    # The required second course for B cannot be supplied by an unresolved A portion.
    assert (
        outcome(finite_first, finite_first, rich_continuous, {})
        == LunchSelectionStatus.INFEASIBLE
    )
    assert (
        outcome(
            finite_first,
            finite_first,
            rich_continuous,
            lean_second,
            exclude_a=rich.present_food_ids,
        )
        == LunchSelectionStatus.INFEASIBLE
    )
    assert (
        outcome(
            finite_first, finite_first, rich_continuous, lean_second, standalone=True
        )
        == LunchSelectionStatus.INFEASIBLE
    )
    assert (
        outcome(finite_first, finite_first, rich_continuous, lean_second)
        == LunchSelectionStatus.MISSING_EVIDENCE
    )


@pytest.mark.parametrize(
    ("upper", "expected"),
    [
        ("65", LunchSelectionStatus.INFEASIBLE),
        ("65.000001", LunchSelectionStatus.MISSING_EVIDENCE),
    ],
)
def test_positive_unknown_mass_requires_strict_headroom(upper, expected):
    plan, people, pool = _joint_control()
    m = people[0]
    first, lean, _ = pool.components
    choices = {
        first.recipe_version_id: (LunchPortionChoice(Decimal("0.5"), None),),
        lean.recipe_version_id: (LunchPortionChoice(Decimal("0.5"), Decimal(65)),),
    }
    joint = JointLunchPortions(
        {m: choices}, {m: LunchMassBounds(Decimal(1), Decimal(upper))}
    )
    assert _select(plan, people, replace(pool, joint_portions=joint)).status == expected


@pytest.mark.parametrize(
    ("batch", "expected"),
    [
        ("0.000001", LunchSelectionStatus.INFEASIBLE),
        ("0.000002", LunchSelectionStatus.MISSING_EVIDENCE),
        ("0.0000021", LunchSelectionStatus.INFEASIBLE),
        ("1999999999999.999998", LunchSelectionStatus.MISSING_EVIDENCE),
        ("1999999999999.999999", LunchSelectionStatus.INFEASIBLE),
    ],
)
def test_unresolved_shared_batch_must_fit_the_number_of_recipients(batch, expected):
    plan, people, pool = _joint_control(members=2)
    first, *rest = pool.components
    choices = {
        m: {**versions, first.recipe_version_id: None}
        for m, versions in pool.joint_portions.choices_by_member.items()
    }
    pool = replace(
        pool,
        components=(replace(first, batch_factors=frozenset({Decimal(batch)})), *rest),
        joint_portions=replace(pool.joint_portions, choices_by_member=choices),
    )
    assert _select(plan, people, pool).status is expected
