"""Diagnostic row bindings in a disposable DB, with no terminal-authority claims."""

import shutil
import sqlite3
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from app.db.config import DatabaseConfig
from app.domain.food_composition import (
    CompositionKind,
    CompositionNode,
    CompositionProvenance,
    FoodCompositionVersion,
    MassState,
    snapshot_digest,
)
from app.domain.recipe_nutrition_v2 import (
    COMPOSITION_CALCULATION_VERSION,
    NUTRIENT_SET_VERSION,
    RECIPE_CALCULATION_VERSION,
    REGISTRY_VERSION,
    RecipeIngredientCompositionBinding,
)
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_composition_repository import (
    SqlAlchemyFoodCompositionRepository,
)
from app.persistence.sqlalchemy_core.food_ingredient_tables import (
    food_ingredients_table,
)
from app.persistence.sqlalchemy_core.food_recipe_tables import (
    food_recipe_ingredients_table,
    food_recipe_versions_table,
    food_recipes_table,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeIngredientCompositionBindingRepository,
)
from app.seed.food_recipes import seed_food_recipes
from app.seed.ru_nut_db_step8_butter import seed_ru_nut_db_step8_butter
from app.seed.ru_school2022_step9_recipe import FOOD_CODE
from app.services.meal_plan_contracts import MealPlanIngredientResolutionError
from sqlalchemy import select


def _synthetic_composite(food_id, children):
    return FoodCompositionVersion(
        id=uuid4(),
        version=77,
        food_ingredient_id=food_id,
        kind=CompositionKind.COMPOSITE,
        input_state=MassState.INPUT,
        provenance=CompositionProvenance("test", "1", "fixture", "isolated graph"),
        nodes=tuple(
            CompositionNode(uuid4(), index, child.id, Decimal(10), child.input_state)
            for index, child in enumerate(children)
        ),
    )


@pytest.fixture(scope="module")
def graph(tmp_path_factory):
    config = DatabaseConfig(
        path=tmp_path_factory.mktemp("membership") / "source.sqlite"
    )
    seed_food_recipes(config)
    seed_ru_nut_db_step8_butter(config)
    engine = create_sqlite_engine(config)
    try:
        with engine.begin() as conn:
            foods = food_ingredients_table.c
            ids = dict(conn.execute(select(foods.canonical_code, foods.id)).all())
            compositions = SqlAlchemyFoodCompositionRepository(conn)
            leaf = compositions.find_version(ids[FOOD_CODE], 1)
            assert leaf is not None and leaf.kind == CompositionKind.ATOMIC
            middle = _synthetic_composite(ids["CARROT"], [leaf])
            root = _synthetic_composite(ids["POTATO"], [middle, leaf])
            compositions.add_versions_for_registry((root, middle), REGISTRY_VERSION)
            rows = food_recipe_ingredients_table.c
            # Two pinned source recipes use the same direct food. Only the
            # first row is given the synthetic binding in this disposable DB.
            versions = food_recipe_versions_table.c
            recipes = food_recipes_table.c
            bound, unbound = conn.execute(
                select(rows.id, rows.recipe_version_id)
                .join(food_recipe_versions_table, versions.id == rows.recipe_version_id)
                .join(food_recipes_table, recipes.id == versions.recipe_id)
                .where(
                    rows.food_ingredient_id == ids["POTATO"],
                    versions.version_number == 1,
                    recipes.canonical_code.in_(
                        ("SNAP4_SPANISH_FRITTATA", "SNAP4_SPRING_VEGETABLE_SAUTE")
                    ),
                )
                .order_by(recipes.canonical_code)
            ).all()
            SqlAlchemyRecipeIngredientCompositionBindingRepository(conn).add(
                RecipeIngredientCompositionBinding(
                    bound.id,
                    root.id,
                    REGISTRY_VERSION,
                    NUTRIENT_SET_VERSION,
                    COMPOSITION_CALCULATION_VERSION,
                    RECIPE_CALCULATION_VERSION,
                    datetime.now(UTC),
                )
            )
    finally:
        engine.dispose()
    return config, bound, unbound, root, middle, leaf


