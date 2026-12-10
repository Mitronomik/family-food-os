"""Fresh, replay, local conflicts and atomic publication of the accepted School2022 class."""

import shutil
import sqlite3
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from threading import Barrier

import pytest
from app.db.config import DatabaseConfig
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyPreparedRecipeNutritionRepository,
)
from app.seed import school2022_prepared_portions as publisher
from app.seed.dc4_a3_russian_step_corrections import (
    seed_dc4_a3_russian_step_corrections,
)
from app.tests.test_mr_prepared_minerals import _rows


@pytest.fixture(scope="module")
def baseline(tmp_path_factory):
    path = tmp_path_factory.mktemp("school2022-prepared") / "catalogue.sqlite"
    seed_dc4_a3_russian_step_corrections(DatabaseConfig(path=path))
    return path


@pytest.fixture
def database(baseline, tmp_path):
    path = tmp_path / "catalogue.sqlite"
    shutil.copyfile(baseline, path)
    return DatabaseConfig(path=path)


@pytest.fixture
def cards():
    return {c.card: c for c in publisher.school_cards()}


def test_batch_preserves_old_rows_and_replays_immutable_profile_ids(database, cards):
    before = _rows(database)
    fresh = publisher.publish_school2022_prepared_portions(database)
    assert Counter(row.status for row in fresh) == {"FRESH": 37, "HELD": 1}
    (held,) = [row for row in fresh if row.status == "HELD"]
    assert held.recipe_code == cards["54-1т"].recipe_code
    assert not held.admitted and len(held.held) == 11
    assert sum(len(row.admitted) for row in fresh) == 407
    after = _rows(database)
    assert before.keys() == after.keys()
    assert all(before[name] <= after[name] for name in before)
    assert {name for name in before if before[name] != after[name]} == {
        "food_recipe_versions",
        "food_recipe_ingredients",
        "food_recipe_steps",
        "recipe_prepared_nutrition_authorities",
        "recipe_prepared_nutrient_values",
    }
    assert (
        after["recipe_prepared_nutrient_values"].total()
        - before["recipe_prepared_nutrient_values"].total()
        == 407 + 37
    )
    replay = publisher.publish_school2022_prepared_portions(database)
    assert Counter(row.status for row in replay) == {"EXACT_REPLAY": 37, "HELD": 1}
    assert [row.version_id for row in fresh] == [row.version_id for row in replay]
    assert _rows(database) == after

    engine = publisher.create_sqlite_engine(database)
    try:
        by_recipe = {row.recipe_code: row for row in fresh}
        nutrition = publisher.create_recipe_nutrition_v2_service(engine)
        goulash = nutrition.prepared_canonical_nutrition(
            by_recipe[cards["54-2м"].recipe_code].version_id
        )
        assert [
            goulash.per_serving_amount(code)
            for code in (
                "ENERGY_KCAL",
                "FAT_TOTAL",
                "THIAMIN",
                "SODIUM",
                "POTASSIUM",
                "CALCIUM",
                "MAGNESIUM",
                "PHOSPHORUS",
                "IRON",
                "IODINE",
                "SELENIUM",
            )
        ] == list(
            map(
                Decimal,
                (
                    "185.6",
                    "13.1",
                    ".03",
                    "97",
                    "258",
                    "12",
                    "19",
                    "133",
                    "1.98",
                    "14",
                    ".25",
                ),
            )
        )
        assert goulash.per_serving_amount("PROTEIN") is None
    finally:
        engine.dispose()


@pytest.mark.parametrize("stage", ["authority", "values", "commit"])
def test_failed_card_rolls_back_but_an_independent_card_survives(
    database, cards, monkeypatch, stage
):
    before = _rows(database)
    engine = publisher.create_sqlite_engine(database)
    try:
        with monkeypatch.context() as patch:
            target, method = (
                (publisher.SqlAlchemyRecipeNutritionV2UnitOfWork, "commit")
                if stage == "commit"
                else (SqlAlchemyPreparedRecipeNutritionRepository, f"add_{stage}")
            )

            def fail(*args):
                raise RuntimeError(f"injected {stage}")

            patch.setattr(target, method, fail)
            with pytest.raises(RuntimeError, match=f"injected {stage}"):
                publisher._publish_card(engine, cards["54-2м"])
        assert _rows(database) == before
        assert publisher._publish_card(engine, cards["54-26м"]).status == "FRESH"
    finally:
        engine.dispose()


