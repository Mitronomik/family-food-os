"""Publish public USDA facts through a fabricated FoodOS schema and a real catalogue."""

import hashlib
import json
import shutil
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from threading import Barrier

import pytest
from app.db.config import DatabaseConfig
from app.domain.food_composition import CompositionStatus, MassState
from app.domain.nutrient_method_adapters import REGISTRY_V2
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyMealPlanReadScope,
    SqlAlchemyMealPlanUnitOfWork,
)
from app.persistence.sqlalchemy_core.nutrition_publication import (
    SqlAlchemyNutritionPublicationUnitOfWork,
)
from app.seed.food_ingredients import seed_food_ingredients
from app.services.food_composition import ApplicabilityAwareCompositionCalculator
from app.services.nutrition_publication import NutritionPublicationConflictError
from app.tests.persistence.test_meal_plan_repository import _plan
from app.tests.persistence.test_shopping_persistence import _prepare, _service
from app.tests.test_foodos_v7_staging import SCHEMA
from sqlalchemy import event

from scripts.foodos_publication_bundle import build_bundle
from scripts.foodos_publication_source import resolve_profile_source
from scripts.publish_foodos_profile import _publish_verified_bundle, publish_profile

RECEIPT = (
    Path(__file__).resolve().parents[3]
    / "data/curation/foodos-v7/cucumber-usda-foundation-2026-10-29.json"
)
RELEASE = "fdc_foundation_c3158a5d1b758f56ef20"
AMOUNTS = {
    "ENERGY_KCAL": Decimal("13.934925"),
    "PROTEIN": Decimal("0.625"),
    "FAT_TOTAL": Decimal("0.1775"),
    "CARBOHYDRATE_BY_DIFFERENCE": Decimal("2.9525"),
    "POTASSIUM": Decimal("169.6"),
}


@pytest.fixture
def artifact():
    receipt = json.loads(RECEIPT.read_bytes())
    food = receipt["food"]
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        db.execute(
            """INSERT INTO card
               (item_id,fdc_id,name_ru,description_en,state_code,label_status,
                family_status,data_type,publication_date,release_id,source_url,composition_basis)
               VALUES ('FI_synthetic',?,'Тестовый огурец',?,'raw','curated_full',
                       'catalog_family',?,?,?,?, 'reported_edible_food')""",
            (
                food["fdc_id"],
                food["description"],
                food["data_type"],
                food["publication_date"],
                RELEASE,
                receipt["source_url"],
            ),
        )
        db.execute(
            "INSERT INTO fdc_foods VALUES (?,?,?,?)",
            (food["fdc_id"], food["description"], food["data_type"], RELEASE),
        )
        db.execute(
            "INSERT INTO fdc_import_releases VALUES (?,?,?,?,?)",
            (
                RELEASE,
                receipt["archive_sha256"],
                receipt["archive_url"].split("/")[-1],
                receipt["archive_url"],
                "user_supplied_archive_imported",
            ),
        )
        definitions = {d["id"]: d for d in receipt["nutrient"]}
        for observation in receipt["food_nutrient"]:
            d = definitions[observation["nutrient_id"]]
            db.execute(
                "INSERT INTO fdc_archive_nutrient_dictionary VALUES (?,?,?,?,?)",
                (RELEASE, d["id"], d["nutrient_nbr"], d["unit_name"], d["name"]),
            )
            db.execute(
                "INSERT INTO fdc_nutrient_values VALUES (?,?,?,?,?,'official_archive_value',NULL,?,?)",
                (
                    food["fdc_id"],
                    d["nutrient_nbr"],
                    d["unit_name"],
                    d["name"],
                    observation["amount"],
                    d["id"],
                    observation["id"],
                ),
            )
        db.commit()
        yield db


@pytest.fixture(scope="module")
def seed(tmp_path_factory):
    config = DatabaseConfig(
        path=tmp_path_factory.mktemp("foodos-publish") / "seed.sqlite"
    )
    seed_food_ingredients(config)
    return config.path


@pytest.fixture
def catalogue(seed, tmp_path):
    path = tmp_path / "catalogue.sqlite"
    shutil.copyfile(seed, path)
    return DatabaseConfig(path=path)


def _dump(config):
    with closing(sqlite3.connect(config.path)) as db:
        return "\n".join(db.iterdump())


def _history(engine):
    household, first = _prepare(engine, unresolved=True)
    shopping = _service(engine)
    old_list = shopping.generate(household.id, first.plan.id)
    assert len(old_list.unresolved) == 1
    pin = first.member_selections[0]
    second = _plan(
        household.id,
        pin.member_id,
        pin.selection_id,
        revision=2,
        supersedes=first.plan.id,
    )
    with SqlAlchemyMealPlanUnitOfWork(engine) as scope:
        scope.plans.add_detail(second)
        scope.commit()
    new_list = shopping.generate(household.id, second.plan.id)
    return household.id, (first, second), (old_list, new_list)


