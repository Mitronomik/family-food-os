"""Small exhaustive joint-portion comparison on synthetic, discrete evidence."""

from dataclasses import replace
from decimal import Decimal
from itertools import product

import pytest
from app.domain.composite_lunch_selection import (
    JointLunchPortions,
    LunchMassBounds,
    LunchPortionChoice,
    LunchSelectionStatus,
    select_composite_lunch,
)
from app.domain.recipe_nutrition_v2 import CanonicalNutrientAmount
from app.tests.test_composite_lunch_selection import _control


@pytest.mark.parametrize("targets", [(150, 425), (358, 224), (230, 345), (180, 400)])
def test_two_members_two_courses_agree_with_exhaustive_joint_allocation(targets):
    plan, members, structure = _control()
    first, second = structure.components[:2]
    halves = Decimal("0.5")
    first_choices = {halves: Decimal(60), Decimal("1.25"): Decimal(130)}
    second_choices = {halves: Decimal(45), Decimal("1.5"): Decimal(95)}
    # Only the two indicated combined preparation scales are supported.
    first_batch, second_batch = Decimal("1.75"), Decimal(2)
    minimum_mass = (100, 140)
    maximum_mass = 225

    # Ground truth for this four-variable case. Use just the fixture values,
    # including the measured mass for each choice, independently of the solver.
    feasible = {}
    for x, y, z, w in product(
        first_choices, second_choices, first_choices, second_choices
    ):
        mass = (
            first_choices[x] + second_choices[y],
            first_choices[z] + second_choices[w],
        )
        if (
            x + z != first_batch
            or y + w != second_batch
            or any(
                not low <= actual <= maximum_mass
                for low, actual in zip(minimum_mass, mass, strict=True)
            )
        ):
            continue
        energy = (100 * x + 200 * y, 100 * z + 200 * w)
        residual = tuple(
            value - target for value, target in zip(energy, targets, strict=True)
        )
        feasible[x, y, z, w] = (sum(abs(delta) for delta in residual), mass, residual)
    assert len(feasible) == 3
    minimum_score = min(row[0] for row in feasible.values())
    (expected,) = [
        choice for choice, row in feasible.items() if row[0] == minimum_score
    ]

    versions = (first.recipe_version_id, second.recipe_version_id)
    components = tuple(
        replace(
            component,
            nutrition_pin=f"test/canonical/{component.recipe_version_id}",
            nutrients_per_serving=(
                CanonicalNutrientAmount("ENERGY_KCAL", component.kcal_per_serving),
                CanonicalNutrientAmount(
                    "FAT_TOTAL", Decimal(0) if index == 0 else None
                ),
                CanonicalNutrientAmount("PROTEIN", Decimal(5 + index)),
            ),
            batch_factors=frozenset({batch}),
        )
        for index, (component, batch) in enumerate(
            ((first, first_batch), (second, second_batch))
        )
    )
    choices = {
        member: {
            version: tuple(
                LunchPortionChoice(factor, grams) for factor, grams in data.items()
            )
            for version, data in zip(
                versions, (first_choices, second_choices), strict=True
            )
        }
        for member in members
    }
    pool = replace(
        structure,
        components=components,
        fixed_factors_by_member={m: {} for m in members},
        joint_portions=JointLunchPortions(
            choices_by_member=choices,
            mass_bounds_by_member={
                m: LunchMassBounds(Decimal(low), Decimal(maximum_mass))
                for m, low in zip(members, minimum_mass, strict=True)
            },
        ),
    )
    answer = select_composite_lunch(
        plan,
        plan.events[0].id,
        targets_kcal=dict(zip(members, map(Decimal, targets), strict=True)),
        options=(pool,),
        exclusions_by_member={m: frozenset() for m in members},
        require_joint_portions=True,
    )
    assert answer.status is LunchSelectionStatus.PROPOSED
    positions = {c.position: c.recipe_version_id for c in answer.proposal.components}
    actual = {
        (s.member_id, positions[s.component_position]): s.portion_servings
        for s in answer.proposal.servings
    }
    assert (
        tuple(actual[member, version] for member in members for version in versions)
        == expected
    )
    _, masses, residuals = feasible[expected]
    assert dict(answer.edible_mass_g_by_member) == dict(
        zip(members, masses, strict=True)
    )
    assert dict(answer.residuals_kcal) == dict(zip(members, residuals, strict=True))
    for member, amounts in answer.nutrients_by_member:
        totals = {a.code: a.amount for a in amounts}
        assert (
            totals["PROTEIN"]
            == 5 * actual[member, versions[0]] + 6 * actual[member, versions[1]]
        )
        assert totals["FAT_TOTAL"] is None


def test_historical_soup_factors_cannot_supply_missing_physical_evidence():
    # The historic event was dinner. Isolate its arithmetic in a synthetic
    # supported lunch to challenge the physical check beyond a role rejection.
    plan, members, structure = _control()
    anchor = structure.components[0]
    factors = (Decimal("5.294174"), Decimal("6.155112"))
    soup_kcal = Decimal(112)
    rule = replace(structure.rule, requirements=structure.rule.requirements[:1])
    pool = replace(
        structure,
        rule=rule,
        standalone=True,
        components=(
            replace(
                anchor,
                kcal_per_serving=soup_kcal,
                nutrition_pin="control/soup-energy",
                batch_factors=frozenset({sum(factors)}),
            ),
        ),
        member_course_maxima={m: {anchor.course: 1} for m in members},
        fixed_factors_by_member={m: {} for m in members},
        joint_portions=JointLunchPortions(
            choices_by_member={
                m: {anchor.recipe_version_id: (LunchPortionChoice(f, None),)}
                for m, f in zip(members, factors, strict=True)
            },
            mass_bounds_by_member={m: None for m in members},
        ),
    )
    result = select_composite_lunch(
        plan,
        plan.events[0].id,
        targets_kcal={m: soup_kcal * f for m, f in zip(members, factors, strict=True)},
        options=(pool,),
        exclusions_by_member={m: frozenset() for m in members},
        require_joint_portions=True,
    )
    assert result.status == LunchSelectionStatus.MISSING_EVIDENCE
    assert "PORTION_EDIBLE_MASS_UNKNOWN" in result.reasons
    assert not result.standalone_servings and result.proposal is None
