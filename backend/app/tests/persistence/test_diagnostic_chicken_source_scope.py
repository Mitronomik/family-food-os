"""Card 303/III is evidence only for one published, unbound chicken row."""

import hashlib
import json
import shutil
import sqlite3
from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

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
from app.domain.meal_plans import MealSourceKind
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
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.food_recipe_composition import (
    create_food_recipe_catalogue_service,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyMealPlanReadScope,
    SqlAlchemyMealPlanUnitOfWork,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeIngredientCompositionBindingRepository,
)
from app.seed.r1f_prepared_output import (
    CHICKEN_FOOD_CODE,
    CHICKEN_OCR_PATH,
    CHICKEN_RECIPE_CODE,
    EVIDENCE_PATH,
    _recipe_seeds,
    seed_r1f_prepared_output,
)
from app.seed.ru_nut_db_step8_butter import FOOD_CODE as BUTTER_CODE
from app.seed.ru_nut_db_step8_butter import seed_ru_nut_db_step8_butter
from app.services.meal_plan_composition_revisions import (
    make_complete_diagnostic_revision,
)
from app.services.meal_plan_contracts import (
    MealPlanFoodExclusionConflictError,
    MealPlanIngredientResolutionError,
)
from app.tests.persistence.test_composed_preference_guard import write
from app.tests.persistence.test_diagnostic_recipe_membership_facts import (
    _synthetic_composite,
)
from app.tests.persistence.test_meal_plan_repository import (
    NOW,
    _household,
    _member,
    _plan,
    _seed_household,
    _selection,
)

EXCERPT_DIGEST = "1c7ee5c0d09e8dd5872bcee7bd6a7fa2c7d414fa96738a22971cb71c28efd72d"


def test_public_card_excerpt_matches_reviewed_receipt():
    receipt = json.loads(EVIDENCE_PATH.read_text())["source_receipts"][
        "boiled_chicken_75g"
    ]
    excerpt = CHICKEN_OCR_PATH.read_bytes()
    assert len(excerpt) == receipt["durable_artifact_size_bytes"] == 725
    assert (
        hashlib.sha256(excerpt).hexdigest()
        == receipt["durable_artifact_sha256"]
        == EXCERPT_DIGEST
    )
    assert (receipt["source_recipe_id"], receipt["source_variant"]) == ("303", "III")
    assert "ISBN 5-615-00164-X" in receipt["bibliographic_identity"]
    assert receipt["rights_review_status"] == "BOUNDED_FACTUAL_USE_REVIEWED"
    assert (
        "Курица 260 179 208 143 155 107\nПетрушка\n(корень) 5 4 4 3 — —"
        in excerpt.decode()
    )


@pytest.fixture(scope="module")
def published(tmp_path_factory):
    config = DatabaseConfig(path=tmp_path_factory.mktemp("card303") / "source.sqlite")
    result = seed_r1f_prepared_output(config)
    return config, dict(result.recipe_version_ids)[CHICKEN_RECIPE_CODE]


@pytest.fixture
def case(published, tmp_path):
    source, version_id = published
    config = DatabaseConfig(path=tmp_path / "mutation.sqlite")
    shutil.copyfile(source.path, config.path)
    engine = create_sqlite_engine(config)
    try:
        yield config, engine, version_id
    finally:
        engine.dispose()


def _draft(engine, version_id):
    home = _household()
    member = _member(home.id)
    _seed_household(engine, home, member)
    selection = _selection(home.id, member.id)
    prior = _plan(home.id, member.id, selection.selection.id)
    target = replace(
        prior.events[0],
        source_kind=MealSourceKind.COOK_RECIPE,
        recipe_version_id=version_id,
        source_reference=None,
    )
    prior = replace(prior, events=(target, *prior.events[1:]))
    with SqlAlchemyMealPlanUnitOfWork(engine) as scope:
        scope.selections.add_detail(selection)
        scope.plans.add_detail(prior)
        scope.commit()
    course = MealCourseKind.MAIN
    return make_complete_diagnostic_revision(
        prior=prior,
        proposal=MealEventCompositionDraft(
            prior.plan.id,
            target.id,
            (MealComponentDraft(target.id, 1, course, version_id),),
            (MemberComponentServingDraft(target.id, 1, member.id, Decimal("1.25")),),
        ),
        rule=DraftMealStructureRule(
            "TEST_CARD_303",
            1,
            target.role,
            (CourseCardinality(course, 1, 1),),
            RequiredCourseCoverage.PER_PARTICIPANT,
        ),
        selection_details={selection.selection.id: selection},
        created_at=NOW,
    )