def _old_profile(config):
    with closing(sqlite3.connect(config.path)) as db:
        return db.execute("""
            SELECT p.* FROM food_nutrition_profiles p
            JOIN food_ingredients f ON f.id=p.food_ingredient_id
            WHERE f.canonical_code='CUCUMBER' AND p.source_version='2026-04-30'
            AND p.source_id='2346406' AND p.source_name='USDA_FDC' AND p.is_current=1
        """).fetchone()


def test_cold_catalogue_calculation_and_existing_history(artifact, catalogue):
    bundle = build_bundle(resolve_profile_source(artifact))
    old_profile = _old_profile(catalogue)
    assert old_profile is not None
    engine = create_sqlite_engine(catalogue)
    try:
        household, plans, snapshots = _history(engine)
        published = _publish_verified_bundle(engine, bundle)
        assert not published.ingredient_created and published.bundle_created
        assert published.nutrient_value_count == 5
    finally:
        engine.dispose()

    engine = create_sqlite_engine(catalogue)
    try:
        with SqlAlchemyNutritionPublicationUnitOfWork(engine) as scope:
            profile = scope.nutrition_profiles.get_by_provenance(
                published.ingredient_id,
                "USDA_FDC",
                "2346406",
                bundle.profile.source_version,
            )
            assert profile.id == published.profile_id and not profile.is_current
            assert (
                profile.basis_grams,
                profile.kcal,
                profile.protein_g,
                profile.fat_g,
                profile.carbohydrates_g,
                profile.fiber_g,
            ) == (
                Decimal(100),
                AMOUNTS["ENERGY_KCAL"],
                AMOUNTS["PROTEIN"],
                AMOUNTS["FAT_TOTAL"],
                AMOUNTS["CARBOHYDRATE_BY_DIFFERENCE"],
                None,
            )
            vector = scope.nutrient_vectors.get(profile.id)
            assert vector.registry_version == REGISTRY_V2
            assert {v.definition.code: v.amount for v in vector.values} == AMOUNTS
            assert vector.amount("FIBER_TOTAL_DIETARY") is None
            receipt_bytes = RECEIPT.read_bytes()
            receipt = json.loads(receipt_bytes)
            potassium_evidence = next(
                row
                for row in json.loads(vector.observations_json)
                if row["nutrient_code"] == "POTASSIUM"
            )
            assert (
                potassium_evidence["source_receipt_sha256"]
                == hashlib.sha256(receipt_bytes).hexdigest()
            )
            assert potassium_evidence["release_sha256"] == receipt["archive_sha256"]
            assert potassium_evidence["source_locator"].endswith(
                "food_nutrient.csv/id=28912105"
            )
            assert potassium_evidence["source_unit"] == "MG"
            assert potassium_evidence["derivation_id"] == "1"
            assert potassium_evidence["qualifiers"]["min"] == "136.0"
            assert potassium_evidence["qualifiers"]["max"] == "211.0"
            assert "foodos_zip_sha256" not in potassium_evidence
            assert "foodos_sqlite_sha256" not in potassium_evidence
            calc = ApplicabilityAwareCompositionCalculator(
                scope.compositions, scope.nutrient_vectors, scope.nutrient_registry
            )
            result = calc.calculate(
                published.composition_version_id,
                registry_version=REGISTRY_V2,
                nutrient_codes=tuple(AMOUNTS),
            )
            assert result.status == CompositionStatus.COMPLETE
            assert (
                result.output_mass_state == MassState.INPUT
                and result.output_mass_g == 100
            )
            assert {v.definition.code: v.per_100_g for v in result.nutrients} == AMOUNTS
            potassium = next(
                v for v in result.nutrients if v.definition.code == "POTASSIUM"
            )
            assert potassium.definition.unit == "mg"
            incomplete = calc.calculate(
                published.composition_version_id,
                registry_version=REGISTRY_V2,
                nutrient_codes=("FIBER_TOTAL_DIETARY", "POTASSIUM"),
            )
            assert incomplete.status != CompositionStatus.COMPLETE
            assert {v.definition.code: v.per_100_g for v in incomplete.nutrients} == {
                "FIBER_TOTAL_DIETARY": None,
                "POTASSIUM": AMOUNTS["POTASSIUM"],
            }
        assert _old_profile(catalogue) == old_profile
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            for plan in plans:
                assert len(plan.servings) == 7
                assert scope.plans.get_detail(household, plan.plan.id) == plan
        shopping = _service(engine)
        for plan, snapshot in zip(plans, snapshots, strict=True):
            assert shopping.get_detail(household, snapshot.shopping_list.id) == snapshot
            assert shopping.get_current(household, plan.plan.id).stale == (
                plan == plans[0]
            )
        before = _dump(catalogue)
        replay = _publish_verified_bundle(engine, bundle)
        assert replay == replace(published, bundle_created=False)
        conflicting = replace(bundle, profile=replace(bundle.profile, estimated=True))
        with pytest.raises(NutritionPublicationConflictError):
            _publish_verified_bundle(engine, conflicting)
        assert _dump(catalogue) == before
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE card SET state_code='cooked'",
        "UPDATE card SET publication_date='2026-10-29'",
        "INSERT INTO card SELECT * FROM card; UPDATE card SET item_id='FI_another' WHERE rowid=2",
        "UPDATE card SET composition_basis='absolute_dry_matter'",
        "UPDATE fdc_import_releases SET sha256='changed'",
        "UPDATE fdc_nutrient_values SET unit='G' WHERE source_nutrient_id=1092",
        "UPDATE fdc_nutrient_values SET amount_per_100g=0 WHERE source_nutrient_id=1092",
        "UPDATE fdc_nutrient_values SET loq=170 WHERE source_nutrient_id=1092",
        "UPDATE fdc_nutrient_values SET source_row_id='28912106' WHERE source_nutrient_id=1092",
        "DELETE FROM fdc_nutrient_values WHERE source_nutrient_id=1092",
    ],
)
def test_changed_input_cannot_publish(artifact, catalogue, change):
    artifact.executescript(change)
    before = _dump(catalogue)
    with pytest.raises(ValueError):
        build_bundle(resolve_profile_source(artifact))
    assert _dump(catalogue) == before