def test_simultaneous_qualified_card_creates_exactly_one_successor(database, cards):
    card = cards["54-2м"]
    gate = Barrier(2)

    def publish():
        engine = publisher.create_sqlite_engine(database)
        try:
            gate.wait(timeout=10)
            return publisher._publish_card(engine, card)
        finally:
            engine.dispose()

    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(publish) for _ in range(2)]
        results = [task.result() for task in tasks]
    assert Counter(r.status for r in results) == {"FRESH": 1, "EXACT_REPLAY": 1}
    assert results[0].version_id == results[1].version_id


def test_tampered_parent_holds_one_card_and_preserves_every_original_row(
    database, cards
):
    code = cards["54-2м"].recipe_code
    engine = publisher.create_sqlite_engine(database)
    try:
        catalogue = publisher.create_food_recipe_catalogue_service(engine)
        recipe = catalogue.get_by_code(code)
        current = catalogue.get_latest_verified(recipe.id)
        with publisher.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
            seed = publisher._fixture_persisted_seed(uow, current)
        catalogue.append_trusted_version(
            recipe.id, replace(seed, change_note="Другая редакция карты")
        )
    finally:
        engine.dispose()
    before = _rows(database)
    result = publisher.publish_school2022_prepared_portions(database)
    assert Counter(r.status for r in result) == {"FRESH": 36, "CONFLICT": 1, "HELD": 1}
    (conflict,) = [r for r in result if r.status == "CONFLICT"]
    assert (
        conflict.recipe_code == code and conflict.version_id is None and conflict.held
    )
    after = _rows(database)
    assert all(before[name] <= after[name] for name in before)
    assert (
        after["food_recipe_versions"].total() - before["food_recipe_versions"].total()
        == 36
    )


@pytest.mark.parametrize("damage", ["step_gap", "invalid_seal"])
def test_invalid_history_conflicts_only_its_source_card(database, damage):
    first_card = publisher.school_cards()[0]
    with sqlite3.connect(database.path) as conn:
        (version_id,) = conn.execute(
            "SELECT v.id FROM food_recipe_versions v "
            "JOIN food_recipes r ON r.id = v.recipe_id "
            "WHERE r.canonical_code = ? ORDER BY v.version_number DESC LIMIT 1",
            (first_card.recipe_code,),
        ).fetchone()
        if damage == "step_gap":
            trigger_name = "trg_food_recipe_steps_no_update"
            update = (
                "UPDATE food_recipe_steps SET position = position + 1 WHERE id = "
                "(SELECT id FROM food_recipe_steps WHERE recipe_version_id = ? "
                "ORDER BY position DESC LIMIT 1)"
            )
            params = (version_id,)
        else:
            trigger_name = "recipe_prepared_nutrition_authorities_no_update"
            update = "UPDATE recipe_prepared_nutrition_authorities SET value_sha256 = ? WHERE recipe_version_id = ?"
            params = ("g" * 64, version_id)
        (trigger,) = conn.execute(
            "SELECT sql FROM sqlite_master WHERE name = ?", (trigger_name,)
        ).fetchone()
        conn.execute(f"DROP TRIGGER {trigger_name}")
        assert conn.execute(update, params).rowcount == 1
        conn.execute(trigger)
    before = _rows(database)
    receipts = publisher.publish_school2022_prepared_portions(database)
    assert Counter(r.status for r in receipts) == {
        "FRESH": 36,
        "CONFLICT": 1,
        "HELD": 1,
    }
    conflict = receipts[0]
    assert (
        conflict.recipe_code == first_card.recipe_code and conflict.status == "CONFLICT"
    )
    assert conflict.version_id is None and not conflict.admitted and conflict.held
    after = _rows(database)
    assert all(before[name] <= after[name] for name in before)
    assert (
        after["food_recipe_versions"].total() - before["food_recipe_versions"].total()
        == 36
    )
