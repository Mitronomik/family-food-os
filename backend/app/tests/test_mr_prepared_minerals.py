"""Acceptance and failure probes for the bounded MR prepared-mineral source."""

import json
import shutil
import sqlite3
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.db.config import DatabaseConfig
from app.domain import mr_prepared_mineral_policy as policy
from app.domain.composite_lunch_selection import _member_nutrients
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyPreparedRecipeNutritionRepository,
)
from app.seed import mr_prepared_minerals as mr
from app.services.planner import PlannerService
from app.services.recipe_nutrition_v2 import (
    RecipeNutritionV2ConflictError,
    RecipeNutritionV2UnavailableError,
)


@pytest.fixture(scope="module")
def subjects():
    return {d.card: d for d in mr.decisions()}


@pytest.fixture(scope="module")
def baseline(tmp_path_factory):
    config = DatabaseConfig(
        path=tmp_path_factory.mktemp("mr-prepared") / "fixture.sqlite"
    )
    mr.r3d.seed_r3d_final_dc3_batch(config)
    return config.path


@pytest.fixture
def database(baseline, tmp_path):
    p = tmp_path / "copied.sqlite"
    shutil.copyfile(baseline, p)
    return DatabaseConfig(path=p)


def _rows(config):
    with sqlite3.connect(config.path) as db:
        return {
            name: Counter(db.execute(f'SELECT * FROM "{name}"'))
            for (name,) in db.execute(
                "select name from sqlite_master where type='table' and name not like 'sqlite_%'"
            )
        }


def test_only_accepted_cells_and_declared_portions(subjects):
    assert len(subjects) == 11
    assert {k for k, d in subjects.items() if not d.admitted} == {
        "1.3",
        "1.4",
        "1.16",
        "2.9",
        "2.11",
    }
    assert Counter(n for d in subjects.values() for n, _ in d.admitted) == {
        "CALCIUM": 5,
        "MAGNESIUM": 6,
        "PHOSPHORUS": 5,
        "IRON": 6,
    }
    assert subjects["6.9"].held == (("CALCIUM", "SOURCE_SERIES_CONFLICT"),)
    assert subjects["6.19"].held == (("PHOSPHORUS", "SOURCE_SERIES_CONFLICT"),)


@pytest.mark.parametrize(
    "damage", ["APPENDIX_6", "age", "unit", "digest", "portion", "rights", "energy"]
)
def test_source_and_predecessor_fail_closed(subjects, damage):
    _, _, bundle = mr.r3d._load_contract()
    card = next(
        c.copy()
        for c in bundle["cards"]
        if (c["source_section_code"], c["source_card_code"]) == ("APPENDIX_5", "6.9")
    )
    pack = json.loads((mr.REPOSITORY_ROOT / policy.MANIFEST).read_bytes())
    rec = pack["cards"]["6.9"].copy()
    spec = subjects["6.9"].original
    assert mr._decision(card, rec, spec) == subjects["6.9"]
    if damage == "APPENDIX_6":
        card["source_section_code"] = "APPENDIX_6"
    elif damage == "age":
        rec["variant"] = "7_11"
    elif damage == "unit":
        card["raw_card_text"] = card["raw_card_text"].replace(
            "Минеральные вещества, мг", "Минеральные вещества, мкг"
        )
        card["raw_card_sha256"] = rec["source_card_sha256"] = mr.hashlib.sha256(
            card["raw_card_text"].encode()
        ).hexdigest()
    elif damage == "digest":
        rec["source_card_sha256"] = "0" * 64
    elif damage == "portion":
        rec["output_g"] = "100"
    elif damage == "rights":
        spec = replace(spec, rights_review_status="UNKNOWN")
    elif damage == "energy":
        rec["energy_kcal"] = "999"
    with pytest.raises(ValueError):
        mr._decision(card, rec, spec)


