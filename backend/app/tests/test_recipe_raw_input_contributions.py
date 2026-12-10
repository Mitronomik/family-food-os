"""Contract #374 at the Recipe Nutrition entry point, using independent SQLite connections."""

import json
import shutil
import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from app.db.config import DatabaseConfig
from app.domain.nutrition_evidence import AssessmentStatus, NutritionAssessmentIssue
from app.domain.recipe_nutrition_v2 import (
    COMPOSITION_CALCULATION_VERSION,
    NUTRIENT_CODES,
    NUTRIENT_SET_VERSION,
    RECIPE_CALCULATION_VERSION,
    REGISTRY_VERSION,
    RecipeIngredientCompositionBinding,
)
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_ingredient_uow import (
    SqlAlchemyFoodCatalogueUnitOfWork,
)
from app.persistence.sqlalchemy_core.nutrition_evidence_uow import (
    SqlAlchemyNutritionEvidenceUnitOfWork,
)
from app.persistence.sqlalchemy_core.nutrition_publication import (
    create_nutrition_publication_service,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
    SqlAlchemyRecipeNutritionV2UnitOfWork,
    create_recipe_nutrition_v2_service,
)
from app.seed.food_ingredients import load_seed_entries
from app.services.recipe_raw_input_contributions import RawInputPin
from app.tests.test_foodos_v7_publication import _dump
from app.tests.test_recipe_raw_input_science import (
    public_supplier_pins,  # noqa: F401
    raw_science_bundle,
    resealed_amount,
)
from sqlalchemy import event

from scripts.audit_pr6_ru_food_data import seed_baseline

# Expected amounts are from the independently reproduced primary-source calculation.
COLESLAW = "CACFP6_CREAMY_COLESLAW"
CORN = "CACFP6_CORN_EDAMAME_BLEND"
TABBOULEH = "CACFP6_TABBOULEH"
ROWS = (
    (COLESLAW, 7, "CABBAGE_GREEN", 2346407, "170.097139", "352.271174869"),
    (COLESLAW, 8, "CABBAGE_RED", 2346408, "35.436904", "95.360708664"),
    (COLESLAW, 9, "CARROT", 2258586, "56.699046", "158.530532616"),
    (CORN, 6, "CARROT", 2258586, "170.097139", "475.591600644"),
    (TABBOULEH, 9, "BELL_PEPPER_RED", 2258590, "35.436904", "75.374294808"),
)


def _recipe_rows(scope, code):
    recipe = scope.recipes.get_by_code(code)
    (version,) = (
        v for v in scope.versions.list_for_recipe(recipe.id) if v.version_number == 1
    )
    return scope.versions.get_detail(version.id)


def _recipe_pin(scope, code, position, receipt):
    detail = _recipe_rows(scope, code)
    (row,) = (r for r in detail.ingredients if r.position == position)
    assert row.food_ingredient_id == receipt.ingredient_id
    return RawInputPin(detail.version.id, row.id, receipt.composition_version_id)


@pytest.fixture(scope="module")
def published(tmp_path_factory):
    config = DatabaseConfig(path=tmp_path_factory.mktemp("raw-line") / "base.sqlite")
    seed_baseline(config)
    engine = create_sqlite_engine(config)
    try:
        seeds = {s.canonical_code: s for s in load_seed_entries()}
        writer = create_nutrition_publication_service(engine)
        published = {
            food: writer.publish(raw_science_bundle(fdc, seeds[food]))
            for food, fdc in {(food, fdc) for _, _, food, fdc, _, _ in ROWS}
        }
        pins = {}
        with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
            for code, position, food, _, _, _ in ROWS:
                pins[code, position] = _recipe_pin(
                    scope, code, position, published[food]
                )
        return config, pins
    finally:
        engine.dispose()


@pytest.fixture
def case(published, tmp_path, public_supplier_pins):  # noqa: F811
    base, pins = published
    config = DatabaseConfig(path=tmp_path / "copy.sqlite")
    shutil.copyfile(base.path, config.path)
    engine = create_sqlite_engine(config)
    try:
        yield config, engine, pins
    finally:
        engine.dispose()