def test_operator_rejects_unpinned_artifact(catalogue, tmp_path):
    before = _dump(catalogue)
    archive = tmp_path / "source.zip"
    archive.write_bytes(b"synthetic untrusted archive")
    with pytest.raises(ValueError):
        publish_profile(archive, catalogue.path)
    assert _dump(catalogue) == before


def test_fault_after_vector_write_rolls_back_whole_publication(artifact, catalogue):
    bundle = build_bundle(resolve_profile_source(artifact))
    before = _dump(catalogue)
    engine = create_sqlite_engine(catalogue)
    observed = []

    def fail_before_atomic(conn, cursor, statement, params, ctx, many):
        if statement.lower().startswith("insert into food_composition_versions"):
            assert (
                conn.exec_driver_sql(
                    """SELECT count(*) FROM nutrition_vector_seals s JOIN
                   food_nutrition_profiles p ON s.profile_id=p.id WHERE p.source_version=?""",
                    (bundle.profile.source_version,),
                ).scalar_one()
                == 1
            )
            observed.append("vector")
            raise RuntimeError("injected atomic publication failure")

    event.listen(engine, "before_cursor_execute", fail_before_atomic)
    try:
        with pytest.raises(RuntimeError, match="injected atomic"):
            _publish_verified_bundle(engine, bundle)
        assert observed == ["vector"]
        assert _dump(catalogue) == before
    finally:
        event.remove(engine, "before_cursor_execute", fail_before_atomic)
        engine.dispose()


def test_two_writers_converge_on_one_profile_and_composition(artifact, catalogue):
    bundle = build_bundle(resolve_profile_source(artifact))
    barrier = Barrier(2, timeout=10)

    def write():
        engine = create_sqlite_engine(catalogue)
        ready = False

        def sync_first_insert(conn, cursor, statement, params, ctx, many):
            nonlocal ready
            if not ready and statement.lower().startswith(
                "insert into food_nutrition_profiles"
            ):
                ready = True
                barrier.wait()

        event.listen(engine, "before_cursor_execute", sync_first_insert)
        try:
            return _publish_verified_bundle(engine, bundle)
        finally:
            event.remove(engine, "before_cursor_execute", sync_first_insert)
            engine.dispose()

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = [
            future.result() for future in [pool.submit(write), pool.submit(write)]
        ]
    assert first.profile_id == second.profile_id
    assert first.composition_version_id == second.composition_version_id
    assert {first.bundle_created, second.bundle_created} == {True, False}


def test_persistent_database_lock_leaves_target_unchanged(artifact, catalogue):
    bundle = build_bundle(resolve_profile_source(artifact))
    before = _dump(catalogue)
    engine = create_sqlite_engine(catalogue)
    with closing(sqlite3.connect(catalogue.path)) as owner:
        owner.execute("BEGIN IMMEDIATE")
        try:
            # Give SQLite an immediate BUSY response instead of a five-second wait.
            with engine.connect() as conn:
                conn.exec_driver_sql("PRAGMA busy_timeout=1")
            with pytest.raises(NutritionPublicationConflictError):
                _publish_verified_bundle(engine, bundle)
        finally:
            owner.rollback()
            engine.dispose()
    assert _dump(catalogue) == before