def _snapshot(config):
    with sqlite3.connect(config.path.as_uri() + "?mode=ro", uri=True) as db:
        return tuple(db.iterdump())


def _reject(
    case,
    draft,
    error=MealPlanIngredientResolutionError,
    *,
    food_codes=(),
    allergen_codes=(),
):
    config, engine, _ = case
    member_id = draft.member_selections[0].member_id
    before = _snapshot(config)
    with pytest.raises(error):
        write(
            engine,
            draft,
            excluded_food_codes_by_member={member_id: frozenset(food_codes)},
            excluded_allergen_codes_by_member={member_id: frozenset(allergen_codes)},
        )
    assert _snapshot(config) == before


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("base_servings", "2"),
        ("source_original_servings", "2"),
        ("source_output_g", "125"),
        ("source_output_text", "выход 75 г; с гарниром"),
    ],
)
def test_contradictory_serving_or_output_rejects_empty_preference(case, column, value):
    config, engine, version_id = case
    draft = _draft(engine, version_id)
    with sqlite3.connect(config.path) as db:
        db.execute("DROP TRIGGER trg_food_recipe_versions_no_update")
        assert (
            db.execute(
                f"UPDATE food_recipe_versions SET {column}=? WHERE id=?",
                (value, version_id.hex),
            ).rowcount
            == 1
        )
    _reject(case, draft)


@pytest.mark.parametrize("change", ["replace", "add", "remove", "position"])
def test_ordered_steps_are_part_of_the_source_scope_even_with_empty_preferences(
    case, change
):
    config, engine, version_id = case
    draft = _draft(engine, version_id)
    with sqlite3.connect(config.path) as db:
        if change == "add":
            db.execute(
                "INSERT INTO food_recipe_steps (id, recipe_version_id, position, instruction, created_at) "
                "VALUES (?, ?, 2, 'Добавить лук.', CURRENT_TIMESTAMP)",
                (uuid4().hex, version_id.hex),
            )
        elif change == "remove":
            db.execute("DROP TRIGGER trg_food_recipe_steps_no_delete")
            assert (
                db.execute(
                    "DELETE FROM food_recipe_steps WHERE recipe_version_id=?",
                    (version_id.hex,),
                ).rowcount
                == 1
            )
        else:
            db.execute("DROP TRIGGER trg_food_recipe_steps_no_update")
            field, value = (
                ("instruction", "Курицу отварить с луком.")
                if change == "replace"
                else ("position", 2)
            )
            assert (
                db.execute(
                    f"UPDATE food_recipe_steps SET {field}=? WHERE recipe_version_id=?",
                    (value, version_id.hex),
                ).rowcount
                == 1
            )
    _reject(case, draft)


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("source_name", "OTHER_EDITION"),
        ("source_recipe_id", "303_VARIANT_II"),
        ("source_version", "sha256:" + "1" * 64),
        ("source_document_sha256", "1" * 64),
    ],
)
def test_each_publication_pin_is_required_for_disjointness(case, column, value):
    config, engine, version_id = case
    draft = _draft(engine, version_id)
    with sqlite3.connect(config.path) as db:
        db.execute("DROP TRIGGER trg_food_recipe_versions_no_update")
        assert (
            db.execute(
                f"UPDATE food_recipe_versions SET {column}=? WHERE id=?",
                (value, version_id.hex),
            ).rowcount
            == 1
        )
    _reject(case, draft, food_codes=("CARROT",))


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("position", 2),
        ("quantity", "155"),
        ("unit", "ml"),
        ("source_amount_text", "Курица 107 г брутто"),
        ("normalization_note", "gross amount"),
        ("prep_note", "Добавить лук."),
        ("optional", 1),
        ("food_ingredient_id", "other_food"),
        ("food_ingredient_id", "missing_food"),
        ("id", "invalid_row_id"),
    ],
)
def test_bad_row_cannot_inherit_source_proof(case, column, value):
    config, engine, version_id = case
    draft = _draft(engine, version_id)
    with sqlite3.connect(config.path) as db:
        if value == "other_food":
            (value,) = db.execute(
                "SELECT id FROM food_ingredients WHERE canonical_code='EGG'"
            ).fetchone()
        elif value == "missing_food":
            value = uuid4().hex
        elif value == "invalid_row_id":
            value = "0" * 32
        db.execute("DROP TRIGGER trg_food_recipe_ingredients_no_update")
        assert (
            db.execute(
                f"UPDATE food_recipe_ingredients SET {column}=? WHERE recipe_version_id=?",
                (value, version_id.hex),
            ).rowcount
            == 1
        )
    _reject(case, draft)