def _reject(result, reason):
    assert result.status == "HELD"
    assert result.reason == reason
    assert not result.nutrients
    assert result.mass_g is None and result.origin is None


def test_five_pinned_raw_rows_are_exact_after_cold_reopen(case):
    config, engine, pins = case
    before = _dump(config)
    svc = create_recipe_nutrition_v2_service(engine)
    ordinary = {
        version: svc.neutral_consumption_projection(version)
        for version in {p.recipe_version_id for p in pins.values()}
    }
    requested = tuple(pins.values())
    results = svc.raw_input_contributions(
        (*requested, requested[0]), nutrient_codes=NUTRIENT_CODES
    )
    assert len(results) == 5
    output = {r.pins: r for r in results}
    known_codes = set()
    known_count = 0
    for code, position, _, fdc, grams, potassium in ROWS:
        r = output[pins[code, position]]
        assert (r.status, r.reason, r.mass_g) == ("CONFIRMED", None, Decimal(grams))
        assert r.origin.fdc_id == fdc and r.origin.mass_state == "RAW"
        assert r.origin.april_profile_id != r.profile_id
        assert r.origin.review_version == 1
        assert (
            len(r.origin.evidence_digest) == len(r.origin.source_document_sha256) == 64
        )
        values = {n.code: n for n in r.nutrients}
        assert len(values) == len(r.nutrients) == 54
        assert set(values) == set(NUTRIENT_CODES)
        assert values["POTASSIUM"].unit == "mg"
        assert values["POTASSIUM"].amount == Decimal(potassium)
        available = {c for c, n in values.items() if n.amount is not None}
        known_codes.update(available)
        known_count += len(available)
        if code == TABBOULEH:
            assert values["ENERGY_KCAL"].amount == Decimal("9.56386465035302")
            assert values["VITAMIN_C"].amount == Decimal("50.214092968")
            assert values["IODINE"].amount is None
    assert (known_count, len(known_codes)) == (90, 22)
    engine.dispose()
    cold = create_recipe_nutrition_v2_service(engine)
    assert (
        cold.raw_input_contributions(requested, nutrient_codes=NUTRIENT_CODES)
        == results
    )
    assert {v: cold.neutral_consumption_projection(v) for v in ordinary} == ordinary
    assert _dump(config) == before


def test_aliases_foreign_pins_and_duplicate_conflicts_are_local(case):
    config, engine, pins = case
    service = create_recipe_nutrition_v2_service(engine)
    good = pins[COLESLAW, 9]
    reference = service.raw_input_contributions([good], nutrient_codes=("POTASSIUM",))[
        0
    ]
    assert reference.status == "CONFIRMED"
    before = _dump(config)
    with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
        salad = _recipe_rows(scope, TABBOULEH)
        (onion,) = (r for r in salad.ingredients if r.position == 8)
        frittata = _recipe_rows(scope, "SNAP4_SPANISH_FRITTATA")
        (potato,) = (r for r in frittata.ingredients if r.position == 1)
    ingredient = pins[CORN, 6]
    for wrong, reason in (
        (
            replace(ingredient, recipe_version_id=salad.version.id),
            "RAW_RECIPE_ROW_UNAVAILABLE",
        ),
        (
            replace(ingredient, recipe_ingredient_id=uuid4()),
            "RAW_RECIPE_ROW_UNAVAILABLE",
        ),
        (
            replace(
                ingredient,
                composition_version_id=pins[TABBOULEH, 9].composition_version_id,
            ),
            "RAW_SCIENCE_UNAVAILABLE",
        ),
        (
            RawInputPin(salad.version.id, onion.id, good.composition_version_id),
            "RAW_ROW_OUTSIDE_REVIEW",
        ),
        (
            RawInputPin(frittata.version.id, potato.id, good.composition_version_id),
            "RAW_ROW_OUTSIDE_REVIEW",
        ),
    ):
        rejected, neighbor = service.raw_input_contributions(
            [wrong, good], nutrient_codes=("POTASSIUM",)
        )
        _reject(rejected, reason)
        assert neighbor == reference
    conflict, neighbor = service.raw_input_contributions(
        [ingredient, replace(ingredient, composition_version_id=uuid4()), good],
        nutrient_codes=("POTASSIUM",),
    )
    _reject(conflict, "CONFLICTING_COMPOSITION_PINS")
    assert neighbor == reference
    assert _dump(config) == before


