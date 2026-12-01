"""Card 303 III and the predecessor's goulash on a migrated production-seeded week."""

import sqlite3
from decimal import Decimal

import pytest
from app.db.config import DatabaseConfig
from app.domain.meal_compositions import (
    CourseCardinality,
    DraftMealStructureRule,
    MealComponentDraft,
    MealCourseKind,
    MealEventCompositionDraft,
    MemberComponentServingDraft,
    RequiredCourseCoverage,
)
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MealPlanStatus
from app.domain.recipe_nutrition_v2 import NUTRIENT_CODES, RecipeNutritionV2Status
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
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
    create_recipe_nutrition_v2_service,
)
from app.seed.dc4_a3_russian_step_corrections import (
    seed_dc4_a3_russian_step_corrections,
)
from app.services.meal_plan_composition_revisions import (
    make_complete_diagnostic_revision,
)
from app.services.meal_plan_contracts import (
    MealPlanFoodExclusionConflictError,
    MealPlanIngredientResolutionError,
)
from app.tests.persistence.test_composed_preference_guard import write

from scripts.core_integration_recovery import CAPTURED, _pin, _setup, database_snapshot

RULE = DraftMealStructureRule(
    code="DIAGNOSTIC_MAIN_OPTIONAL_SECOND",
    version=1,
    meal_role=MealRole.LUNCH,
    requirements=(
        CourseCardinality(MealCourseKind.MAIN, 1, 1),
        CourseCardinality(MealCourseKind.SECOND, 0, 1),
    ),
    coverage=RequiredCourseCoverage.PER_PARTICIPANT,
)


@pytest.fixture(scope="module")
def anchored_week(tmp_path_factory):
    config = DatabaseConfig(
        path=tmp_path_factory.mktemp("source-assignment") / "week.sqlite"
    )
    seed_dc4_a3_russian_step_corrections(config)
    engine = create_sqlite_engine(config)
    try:
        setup = _setup(engine)
        chicken = _pin(
            create_food_recipe_catalogue_service(engine), "BOILED_CHICKEN_MAIN_PRODUCT"
        )
        goulash = setup.sources[1][0]
        anchor = min(
            setup.anchored.events, key=lambda event: (event.local_date, event.position)
        )
        assert goulash.recipe.canonical_code == "SCHOOL2022_54_2M_BEEF_GOULASH"
        assert anchor.recipe_version_id == goulash.version.id
        assert chicken.version.version_number == 1
        assert chicken.version.source_recipe_id == "303_VARIANT_III"
        assert len(chicken.ingredients) == 1
        raw_chicken = create_food_catalogue_service(engine).get_by_code(
            "CHICKEN_CATEGORY_2_RAW"
        )
        assert chicken.ingredients[0].food_ingredient_id == raw_chicken.id
        a, b = setup.members
        assert setup.homes.replace_member_excluded_food_ids(
            setup.home.id,
            a.id,
            expected=frozenset(),
            selected=frozenset({setup.beef.id}),
        )
        with SqlAlchemyMealPlanReadScope(engine) as read:
            selections = {
                pin.selection_id: read.selections.get_detail(
                    setup.home.id, pin.selection_id
                )
                for pin in setup.anchored.member_selections
            }
        variants = []
        for goulash_members in ((b,), (a, b)):
            proposal = MealEventCompositionDraft(
                setup.anchored.plan.id,
                anchor.id,
                (
                    MealComponentDraft(
                        anchor.id, 1, MealCourseKind.MAIN, chicken.version.id
                    ),
                    MealComponentDraft(
                        anchor.id, 2, MealCourseKind.SECOND, goulash.version.id
                    ),
                ),
                tuple(
                    MemberComponentServingDraft(anchor.id, pos, member.id, Decimal(1))
                    for pos, participants in ((1, (a, b)), (2, goulash_members))
                    for member in participants
                ),
            )
            variants.append(
                make_complete_diagnostic_revision(
                    prior=setup.anchored,
                    proposal=proposal,
                    rule=RULE,
                    selection_details=selections,
                    created_at=CAPTURED,
                )
            )
        return config, setup, chicken, tuple(variants)
    finally:
        engine.dispose()


@pytest.fixture
def week(tmp_path, anchored_week):
    source, setup, chicken, drafts = anchored_week
    config = DatabaseConfig(path=tmp_path / "week.sqlite")
    with (
        sqlite3.connect(source.path.as_uri() + "?mode=ro", uri=True) as original,
        sqlite3.connect(config.path) as clone,
    ):
        original.backup(clone)
    engine = create_sqlite_engine(config)
    try:
        yield config, engine, setup, chicken, drafts
    finally:
        engine.dispose()