def test_reader_follows_exact_row_and_reuses_shared_terminals(graph):
    config, bound_row, unbound_row, root, middle, leaf = graph
    engine = create_sqlite_engine(config)
    try:
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            facts = scope.plans.get_diagnostic_recipe_facts(
                {bound_row.recipe_version_id, unbound_row.recipe_version_id}
            )
            by_row = {
                row.recipe_ingredient_id: row
                for version in facts.values()
                for row in version.ingredients
            }
            bound, unbound = by_row[bound_row.id], by_row[unbound_row.id]
        assert (
            bound.food_ingredient_id
            == unbound.food_ingredient_id
            == root.food_ingredient_id
        )
        assert bound.nested_food_ingredient_ids == {
            middle.food_ingredient_id,
            leaf.food_ingredient_id,
        }
        assert unbound.nested_food_ingredient_ids == frozenset()
        assert not bound.membership_complete and not unbound.membership_complete
    finally:
        engine.dispose()


@pytest.mark.parametrize("damage", ["root_mismatch", "seal", "missing_child", "cycle"])
def test_corrupt_explicit_pin_is_distinct_from_absent_binding(graph, tmp_path, damage):
    source, bound_row, _, root, middle, leaf = graph
    config = DatabaseConfig(path=tmp_path / "corrupt.sqlite")
    shutil.copyfile(source.path, config.path)
    # Simulate externally damaged storage, away from the trusted fixture DB.
    with sqlite3.connect(config.path) as db:
        if damage == "root_mismatch":
            db.execute("DROP TRIGGER recipe_ingredient_composition_bindings_no_update")
            db.execute(
                "UPDATE recipe_ingredient_composition_bindings SET composition_version_id=? "
                "WHERE recipe_ingredient_id=?",
                (middle.id.hex, bound_row.id.hex),
            )
        elif damage == "seal":
            db.execute("DROP TRIGGER food_composition_versions_no_update")
            db.execute(
                "UPDATE food_composition_versions SET snapshot_sha256=? WHERE id=?",
                ("0" * 64, leaf.id.hex),
            )
        else:
            # Even a locally consistent middle seal must not disguise a dangling edge or cycle.
            target = root.id if damage == "cycle" else uuid4()
            node = replace(middle.nodes[0], child_version_id=target)
            db.execute("DROP TRIGGER food_composition_nodes_no_update")
            db.execute("DROP TRIGGER food_composition_versions_no_update")
            db.execute(
                "UPDATE food_composition_nodes SET child_version_id=? WHERE id=?",
                (target.hex, node.id.hex),
            )
            db.execute(
                "UPDATE food_composition_versions SET snapshot_sha256=? WHERE id=?",
                (snapshot_digest(replace(middle, nodes=(node,))), middle.id.hex),
            )
    engine = create_sqlite_engine(config)
    try:
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(MealPlanIngredientResolutionError),
        ):
            scope.plans.get_diagnostic_recipe_facts({bound_row.recipe_version_id})
    finally:
        engine.dispose()


def test_retained_inactive_selection_must_resolve_but_cannot_be_added(graph, tmp_path):
    source, _, _, root, _, _ = graph
    config = DatabaseConfig(path=tmp_path / "inactive.sqlite")
    shutil.copyfile(source.path, config.path)
    with sqlite3.connect(config.path) as db:
        db.execute(
            "UPDATE food_ingredients SET is_active=0 WHERE id=?",
            (root.food_ingredient_id.hex,),
        )
    engine = create_sqlite_engine(config)
    try:
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            resolve = scope.plans.resolve_diagnostic_food_inputs
            stored = frozenset({root.food_ingredient_id})
            empty = frozenset()
            assert resolve(codes=empty, ids=empty, persisted_ids=stored) == {}
            with pytest.raises(MealPlanIngredientResolutionError):
                resolve(codes=empty, ids=stored, persisted_ids=stored)
            with pytest.raises(MealPlanIngredientResolutionError):
                resolve(codes=frozenset({"POTATO"}), ids=empty, persisted_ids=stored)
            with pytest.raises(MealPlanIngredientResolutionError):
                resolve(codes=empty, ids=empty, persisted_ids=frozenset({uuid4()}))
    finally:
        engine.dispose()