@pytest.mark.usefixtures("public_supplier_pins")
def test_changed_pepper_biotin_holds_unrelated_request_after_cold_reopen(tmp_path):
    config = DatabaseConfig(path=tmp_path / "resealed.sqlite")
    seed_baseline(config)
    engine = create_sqlite_engine(config)
    seeds = {s.canonical_code: s for s in load_seed_entries()}
    try:
        pepper = raw_science_bundle(2258590, seeds["BELL_PEPPER_RED"])
        (source,) = (
            row
            for row in json.loads(pepper.vector.observations_json)
            if row["nutrient_code"] == "BIOTIN"
        )
        assert (str(source["source_row_id"]), source["primary_lexeme"]) == (
            "27791438",
            "0.4267",
        )
        writer = create_nutrition_publication_service(engine)
        pepper_receipt = writer.publish(resealed_amount(pepper, "BIOTIN", "0.4268"))
        carrot_receipt = writer.publish(raw_science_bundle(2258586, seeds["CARROT"]))
        with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
            pepper_pin = _recipe_pin(scope, TABBOULEH, 9, pepper_receipt)
            neighbor_pin = _recipe_pin(scope, COLESLAW, 9, carrot_receipt)
            # The normal V2 decoder accepts the replacement and its local seal.
            vector = scope.nutrient_vectors.get(pepper_receipt.profile_id)
            assert vector.amount("BIOTIN") == Decimal("0.4268")
    finally:
        engine.dispose()

    before = _dump(config)
    cold = create_sqlite_engine(config)
    try:
        service = create_recipe_nutrition_v2_service(cold)
        pepper, neighbor = service.raw_input_contributions(
            [pepper_pin, neighbor_pin], nutrient_codes=("POTASSIUM",)
        )
        _reject(pepper, "RAW_SCIENCE_UNAVAILABLE")
        assert neighbor.status == "CONFIRMED"
        (potassium,) = neighbor.nutrients
        assert (potassium.code, potassium.amount) == (
            "POTASSIUM",
            Decimal("158.530532616"),
        )
    finally:
        cold.dispose()
    assert _dump(config) == before


def test_new_noncurrent_profile_leaves_exact_source_and_recipe_pins_readable(case):
    config, engine, pins = case
    source = pins[COLESLAW, 9]
    svc = create_recipe_nutrition_v2_service(engine)
    (previous,) = svc.raw_input_contributions([source], nutrient_codes=("POTASSIUM",))
    assert previous.status == "CONFIRMED"
    with SqlAlchemyFoodCatalogueUnitOfWork(engine) as uow:
        prior = uow.nutrition_profiles.get_current(previous.origin.food_ingredient_id)
        uow.nutrition_profiles.add(
            replace(
                prior,
                id=uuid4(),
                is_current=False,
                source_version="synthetic-new-candidate",
            )
        )
        uow.commit()
    unchanged = _dump(config)
    engine.dispose()
    assert svc.raw_input_contributions([source], nutrient_codes=("POTASSIUM",)) == (
        previous,
    )
    assert _dump(config) == unchanged


