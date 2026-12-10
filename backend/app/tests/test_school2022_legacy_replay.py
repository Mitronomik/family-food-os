"""Cold historical receipts before and after the School2022 scientific publication."""

import shutil
from dataclasses import replace

import pytest
from app.db.config import DatabaseConfig
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_recipe_composition import (
    create_food_recipe_catalogue_service,
)
from app.seed import dc4_a3_russian_step_corrections as a3
from app.seed.r1h_school2022_main import seed_r1h_school2022_main
from app.seed.r2_breakfast_capacity import seed_r2_breakfast_capacity
from app.seed.r2b_fish_main_diversity import seed_r2b_fish_main_diversity
from app.seed.r2c_breakfast_grain_diversity import seed_r2c_breakfast_grain_diversity
from app.seed.r2e_cottage_casserole import seed_r2e_cottage_casserole
from app.seed.r3a_school2022_main_batch import publish_r3a_school2022_main_batch
from app.seed.r3b_school2022_breakfast_batch import (
    publish_r3b_school2022_breakfast_batch,
)
from app.seed.r3c_school2022_main_batch import publish_r3c_school2022_main_batch
from app.seed.school2022_prepared_portions import publish_school2022_prepared_portions
from app.services import school2022_prepared_source as source
from app.services.food_recipes import RecipeCatalogueConflictError
from app.tests.test_dc4_a3_russian_step_corrections import db_dump, r3a_source_rows
from app.tests.test_mr_prepared_portion_authority import _restore_with_wrong_value

LEGACY_WRITERS = (
    seed_r1h_school2022_main,
    seed_r2_breakfast_capacity,
    seed_r2b_fish_main_diversity,
    seed_r2c_breakfast_grain_diversity,
    seed_r2e_cottage_casserole,
    publish_r3a_school2022_main_batch,
    publish_r3b_school2022_breakfast_batch,
    publish_r3c_school2022_main_batch,
    a3.seed_dc4_a3_russian_step_corrections,
)


@pytest.fixture(scope="module")
def published(tmp_path_factory):
    config = DatabaseConfig(
        path=tmp_path_factory.mktemp("school-history") / "catalogue.sqlite"
    )
    a3.seed_dc4_a3_russian_step_corrections(config)

    # Even on the corrected v2, the pre-existing energy writers need only
    # their original source contracts. The new scientific package may be offline.
    def unexpected_read(*args):
        pytest.fail("A legacy receipt opened the later School2022 scientific package")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(source, "school_cards", unexpected_read)
        original = [writer(config) for writer in LEGACY_WRITERS]
    result = publish_school2022_prepared_portions(config)
    assert sum(row.status == "FRESH" for row in result) == 37
    assert sum(row.status == "HELD" for row in result) == 1
    return config, original


def test_prior_publishers_keep_their_receipts_on_the_expanded_catalogue(published):
    config, original = published
    before = db_dump(config)
    for writer, receipt in zip(LEGACY_WRITERS, original, strict=True):
        assert writer(config) == receipt, writer.__name__
        assert db_dump(config) == before, writer.__name__


@pytest.mark.parametrize(
    "damage", ["unexpected_head", "corrected_parent", "school_successor"]
)
def test_historical_replay_rejects_damaged_school_lineage(published, tmp_path, damage):
    baseline, _ = published
    target = tmp_path / "altered.sqlite"
    code = a3.CORRECTION_CODES[0]
    if damage == "unexpected_head":
        shutil.copyfile(baseline.path, target)
        config = DatabaseConfig(path=target)
        engine = create_sqlite_engine(config)
        try:
            catalogue = create_food_recipe_catalogue_service(engine)
            recipe = catalogue.get_by_code(code)
            seed = a3._r3a_recipe_seed(r3a_source_rows()[code])
            foreign = replace(seed.version, change_note="Другая редакция")
            head = catalogue.append_trusted_version(recipe.id, foreign)
            assert head.version.version_number == 4
        finally:
            engine.dispose()
    else:
        engine = create_sqlite_engine(baseline)
        try:
            catalogue = create_food_recipe_catalogue_service(engine)
            recipe = catalogue.get_by_code(code)
            _, corrected, school = catalogue.list_versions(recipe.id)
        finally:
            engine.dispose()
        if damage == "corrected_parent":
            pin, nutrient = corrected.id, "ENERGY_KCAL"
        else:
            pin, nutrient = school.id, "RIBOFLAVIN"
        config = _restore_with_wrong_value(baseline, target, pin, nutrient, "amount")

    before = db_dump(config)
    for writer in (
        publish_r3a_school2022_main_batch,
        a3.seed_dc4_a3_russian_step_corrections,
    ):
        with pytest.raises(RecipeCatalogueConflictError):
            writer(config)
        assert db_dump(config) == before