@pytest.mark.parametrize("optional", [False, True])
def test_an_extra_source_row_cannot_be_ignored(case, optional):
    config, engine, version_id = case
    draft = _draft(engine, version_id)
    with sqlite3.connect(config.path) as db:
        db.execute(
            "INSERT INTO food_recipe_ingredients "
            "(id, recipe_version_id, food_ingredient_id, position, quantity, unit, source_amount_text, optional, created_at) "
            "SELECT ?, ?, id, 2, '1', 'g', '1 г', ?, CURRENT_TIMESTAMP FROM food_ingredients WHERE canonical_code='EGG'",
            (uuid4().hex, version_id.hex, optional),
        )
    _reject(case, draft)


@pytest.mark.parametrize("alternative", ["other_recipe", "next_version"])
def test_other_valid_publication_keeps_ordinary_assignment_semantics(case, alternative):
    _, engine, original_id = case
    catalogue = create_food_recipe_catalogue_service(engine)
    original = catalogue.get_version_detail(original_id)
    _, seed = _recipe_seeds(json.loads(EVIDENCE_PATH.read_text()))
    if alternative == "other_recipe":
        clone = catalogue.create_trusted(
            replace(
                seed,
                canonical_code="TEST_OTHER_CHICKEN",
                canonical_name="Проверочная курица",
                initial_is_active=True,
            )
        )
    else:
        clone = catalogue.append_trusted_version(
            original.version.recipe_id, seed.version
        )
    assert clone.version.id != original_id
    assert (
        clone.ingredients[0].food_ingredient_id
        == original.ingredients[0].food_ingredient_id
    )
    # Both immutable publications coexist. The original retains its source proof
    # even with the later version present, and no proof transfers to the clone.
    original_draft = _draft(engine, original_id)
    original_member = original_draft.member_selections[0].member_id
    write(
        engine,
        original_draft,
        excluded_food_codes_by_member={original_member: frozenset({"CARROT"})},
    )
    draft = _draft(engine, clone.version.id)
    _reject(case, draft, food_codes=("CARROT",))
    _reject(
        case, draft, MealPlanFoodExclusionConflictError, food_codes=(CHICKEN_FOOD_CODE,)
    )
    write(engine, draft)
    with SqlAlchemyMealPlanReadScope(engine) as scope:
        assert scope.plans.get_detail(draft.plan.household_id, draft.plan.id) == draft


def test_explicit_binding_supersedes_the_unbound_row_and_must_be_valid(case):
    config, engine, version_id = case
    draft = _draft(engine, version_id)
    seed_ru_nut_db_step8_butter(config)
    row = (
        create_food_recipe_catalogue_service(engine)
        .get_version_detail(version_id)
        .ingredients[0]
    )
    butter = create_food_catalogue_service(engine).get_by_code(BUTTER_CODE)
    # Construct an isolated counterexample with an explicit row pin and a known
    # child. An atomic Nutrition profile still provides no membership closure.
    with engine.begin() as conn:
        graphs = SqlAlchemyFoodCompositionRepository(conn)
        leaf = graphs.find_version(butter.id, 1)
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
                NOW,
            )
        )
    _reject(case, draft, MealPlanFoodExclusionConflictError, food_codes=(BUTTER_CODE,))
    _reject(case, draft, food_codes=("CARROT",))
    with sqlite3.connect(config.path) as db:
        db.execute("DROP TRIGGER recipe_ingredient_composition_bindings_no_update")
        assert (
            db.execute(
                "UPDATE recipe_ingredient_composition_bindings SET composition_version_id=? "
                "WHERE recipe_ingredient_id=?",
                (leaf.id.hex, row.id.hex),
            ).rowcount
            == 1
        )
    _reject(case, draft)


def test_card_does_not_supply_allergen_review(case):
    _, engine, version_id = case
    draft = _draft(engine, version_id)
    _reject(case, draft, allergen_codes=("MILK",))
