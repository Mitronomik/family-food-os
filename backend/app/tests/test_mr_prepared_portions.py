"""Integration with the six exact prepared portions and their immutable predecessors."""

from collections import Counter
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.db.config import DatabaseConfig
from app.domain import mr_prepared_portion_policy as policy
from app.domain.composite_lunch_selection import _member_nutrients
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.persistence.sqlalchemy_core.pantry_uow import (
    SqlAlchemyPantryReadScope,
    SqlAlchemyPantryUnitOfWork,
)
from app.seed import mr_prepared_minerals as minerals
from app.seed import mr_prepared_portions as portions
from app.seed.dc4_a3_russian_step_corrections import (
    seed_dc4_a3_russian_step_corrections,
)
from app.services.mr_prepared_portion_source import source_manifest
from app.services.pantry import PantryService
from app.services.planner import PlannerService
from app.tests.persistence.test_shopping_composition_v1b import NOW, _internal
from app.tests.persistence.test_shopping_persistence import _service
from app.tests.test_mr_prepared_minerals import _rows

from scripts.core_integration_recovery import _setup, commit_draft

# Independently transcribed from the selected output rows of Appendix 5, in g and mg.
EXPECTED = {
    "1.2а": ("6.3", None),
    "2.14": ("20.6", "0.1"),
    "2.15": ("21.7", "0.2"),
    "4.1": ("4.6", "0.03"),
    "6.9": ("6.7", "0.1"),
    "6.19": ("10.9", "0.1"),
}


def test_published_portions_across_versions_and_consumers(tmp_path):
    cfg = DatabaseConfig(path=tmp_path / "source-backed.sqlite")
    minerals.r3d.seed_r3d_final_dc3_batch(cfg)
    v2 = minerals.publish_mr_prepared_minerals(cfg)
    before = _rows(cfg)
    fresh = portions.publish_mr_prepared_portions(cfg)
    after = _rows(cfg)
    assert Counter(r.status for r in fresh) == {"FRESH": 6, "HELD": 5}
    assert before.keys() == after.keys()
    assert all(before[name] <= after[name] for name in before)
    assert {k for k in before if before[k] != after[k]} == {
        "food_recipe_versions",
        "food_recipe_ingredients",
        "food_recipe_steps",
        "recipe_prepared_nutrition_authorities",
        "recipe_prepared_nutrient_values",
    }
    assert (
        after["recipe_prepared_nutrient_values"].total()
        - before["recipe_prepared_nutrient_values"].total()
        == 39
    )  # 6 energy values, 22 inherited minerals and 11 new amounts.
    expected_pins = {r.recipe_code: r.version_id for r in fresh}
    old_pins = {r.recipe_code: r.version_id for r in v2}
    replay = portions.publish_mr_prepared_portions(cfg)
    assert Counter(r.status for r in replay) == {"EXACT_REPLAY": 6, "HELD": 5}
    assert {r.recipe_code: r.version_id for r in replay} == expected_pins
    assert {
        r.recipe_code: r.version_id for r in minerals.publish_mr_prepared_minerals(cfg)
    } == old_pins
    assert after == _rows(cfg)

    engine = minerals.create_sqlite_engine(cfg)
    try:
        catalogue = minerals.create_food_recipe_catalogue_service(engine)
        nutrition = minerals.create_recipe_nutrition_v2_service(engine)
        planner = PlannerService(
            None, None, catalogue, None, None, recipe_nutrition=nutrition
        )
        current = {
            row.canonical_code: row.recipe_version_id
            for row in planner.compose_candidate_admission()
        }
        facts = {}
        for d in minerals.decisions():
            code = d.original.recipe_code
            assert current[code] == expected_pins[code]
            version = catalogue.get_version(current[code])
            if d.card not in EXPECTED:
                assert current[code] == old_pins[code] and version.version_number == 1
                continue
            assert (
                version.version_number == 3
                and version.created_from_version_id == old_pins[code]
            )
            parent = catalogue.get_version(old_pins[code])
            old = nutrition.prepared_historical_canonical_nutrition(
                parent.created_from_version_id
            )
            prior = nutrition.prepared_historical_canonical_nutrition(parent.id)
            new = nutrition.prepared_canonical_nutrition(version.id)
            add = dict(zip(("FAT_TOTAL", "THIAMIN"), EXPECTED[d.card], strict=True))
            assert all(old.per_serving_amount(n) is None for n in minerals.COLUMNS)
            for n in minerals.NUTRIENT_CODES:
                if n in add:
                    assert (
                        old.per_serving_amount(n) is None
                        and prior.per_serving_amount(n) is None
                    )
                    assert new.per_serving_amount(n) == (
                        Decimal(add[n]) if add[n] is not None else None
                    )
                else:
                    assert new.per_serving_amount(n) == prior.per_serving_amount(n)
            assert new.per_serving_amount("ENERGY_KCAL") == old.per_serving_amount(
                "ENERGY_KCAL"
            )
            facts[d.card] = SimpleNamespace(
                nutrients_per_serving=new.per_base_serving,
                kcal_per_serving=new.per_serving_amount("ENERGY_KCAL"),
            )

        def for_member(menu):
            _, amounts = _member_nutrients([menu], [uuid4()], facts)[0]
            return {n.code: n.amount for n in amounts}

        egg = for_member([("4.1", Decimal("0.5"))])
        assert (egg["FAT_TOTAL"], egg["THIAMIN"]) == (Decimal("2.3"), Decimal("0.015"))
        combined = for_member([("4.1", Decimal("0.5")), ("1.2а", Decimal(1))])
        assert combined["FAT_TOTAL"] == Decimal("8.6")
        assert combined["THIAMIN"] is None
    finally:
        engine.dispose()


