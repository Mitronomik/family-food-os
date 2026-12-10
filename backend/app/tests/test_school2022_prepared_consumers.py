"""Read the new School2022 pins through the existing diagnostic family week."""

import json
from dataclasses import replace
from decimal import Decimal
from types import SimpleNamespace

import pytest
from app.db.config import DatabaseConfig
from app.domain.composite_lunch_selection import _member_nutrients
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.seed.dc4_a3_russian_step_corrections import (
    seed_dc4_a3_russian_step_corrections,
)
from app.seed.mr_prepared_minerals import publish_mr_prepared_minerals
from app.seed.mr_prepared_portions import publish_mr_prepared_portions
from app.seed.school2022_prepared_portions import publish_school2022_prepared_portions
from app.tests.persistence.test_shopping_composition_v1b import _internal

from scripts.core_integration_recovery import _setup, commit_draft


def _save_week(engine, setup, *, second_member_goulash):
    (composition,) = setup.draft.compositions
    goulash = composition.components[1]
    member = setup.members[1]
    servings = tuple(
        replace(row, portion_servings=second_member_goulash)
        if (row.component_id, row.member_id) == (goulash.id, member.id)
        else row
        for row in composition.servings
    )
    draft = replace(
        setup.draft, compositions=(replace(composition, servings=servings),)
    )
    commit_draft(engine, draft, {m.id: frozenset() for m in setup.members})
    with SqlAlchemyMealPlanReadScope(engine) as read:
        saved = read.plans.get_current(setup.home.id, draft.plan.week_start)
    assert saved == draft
    return saved, _internal(engine).generate_diagnostic(setup.home.id, saved.plan.id)


@pytest.mark.parametrize(
    ("goulash_for_b", "totals_for_b"),
    [
        (Decimal(1), ("19.4", "118.1", "57.3", "203.3", "3.18")),
        (Decimal("0.5"), ("12.85", "112.1", "47.8", "136.8", "2.19")),
    ],
    ids=["equal-portions", "individual-portions"],
)
def test_published_servings_and_shopping_on_two_pinned_weeks(
    tmp_path, goulash_for_b, totals_for_b
):
    cfg = DatabaseConfig(path=tmp_path / "week.sqlite")
    seed_dc4_a3_russian_step_corrections(cfg)
    publish_mr_prepared_minerals(cfg)
    publish_mr_prepared_portions(cfg)
    engine = create_sqlite_engine(cfg)
    try:
        prior = _setup(engine)
        old_plan, old_shopping = _save_week(
            engine, prior, second_member_goulash=Decimal(1)
        )
        old_version = prior.sources[1][0].version
        publish_school2022_prepared_portions(cfg)
        engine.dispose()

        current = _setup(engine)
        new_plan, shopping = _save_week(
            engine, current, second_member_goulash=goulash_for_b
        )
        assert not shopping.unresolved
        (composition,) = new_plan.compositions
        soup, goulash = (recipe for recipe, _ in current.sources)
        assert goulash.version.created_from_version_id == old_version.id
        assert composition.components[1].recipe_version_id == goulash.version.id
        assert soup.version.version_number == 3
        admissions = {
            r.recipe_version_id
            for r in current.planner.compose_candidate_admission()
            if r.eligible
        }
        assert {soup.version.id, goulash.version.id} <= admissions
        assert old_version.id not in admissions

        engine.dispose()
        historical = current.nutrition.prepared_historical_canonical_nutrition(
            old_version.id
        )
        assert historical.per_serving_amount("FAT_TOTAL") is None
        facts = {}
        pins = {}
        for component in composition.components:
            version = component.recipe_version_id
            profile = current.nutrition.prepared_canonical_nutrition(version)
            pins[component.id] = version
            facts[version] = SimpleNamespace(
                nutrients_per_serving=profile.per_base_serving,
                kcal_per_serving=profile.per_serving_amount("ENERGY_KCAL"),
            )
        # Exercise the selector's numerical projection on actual pinned Servings.
        # The diagnostic composition does not claim an automatic selection.
        members = tuple(m.id for m in current.members)
        menus = tuple(
            tuple(
                (pins[s.component_id], s.portion_servings)
                for s in composition.servings
                if s.member_id == member
            )
            for member in members
        )
        totals = dict(_member_nutrients(menus, members, facts))
        fields = ("FAT_TOTAL", "CALCIUM", "MAGNESIUM", "PHOSPHORUS", "IRON")
        for member, expected in zip(
            members,
            (
                ("19.4", "118.1", "57.3", "203.3", "3.18"),
                totals_for_b,
            ),
            strict=True,
        ):
            values = {n.code: n.amount for n in totals[member]}
            assert tuple(values[f] for f in fields) == tuple(map(Decimal, expected))
            assert values["THIAMIN"] is None

        ledger = json.loads(shopping.shopping_list.provenance_json)[
            "component_contributions"
        ]
        expected_demand = {
            (str(recipe.version.id), str(line.id)): line.quantity
            * portions
            / recipe.version.base_servings
            for recipe, portions in ((soup, Decimal(2)), (goulash, 1 + goulash_for_b))
            for line in recipe.ingredients
        }
        assert len(ledger) == len(expected_demand) == 14
        assert {
            (row["recipe_version_id"], row["recipe_ingredient_id"]): Decimal(
                row["unrounded_contribution"]
            )
            for row in ledger
        } == expected_demand
        with SqlAlchemyMealPlanReadScope(engine) as read:
            assert read.plans.get_detail(prior.home.id, old_plan.plan.id) == old_plan
        reopened = _internal(engine)
        assert (
            reopened.get_diagnostic_detail(prior.home.id, old_shopping.shopping_list.id)
            == old_shopping
        )
        assert (
            reopened.generate_diagnostic(current.home.id, new_plan.plan.id) == shopping
        )
    finally:
        engine.dispose()
