"""Initial-week Nutrition qualification must track exact source editions."""

import json
import sqlite3
from contextlib import closing
from dataclasses import replace
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from app.domain.food_composition import CompositionUnavailableError
from app.domain.nutrient_vector_backfill_v1 import value_set_digest
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
    create_recipe_nutrition_v2_service,
)
from app.services.composite_lunch_selection import _nutrient_units
from app.services.initial_week_nutrition import nutrition_fingerprint
from app.services.initial_week_qualification import CurrentAdmissionUnavailable
from app.tests.initial_week_qualification import (
    CHICKEN,
    TechnicalWeekSource,
    issue_grants,
)
from app.tests.persistence.test_initial_week_generation import (
    WEEK,
    _fresh_db,
    _generate,
    _receipt,
)
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414 -- expose existing pytest fixture
)
from app.tests.test_recipe_nutrition_v2 import baseline as baseline  # noqa: PLC0414
from app.tests.test_recipe_nutrition_v2 import (
    database as database,  # noqa: PLC0414 -- expose existing pytest fixture
)
from app.tests.test_recipe_nutrition_v2 import spec


def test_prepared_source_drift_with_identical_nutrients_cannot_write_week(
    tmp_path, seed
):
    path = tmp_path / "source-change.sqlite"
    with _fresh_db(path, seed) as engine:
        version = UUID(seed.versions[CHICKEN])
        nutrition = create_recipe_nutrition_v2_service(engine)
        before = nutrition.prepared_canonical_nutrition(version)
        with closing(sqlite3.connect(path)) as db:
            db.execute("DROP TRIGGER recipe_prepared_nutrition_authorities_no_update")
            changed = db.execute(
                "UPDATE recipe_prepared_nutrition_authorities SET source_version=?, source_document_sha256=? WHERE recipe_version_id=?",
                ("review-control-revision", "c" * 64, version.hex),
            )
            assert changed.rowcount == 1
            db.commit()
        assert nutrition.prepared_canonical_nutrition(version) == before
        with pytest.raises(CurrentAdmissionUnavailable):
            _generate(engine, TechnicalWeekSource(seed.archive), seed)
        with closing(sqlite3.connect(path)) as db:
            assert db.execute("SELECT COUNT(*) FROM meal_plans").fetchone() == (0,)
            assert db.execute(
                "SELECT COUNT(*) FROM meal_plan_initial_admission_receipts"
            ).fetchone() == (0,)


def _catalogue_pin(engine, recipe_id, *, prepared):
    nutrition = create_recipe_nutrition_v2_service(engine)
    with (
        SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope,
        SqlAlchemyMealPlanReadScope(engine) as plans,
    ):
        recipe = scope.versions.get_detail(recipe_id)
        profile = (
            nutrition.prepared_canonical_nutrition_in_scope(scope, recipe_id)
            if prepared
            else nutrition.calculate_in_scope(scope, recipe_id)
        )
        facts = plans.plans.get_diagnostic_recipe_facts({recipe_id})[recipe_id]
        kwargs = {
            "recipe": recipe,
            "catalogue": scope,
            "ingredient_facts": facts.ingredients,
            "units": _nutrient_units(scope.nutrient_registry, profile.registry_version),
        }
        return profile, nutrition_fingerprint(profile, **kwargs)