def test_missing_mineral_predecessor_is_local_and_never_implicitly_created(tmp_path):
    cfg = DatabaseConfig(path=tmp_path / "incomplete.sqlite")
    minerals.r3d.seed_r3d_final_dc3_batch(cfg)
    engine = minerals.create_sqlite_engine(cfg)
    try:
        decisions = {d.card: d for d in minerals.decisions()}
        for card in EXPECTED.keys() - {"4.1"}:
            minerals._publish(engine, decisions[card])
        before = _rows(cfg)
        results = portions.publish_mr_prepared_portions(cfg)
        assert Counter(r.status for r in results) == {
            "FRESH": 5,
            "HELD": 5,
            "CONFLICT": 1,
        }
        (failed,) = (r for r in results if r.status == "CONFLICT")
        assert failed.recipe_code == decisions["4.1"].original.recipe_code
        assert (
            _rows(cfg)["food_recipe_versions"].total()
            - before["food_recipe_versions"].total()
            == 5
        )
    finally:
        engine.dispose()


def test_changed_portion_manifest_rejected(monkeypatch):
    monkeypatch.setattr(policy, "MANIFEST_SHA256", "0" * 64)
    with pytest.raises(ValueError):
        source_manifest()


@pytest.mark.parametrize(
    ("card", "field", "attribute", "replacement"),
    [
        ("4.1", "FAT_TOTAL", "unit", "mg"),
        ("4.1", "THIAMIN", "lexeme", "0,3"),
        ("1.2а", "THIAMIN", "source_lexeme", "0,3"),
        ("6.9", None, "predecessor_review_reference", "other"),
        ("2.14", None, "variant", "7_11"),
    ],
)
def test_wrong_card_cell_or_parent_fails_closed(card, field, attribute, replacement):
    cards, pack = portions._records()
    decision = minerals._decision(*cards[card])
    record = pack["cards"][card]
    target = record["cells"][field] if field else record
    target[attribute] = replacement
    with pytest.raises(minerals.RecipeNutritionV2ConflictError):
        portions._verified_source(decision, cards[card], pack)


def test_prior_composed_plan_shopping_and_pantry_survive_publication(tmp_path):
    cfg = DatabaseConfig(path=tmp_path / "synthetic-week.sqlite")
    seed_dc4_a3_russian_step_corrections(cfg)
    minerals.publish_mr_prepared_minerals(cfg)
    engine = minerals.create_sqlite_engine(cfg)
    try:
        setup = _setup(engine)
        home = setup.home.id
        assert setup.sources[0][0].version.version_number == 2
        pantry = PantryService(
            lambda: SqlAlchemyPantryUnitOfWork(engine),
            lambda: SqlAlchemyPantryReadScope(engine),
        )
        lot = pantry.add_stock(
            home, food_ingredient_id=setup.beef.id, unit="g", quantity="25"
        )
        public = _service(engine, NOW)
        v1 = public.generate(home, setup.anchored.plan.id)
        commit_draft(engine, setup.draft, {m.id: frozenset() for m in setup.members})
        internal = _internal(engine)
        v2 = internal.generate_diagnostic(home, setup.draft.plan.id)
        assert v2.shopping_list.engine_version == "shopping-v1b-composition"
        before = _rows(cfg)
        results = portions.publish_mr_prepared_portions(cfg)
        assert Counter(r.status for r in results) == {"FRESH": 6, "HELD": 5}
        engine.dispose()
        assert public.get_detail(home, v1.shopping_list.id) == v1
        assert internal.get_diagnostic_detail(home, v2.shopping_list.id) == v2
        assert pantry.get_item(home, lot.id) == lot
        with SqlAlchemyMealPlanReadScope(engine) as read:
            assert (
                read.plans.get_current(home, setup.draft.plan.week_start) == setup.draft
            )
        after = _rows(cfg)
        for table in before:
            if table.startswith(("meal_plan", "serving", "pantry", "shopping")):
                assert after[table] == before[table]
    finally:
        engine.dispose()