def test_atomic_successors_replay_old_seeds_and_planner(database, subjects):
    before = _rows(database)
    results = mr.publish_mr_prepared_minerals(database)
    after = _rows(database)
    changed = {k for k in before if before[k] != after[k]}
    assert changed == {
        "food_recipe_versions",
        "food_recipe_ingredients",
        "food_recipe_steps",
        "recipe_prepared_nutrition_authorities",
        "recipe_prepared_nutrient_values",
    }
    for k in changed:
        assert before[k] <= after[k]
    assert Counter(r.status for r in results) == {"FRESH": 6, "HELD": 5}
    pins = {r.recipe_code: r.version_id for r in results}
    replay = mr.publish_mr_prepared_minerals(database)
    assert Counter(r.status for r in replay) == {"EXACT_REPLAY": 6, "HELD": 5}
    assert {r.recipe_code: r.version_id for r in replay} == pins
    old_egg = dict(mr.r1f.seed_r1f_prepared_output(database).recipe_version_ids)
    old_batch = dict(
        mr.r3d.seed_r3d_final_dc3_batch(database).publication.recipe_version_ids
    )
    assert after == _rows(database)
    eng = mr.create_sqlite_engine(database)
    try:
        cat = mr.create_food_recipe_catalogue_service(eng)
        nut = mr.create_recipe_nutrition_v2_service(eng)
        planner = PlannerService(None, None, cat, None, None, recipe_nutrition=nut)
        current = {r.canonical_code: r for r in planner.compose_candidate_admission()}
        seen = {}
        for d in subjects.values():
            code = d.original.recipe_code
            origin = (old_egg | old_batch)[code]
            rev = cat.get_version(pins[code])
            old = nut.prepared_canonical_nutrition(origin)
            assert all(old.per_serving_amount(n) is None for n in mr.COLUMNS)
            assert (
                old.per_serving_amount("ENERGY_KCAL")
                == dict(d.original.expected_available_amounts)["ENERGY_KCAL"]
            )
            assert current[code].recipe_version_id == pins[code]
            if d.admitted:
                assert rev.created_from_version_id == origin and rev.version_number == 2
            else:
                assert rev.id == origin and rev.version_number == 1
            p = nut.prepared_canonical_nutrition(rev.id)
            assert all(
                p.per_serving_amount(n) == dict(d.admitted).get(n) for n in mr.COLUMNS
            )
            seen[d.card] = SimpleNamespace(
                nutrients_per_serving=p.per_base_serving,
                kcal_per_serving=p.per_serving_amount("ENERGY_KCAL"),
            )
        member = uuid4()

        def total(menu):
            _, amounts = _member_nutrients([menu], [member], seen)[0]
            return {n.code: n.amount for n in amounts}

        assert total([("4.1", Decimal("0.5"))])["IRON"] == Decimal("0.5")
        mixed = total([("4.1", Decimal(1)), ("6.9", Decimal(1))])
        assert mixed["CALCIUM"] is None and mixed["IRON"] == Decimal("1.7")
    finally:
        eng.dispose()


@pytest.mark.parametrize("failure_point", ["values", "authority", "commit"])
def test_failed_successor_is_rolled_back(
    database, subjects, monkeypatch, failure_point
):
    before = _rows(database)

    def fail(*args):
        raise RuntimeError("injected " + failure_point)

    if failure_point == "commit":
        monkeypatch.setattr(mr.SqlAlchemyRecipeNutritionV2UnitOfWork, "commit", fail)
    else:
        monkeypatch.setattr(
            SqlAlchemyPreparedRecipeNutritionRepository, "add_" + failure_point, fail
        )
    eng = mr.create_sqlite_engine(database)
    try:
        with pytest.raises(RuntimeError, match="injected"):
            mr._publish(eng, subjects["4.1"])
    finally:
        eng.dispose()
    assert before == _rows(database)


def test_concurrent_replay_later_head_and_revocation(database, subjects, monkeypatch):
    eng = mr.create_sqlite_engine(database)
    try:
        d = subjects["4.1"]
        with ThreadPoolExecutor(2) as pool:
            receipts = list(pool.map(lambda _: mr._publish(eng, d), range(2)))
        assert {r.status for r in receipts} == {"FRESH", "EXACT_REPLAY"}
        assert receipts[0].version_id == receipts[1].version_id
        cat = mr.create_food_recipe_catalogue_service(eng)
        nut = mr.create_recipe_nutrition_v2_service(eng)
        rid = cat.get_by_code(d.original.recipe_code).id
        old = cat.list_versions(rid)[0].id
        cat.append_trusted_version(
            rid,
            replace(
                d.original.trusted_recipe_seed.version,
                change_note="Unrelated reviewed revision",
            ),
        )
        before = _rows(database)
        with pytest.raises(RecipeNutritionV2ConflictError):
            mr._publish(eng, d)
        assert before == _rows(database)
        assert mr._publish(eng, subjects["6.9"]).status == "FRESH"
        monkeypatch.setattr(policy, "ACTIVE_EDITIONS", frozenset())
        before = _rows(database)
        with pytest.raises(ValueError):
            mr.publish_mr_prepared_minerals(database)
        with pytest.raises(RecipeNutritionV2UnavailableError):
            nut.prepared_canonical_nutrition(receipts[0].version_id)
        assert (
            nut.prepared_canonical_nutrition(old).per_serving_amount("ENERGY_KCAL")
            == 63
        )
        assert before == _rows(database)
    finally:
        eng.dispose()