def _change_authority(engine, pin, change):
    if change == "binding":
        with SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
            uow.bindings.add(
                RecipeIngredientCompositionBinding(
                    pin.recipe_ingredient_id,
                    pin.composition_version_id,
                    REGISTRY_VERSION,
                    NUTRIENT_SET_VERSION,
                    COMPOSITION_CALCULATION_VERSION,
                    RECIPE_CALCULATION_VERSION,
                    datetime.now(timezone.utc),
                )
            )
            uow.commit()
        return
    if change == "assessment":
        with SqlAlchemyNutritionEvidenceUnitOfWork(engine) as uow:
            old = uow.evidence.get_current_assessment(pin.recipe_ingredient_id)
            uow.evidence.add_assessment(
                replace(
                    old,
                    id=uuid4(),
                    assessment_version=old.assessment_version + 1,
                    status_code=AssessmentStatus.BLOCKED,
                    issues=(NutritionAssessmentIssue.SOURCE_QUANTITY_MISMATCH,),
                    review_note="Синтетический отзыв подтверждения массы",
                )
            )
            uow.commit()
        return
    assert change == "profile"
    with SqlAlchemyFoodCatalogueUnitOfWork(engine) as uow:
        food = uow.ingredients.get_by_code("CARROT")
        old = uow.nutrition_profiles.get_current(food.id)
        uow.nutrition_profiles.clear_current(food.id)
        uow.nutrition_profiles.add(
            replace(old, id=uuid4(), source_version="synthetic-current-v2")
        )
        uow.commit()


@pytest.mark.parametrize("change", ["binding", "profile", "assessment"])
def test_concurrent_authority_change_uses_one_snapshot_then_holds_only_affected_row(
    case, change
):
    config, reader_engine, pins = case
    with closing(sqlite3.connect(config.path, isolation_level=None)) as db:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
    writer_engine = create_sqlite_engine(config)
    affected, neighbor = pins[COLESLAW, 9], pins[TABBOULEH, 9]
    pair = [affected, neighbor]
    svc = create_recipe_nutrition_v2_service(reader_engine)

    def read():
        return svc.raw_input_contributions(pair, nutrient_codes=("POTASSIUM",))

    before = read()
    assert [r.status for r in before] == ["CONFIRMED", "CONFIRMED"]

    changed = False

    def after_first_recipe_read(conn, cursor, statement, params, context, many):
        nonlocal changed
        if (
            not changed
            and statement.lstrip().upper().startswith("SELECT")
            and "food_recipe_versions" in statement.lower()
        ):
            changed = True
            _change_authority(writer_engine, affected, change)

    event.listen(reader_engine, "after_cursor_execute", after_first_recipe_read)
    try:
        overlapping = read()
    finally:
        event.remove(reader_engine, "after_cursor_execute", after_first_recipe_read)
        writer_engine.dispose()
    assert changed
    assert overlapping == before
    after_writer = _dump(config)
    reader_engine.dispose()
    stale, unaffected = read()
    _reject(
        stale,
        {
            "binding": "RAW_ROW_BINDING_CONFLICT",
            "assessment": "RAW_B1_ASSESSMENT_UNAVAILABLE",
            "profile": "RAW_APRIL_PROFILE_STALE",
        }[change],
    )
    assert unaffected == before[1]
    assert _dump(config) == after_writer


@pytest.mark.usefixtures("public_supplier_pins")
def test_reused_supplier_card_holds_only_wrong_cabbage_after_reopen(tmp_path):
    config = DatabaseConfig(path=tmp_path / "duplicate-supplier.sqlite")
    seed_baseline(config)
    engine = create_sqlite_engine(config)
    try:
        seeds = {s.canonical_code: s for s in load_seed_entries()}
        writer = create_nutrition_publication_service(engine)
        green = writer.publish(raw_science_bundle(2346407, seeds["CABBAGE_GREEN"]))
        red = writer.publish(
            raw_science_bundle(
                2346408,
                seeds["CABBAGE_RED"],
                item_id="synthetic-fdc-2346407",
            )
        )
        with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
            pins = [
                _recipe_pin(scope, COLESLAW, 7, green),
                _recipe_pin(scope, COLESLAW, 8, red),
            ]
    finally:
        engine.dispose()

    before = _dump(config)
    cold = create_sqlite_engine(config)
    try:
        good, bad = create_recipe_nutrition_v2_service(cold).raw_input_contributions(
            pins,
            nutrient_codes=("POTASSIUM",),
        )
        assert good.status == "CONFIRMED"
        assert good.nutrients[0].amount == Decimal("352.271174869")
        _reject(bad, "RAW_SCIENCE_UNAVAILABLE")
    finally:
        cold.dispose()
    assert _dump(config) == before
