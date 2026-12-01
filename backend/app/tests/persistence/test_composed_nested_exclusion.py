"""A persisted exclusion can intersect only a child of a row's pinned composition."""

from decimal import Decimal

import pytest
from app.domain.meal_compositions import (
    CourseCardinality,
    DraftMealStructureRule,
    MealComponentDraft,
    MealCourseKind,
    MealEventCompositionDraft,
    MemberComponentServingDraft,
    RequiredCourseCoverage,
)
from app.domain.recipe_nutrition_v2 import (
    COMPOSITION_CALCULATION_VERSION,
    NUTRIENT_SET_VERSION,
    RECIPE_CALCULATION_VERSION,
    REGISTRY_VERSION,
    RecipeIngredientCompositionBinding,
)
from app.persistence.sqlalchemy_core.food_composition_repository import (
    SqlAlchemyFoodCompositionRepository,
)
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.food_recipe_composition import (
    create_food_recipe_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeIngredientCompositionBindingRepository,
)
from app.seed.ru_nut_db_step8_butter import FOOD_CODE, seed_ru_nut_db_step8_butter
from app.services.meal_plan_composition_revisions import (
    make_complete_diagnostic_revision,
)
from app.services.meal_plan_contracts import MealPlanFoodExclusionConflictError
from app.tests.persistence.test_composed_preference_guard import write
from app.tests.persistence.test_diagnostic_recipe_membership_facts import (
    _synthetic_composite,
)
from app.tests.persistence.test_meal_plan_composition_persistence import (
    TIME,
    _compose,
    _setup,
)

from scripts.core_integration_recovery import database_snapshot


def test_persisted_nested_only_hit_denies_new_and_carried_composition(tmp_path):
    cfg, engine, home, people, prior, recipes, selections = _setup(tmp_path)
    try:
        seed_ru_nut_db_step8_butter(cfg)
        food = create_food_catalogue_service(engine).get_by_code(FOOD_CODE)
        bound_version = recipes["FIRST_TEST"]
        (row,) = (
            create_food_recipe_catalogue_service(engine)
            .get_version_detail(bound_version)
            .ingredients
        )
        with engine.begin() as conn:
            graphs = SqlAlchemyFoodCompositionRepository(conn)
            leaf = graphs.find_version(food.id, 1)
            root = _synthetic_composite(row.food_ingredient_id, (leaf,))
            graphs.add_versions_for_registry((root,), REGISTRY_VERSION)
            SqlAlchemyRecipeIngredientCompositionBindingRepository(conn).add(
                RecipeIngredientCompositionBinding(
                    row.id,
                    root.id,
                    REGISTRY_VERSION,
                    NUTRIENT_SET_VERSION,
                    COMPOSITION_CALCULATION_VERSION,
                    RECIPE_CALCULATION_VERSION,
                    TIME,
                )
            )
        with SqlAlchemyMealPlanReadScope(engine) as read:
            facts = read.plans.get_diagnostic_recipe_facts(set(recipes.values()))
        assert food.id not in {
            item.food_ingredient_id
            for recipe in facts.values()
            for item in recipe.ingredients
        }
        assert {
            version
            for version, recipe in facts.items()
            if any(
                food.id in item.nested_food_ingredient_ids
                for item in recipe.ingredients
            )
        } == {bound_version}

        member = people[0].id
        homes = create_household_service(engine)
        empty = frozenset()
        excluded = frozenset({food.id})
        assert homes.replace_member_excluded_food_ids(
            home.id, member, expected=empty, selected=excluded
        )
        draft = _compose(prior, people, recipes, selections)

        def assert_denied(predecessor, candidate):
            before = database_snapshot(cfg.path)
            with pytest.raises(MealPlanFoodExclusionConflictError):
                write(
                    engine,
                    candidate,
                    excluded_food_ingredient_ids_by_member={member: empty},
                )
            assert database_snapshot(cfg.path) == before
            with SqlAlchemyMealPlanReadScope(engine) as read:
                assert read.plans.get_detail(home.id, candidate.plan.id) is None
                assert (
                    read.plans.get_current(home.id, prior.plan.week_start)
                    == predecessor
                )
            assert homes.list_member_excluded_food_ids(home.id, member) == excluded

        assert_denied(prior, draft)
        assert homes.replace_member_excluded_food_ids(
            home.id, member, expected=excluded, selected=empty
        )
        write(engine, draft)
        assert homes.replace_member_excluded_food_ids(
            home.id, member, expected=empty, selected=excluded
        )

        # The added event contains only its original, unbound recipe. Only the
        # previously committed composition can supply the known nested hit.
        next_slot = draft.events[2]
        assert next_slot.recipe_version_id == recipes["SECOND_TEST"]
        main = MealCourseKind.MAIN
        successor = make_complete_diagnostic_revision(
            prior=draft,
            proposal=MealEventCompositionDraft(
                draft.plan.id,
                next_slot.id,
                (
                    MealComponentDraft(
                        next_slot.id, 1, main, next_slot.recipe_version_id
                    ),
                ),
                (MemberComponentServingDraft(next_slot.id, 1, member, Decimal(1)),),
            ),
            rule=DraftMealStructureRule(
                "TEST_UNBOUND_MAIN",
                1,
                next_slot.role,
                (CourseCardinality(main, 1, 1),),
                RequiredCourseCoverage.PER_PARTICIPANT,
            ),
            selection_details=selections,
            created_at=TIME,
        )
        assert_denied(draft, successor)
    finally:
        engine.dispose()