def test_saved_beef_allows_pinned_chicken_and_goulash_only_for_b(week):
    _, engine, setup, chicken, (draft, _) = week
    a, b = (member.id for member in setup.members)
    home = setup.home.id
    chicken_id = chicken.version.id
    goulash_id = setup.sources[1][0].version.id
    energies = {chicken_id: Decimal("167.7"), goulash_id: Decimal("185.6")}
    nutrition = create_recipe_nutrition_v2_service(engine)
    before = {pin: nutrition.prepared_canonical_nutrition(pin) for pin in energies}
    for pin, profile in before.items():
        assert profile.status is RecipeNutritionV2Status.PARTIAL
        assert {item.code: item.amount for item in profile.per_base_serving} == {
            code: energies[pin] if code == "ENERGY_KCAL" else None
            for code in NUTRIENT_CODES
        }

    write(engine, draft)
    engine.dispose()
    with SqlAlchemyMealPlanReadScope(engine) as read:
        saved = read.plans.get_detail(home, draft.plan.id)
        assert saved == draft
        assert saved.plan.status is MealPlanStatus.DRAFT
        assert saved.plan.supersedes_plan_id == setup.anchored.plan.id
        assert read.plans.get_current(home, draft.plan.week_start) == saved
        assert read.plans.get_detail(home, setup.anchored.plan.id) == setup.anchored
        assert read.plans.list_history(home, draft.plan.week_start) == [
            setup.original.plan,
            setup.anchored.plan,
            saved.plan,
        ]
    (composition,) = saved.compositions
    assert composition.rule == RULE
    assert composition.admission_status == "DIAGNOSTIC_ONLY"
    main, second = composition.components
    assert (main.position, main.course, main.recipe_version_id) == (
        1,
        MealCourseKind.MAIN,
        chicken_id,
    )
    assert (second.position, second.course, second.recipe_version_id) == (
        2,
        MealCourseKind.SECOND,
        goulash_id,
    )
    assert {
        (s.member_id, s.component_id, s.portion_servings) for s in composition.servings
    } == {
        (a, main.id, Decimal(1)),
        (b, main.id, Decimal(1)),
        (b, second.id, Decimal(1)),
    }
    homes = create_household_service(engine)
    assert homes.list_member_excluded_food_ids(home, a) == frozenset({setup.beef.id})
    assert homes.list_member_excluded_food_ids(home, b) == frozenset()
    assert {
        pin: nutrition.prepared_canonical_nutrition(pin) for pin in energies
    } == before


@pytest.mark.parametrize(
    ("case", "error"),
    [
        ("saved_chicken", MealPlanFoodExclusionConflictError),
        ("additional_chicken", MealPlanFoodExclusionConflictError),
        ("goulash_for_a", MealPlanFoodExclusionConflictError),
        ("unresolved_goulash_for_b", MealPlanIngredientResolutionError),
    ],
)
def test_rejected_assignment_preserves_complete_predecessor(week, case, error):
    config, engine, setup, chicken, (draft, shared) = week
    a, b = (member.id for member in setup.members)
    home = setup.home.id
    raw_chicken = chicken.ingredients[0].food_ingredient_id
    extras = {a: frozenset(), b: frozenset()}
    if case == "saved_chicken":
        assert create_household_service(engine).replace_member_excluded_food_ids(
            home,
            a,
            expected=frozenset({setup.beef.id}),
            selected=frozenset({raw_chicken}),
        )
    elif case == "additional_chicken":
        extras[a] = frozenset({raw_chicken})
    elif case == "goulash_for_a":
        draft = shared
    else:
        # B receives both dishes. Beef is the known goulash hit, and chicken
        # is the known MAIN hit. Egg has no direct match on either.
        egg = create_food_catalogue_service(engine).get_by_code("EGG")
        assert egg.id != raw_chicken
        assert egg.id not in {
            row.food_ingredient_id for row in setup.sources[1][0].ingredients
        }
        extras[b] = frozenset({egg.id})
    before = database_snapshot(config.path)
    with pytest.raises(error):
        write(engine, draft, excluded_food_ingredient_ids_by_member=extras)
    assert database_snapshot(config.path) == before
    with SqlAlchemyMealPlanReadScope(engine) as read:
        assert read.plans.get_current(home, draft.plan.week_start) == setup.anchored
        assert read.plans.get_detail(home, draft.plan.id) is None


def test_additional_code_requires_canonical_uuid_even_for_known_complete_source(week):
    config, engine, setup, _, (draft, _) = week
    with sqlite3.connect(config.path) as db:
        db.execute(
            "INSERT INTO food_ingredients "
            "(id, canonical_code, canonical_name, canonical_name_key, category_code, "
            "default_unit, allergens_reviewed, is_active, created_at, updated_at) "
            "VALUES (?, 'BAD_TEST_FOOD', 'Тест', 'проверка uuid', 'other', "
            "'g', 0, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
            ("0" * 32,),
        )
    before = database_snapshot(config.path)
    with pytest.raises(MealPlanIngredientResolutionError):
        write(
            engine,
            draft,
            excluded_food_codes_by_member={
                setup.members[0].id: frozenset({"BAD_TEST_FOOD"})
            },
        )
    assert database_snapshot(config.path) == before