@pytest.mark.parametrize("edition_change", ["review", "value_provenance"])
def test_same_numbers_reissued_for_a_different_source_have_a_distinct_pin(
    tmp_path, seed, edition_change
):
    path = tmp_path / "review-edition.sqlite"
    with _fresh_db(path, seed) as engine:
        recipe = UUID(seed.versions[CHICKEN])
        before, old_pin = _catalogue_pin(engine, recipe, prepared=True)
        with closing(sqlite3.connect(path)) as db:
            db.execute("DROP TRIGGER recipe_prepared_nutrition_authorities_no_update")
            if edition_change == "review":
                changed = db.execute(
                    "UPDATE recipe_prepared_nutrition_authorities SET review_reference=review_reference||'-test-edition' WHERE recipe_version_id=?",
                    (recipe.hex,),
                )
            else:
                db.execute("DROP TRIGGER recipe_prepared_nutrient_values_no_update")
                row = db.execute(
                    "UPDATE recipe_prepared_nutrient_values SET provenance_json=json_set(provenance_json, '$.test_edition', 2) "
                    "WHERE recipe_version_id=? AND nutrient_code='ENERGY_KCAL'",
                    (recipe.hex,),
                )
                assert row.rowcount == 1
                values = [
                    {
                        "nutrient_code": code,
                        "amount": Decimal(amount),
                        "provenance_json": source,
                    }
                    for code, amount, source in db.execute(
                        "SELECT nutrient_code, amount, provenance_json FROM recipe_prepared_nutrient_values WHERE recipe_version_id=?",
                        (recipe.hex,),
                    )
                ]
                changed = db.execute(
                    "UPDATE recipe_prepared_nutrition_authorities SET value_sha256=? WHERE recipe_version_id=?",
                    (value_set_digest(values), recipe.hex),
                )
            assert changed.rowcount == 1
            db.commit()
        after, revised_pin = _catalogue_pin(engine, recipe, prepared=True)
        assert before == after and revised_pin != old_pin
        with pytest.raises(CurrentAdmissionUnavailable):
            _generate(engine, TechnicalWeekSource(seed.archive), seed)
        with closing(sqlite3.connect(path)) as db:
            assert db.execute("SELECT COUNT(*) FROM meal_plans").fetchone() == (0,)
        # Only the existing fixture publisher issues the replacement technical
        # material; it receives source facts before Planner proposes a week.
        old = json.loads((seed.archive / "edition-1.json").read_bytes())
        records = old["candidates"]["recipes"]
        assert records[CHICKEN]["nutrition_pin"] == old_pin
        records[CHICKEN]["nutrition_pin"] = revised_pin
        subjects = {
            str(m): old["policy"]["scope"]["subjects"][str(m)] for m in seed.members
        }
        reissued = tmp_path / "reissued-test-material"
        reissued.mkdir()
        issue_grants(reissued, seed.household, WEEK, subjects, records)
        source = TechnicalWeekSource(reissued, "2")
        saved = _generate(engine, source, seed)
        result = _receipt(engine, source, seed.household, saved.plan.id)
        assert (
            json.loads(result.payload_json)["inputs"]["candidates"]["sha256"]
            == source._edition("2").candidates.sha256
        )


def test_derived_nutrition_requires_actual_bound_composition_versions(database):
    engine = create_sqlite_engine(database)
    try:
        version = (
            create_recipe_nutrition_v2_service(engine)
            .publish_binding(spec())
            .recipe_version_id
        )
        profile, pin = _catalogue_pin(engine, version, prepared=False)
        assert len(profile.bindings) == 1 and len(pin) == 64
        with (
            SqlAlchemyRecipeNutritionV2ReadScope(engine) as read,
            SqlAlchemyMealPlanReadScope(engine) as plans,
        ):
            forged = replace(
                profile,
                bindings=(
                    replace(profile.bindings[0], composition_version_id=uuid4()),
                ),
            )
            with pytest.raises(CompositionUnavailableError):
                nutrition_fingerprint(
                    forged,
                    recipe=read.versions.get_detail(version),
                    catalogue=read,
                    ingredient_facts=plans.plans.get_diagnostic_recipe_facts({version})[
                        version
                    ].ingredients,
                    units=_nutrient_units(
                        read.nutrient_registry, profile.registry_version
                    ),
                )
    finally:
        engine.dispose()


@pytest.mark.parametrize("change", ["rights", "card"])
def test_chicken_rights_and_source_scope_remain_part_of_the_pin(tmp_path, seed, change):
    path = tmp_path / "r1f-source.sqlite"
    with _fresh_db(path, seed) as engine:
        recipe = UUID(seed.versions[CHICKEN])
        before, old_pin = _catalogue_pin(engine, recipe, prepared=True)
        with closing(sqlite3.connect(path)) as db:
            db.execute("DROP TRIGGER recipe_prepared_nutrition_authorities_no_update")
            db.execute("DROP TRIGGER trg_food_recipe_versions_no_update")
            # Move both local records together. Prepared-source equality still
            # holds; the approved technical package is pinned to the prior scope.
            if change == "rights":
                db.execute(
                    "UPDATE food_recipe_versions SET rights_basis='test-only revised scope' WHERE id=?",
                    (recipe.hex,),
                )
                db.execute(
                    "UPDATE recipe_prepared_nutrition_authorities SET rights_basis='test-only revised scope' WHERE recipe_version_id=?",
                    (recipe.hex,),
                )
            else:
                db.execute(
                    "UPDATE food_recipe_versions SET source_recipe_id='TEST_OTHER_CARD' WHERE id=?",
                    (recipe.hex,),
                )
                db.execute(
                    "UPDATE recipe_prepared_nutrition_authorities SET source_id='TEST_OTHER_CARD' WHERE recipe_version_id=?",
                    (recipe.hex,),
                )
            db.commit()
        after, revised_pin = _catalogue_pin(engine, recipe, prepared=True)
        assert before == after and revised_pin != old_pin
        with pytest.raises(CurrentAdmissionUnavailable):
            _generate(engine, TechnicalWeekSource(seed.archive), seed)
        with closing(sqlite3.connect(path)) as db:
            assert db.execute("SELECT COUNT(*) FROM meal_plans").fetchone() == (0,)
            assert db.execute(
                "SELECT COUNT(*) FROM meal_plan_initial_admission_receipts"
            ).fetchone() == (0,)
