"""Contract #404. Private audit archives are not required."""

import hashlib
import json
import os
import shutil
import sqlite3
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from decimal import Decimal
from pathlib import Path
from threading import Barrier

import pytest
from app.db.config import DatabaseConfig
from app.domain.meal_patterns import MealRole
from app.persistence.sqlalchemy_core.composite_lunch_read import (
    create_composite_lunch_service,
)
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.isolated_lunch_preview import _LunchReadScope
from app.persistence.sqlalchemy_core.nutrition_publication import (
    create_nutrition_publication_service,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    create_recipe_nutrition_v2_service,
)
from app.seed import fic_milk_beef as seed
from app.seed.mr_prepared_minerals import publish_mr_prepared_minerals
from app.seed.mr_prepared_portions import publish_mr_prepared_portions
from app.seed.school2022_prepared_portions import publish_school2022_prepared_portions
from app.services import fic_milk_beef as source
from app.services import recipe_fic_inputs as fic
from app.services.declared_macros import load_portions
from app.services.food_ingredients import TrustedNutritionSeed
from app.services.nutrition_publication import NutritionPublicationConflictError
from app.tests.test_composite_lunch_application import _on_soup_day
from app.tests.test_composite_lunch_application import (
    technical_week as technical_week,  # noqa: PLC0414
)
from sqlalchemy import event
from sqlalchemy.exc import OperationalError

from scripts.core_integration_recovery import database_snapshot
from scripts.foodos_batch_declared_macros import audit


def digest(data):
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def test_source_and_legacy_evidence():
    observed = {}
    for bundle in seed._load_bundles(seed.registry_definitions()):
        food = bundle.ingredient.canonical_code
        profile, vector = bundle.profile, bundle.vector
        assert profile.carbohydrates_g is None and len(profile.observations) == 5
        carb = next(
            o for o in profile.observations if o.source_field == "carbohydrates_g"
        )
        assert carb.state.name == "METHOD_INCOMPATIBLE"
        assert profile.source_version == source.SOURCE_VERSION
        assert profile.source_id == source.SOURCE_CODES[food]
        assert len(vector.values) == 18
        observed[food] = {
            x["observation"]["source_field"]: x["observation"]["source_value"]
            for x in json.loads(vector.observations_json)
        }
        assert len(observed[food]) == 26
        assert carb.source_literal == observed[food]["carbh"]
        assert (
            fic._signature(
                profile,
                profile.observations,
                vector.observations_json,
                vector.value_sha256,
                bundle.atomic_composition.provenance,
            )
            == fic._PUBLICATIONS[food]
        )
    assert (
        digest(observed)
        == "a44cbbbb30e0b99c5aa923cdbb52191017ffcd13c264f43ed49090a8d9f233ff"
    )


@pytest.mark.parametrize(
    "file,old,new",
    [
        ("36.json", '"code":18', '"code":19'),
        ("36.json", '"fat":16.0', '"fat":16'),
        ("36.json", '"mdsug":0.0', '"mdsug":null'),
        ("548.json", '"prot":2.82', '"prot":2.9'),
        ("rows.json", '"81"', '"82"'),
        ("README.md", "ФГБУН", ""),
        ("mapping", '"kcal"', '"g"'),
        (
            "mapping",
            '"canonical_code": null',
            '"canonical_code": "CARBOHYDRATE_AVAILABLE"',
        ),
    ],
)
def test_reject_before_open(tmp_path, monkeypatch, file, old, new):
    shutil.copytree(source.PACKAGE, tmp_path / "copy")
    monkeypatch.setattr(source, "PACKAGE", tmp_path / "copy")
    path = source.PACKAGE / file
    if file == "mapping":
        shutil.copyfile(seed.step4.MAPPING_PATH, path)
        monkeypatch.setattr(seed.step4, "MAPPING_PATH", path)
    raw = path.read_text()
    assert old in raw
    path.write_text(raw.replace(old, new, 1))
    monkeypatch.setattr(
        seed, "create_sqlite_engine", lambda *_: pytest.fail("opened database")
    )
    with pytest.raises(ValueError), seed.disposable_dc4_copy(DatabaseConfig(path)):
        pytest.fail("accepted damaged assets")


def _assert_projection(candidates, report):
    pins = load_portions()
    units = {d.code: d.unit for d in seed.registry_definitions()}
    counts = Counter()
    amounts = []
    targets = []
    known = 0
    for c in candidates:
        code = c.canonical_code
        recipe = report["recipes"][code]
        rows = c.ingredient_inputs
        assert recipe["ingredient_inputs"] == [asdict(r) for r in rows]
        assert [r.position for r in rows] == sorted({r.position for r in rows})
        for row in rows:
            counts[row.food] += 1
            known += sum(v is not None for _, _, v in row.amounts)
            if row.food not in source.PRODUCTS:
                continue
            assert row.purpose == "INPUT_ONLY" and row.version_id == c.recipe_version_id
            assert len(row.amounts) == 54 and {k: u for k, u, _ in row.amounts} == units
            targets.append(
                [
                    code,
                    recipe["version"],
                    pins[code].seed,
                    row.position,
                    row.food,
                    format(row.mass_g.normalize(), "f"),
                ]
            )
            fields = {
                k: None if v is None else format(v.normalize(), "f")
                for k, _, v in row.amounts
            }
            assert (
                fields["CARBOHYDRATE_AVAILABLE"]
                is fields["CARBOHYDRATE_BY_DIFFERENCE"]
                is None
            )
            amounts.append([code, row.position, fields])
    assert known == 2105
    assert {k: counts.pop(k) for k in ("SUGAR", "WATER", "RICE_GROATS")} == {
        "SUGAR": 15,
        "WATER": 8,
        "RICE_GROATS": 5,
    }
    assert counts == {fic.BUTTER: 37, fic.ONION: 18, source.MILK: 22, source.BEEF: 14}
    assert (
        sum(
            v is not None
            for c in candidates
            for row in c.ingredient_inputs
            if row.food in counts
            for _, _, v in row.amounts
        )
        == 1601
    )
    assert len({r[0] for r in targets}) == 32
    assert (
        digest(sorted(targets))
        == "a7958af3711beb36c46c216ac407deccdfa1a207d7a1334696214744ebbdc992"
    )
    assert (
        digest(sorted(amounts))
        == "f19d10aad149b280bb99f2071f7f5f4555ab56c045ee0af6eef6070f965777dc"
    )


PUBLISHERS = (
    publish_mr_prepared_minerals,
    publish_mr_prepared_portions,
    publish_school2022_prepared_portions,
)


@pytest.fixture
def prepared_copy(technical_week):
    original, engine, home, week, _ = technical_week
    ids = (home, week.plan.id, _on_soup_day(week, MealRole.LUNCH).id)
    initial = create_composite_lunch_service(engine).assess(*ids)
    for publisher in PUBLISHERS:
        publisher(original)
    before = database_snapshot(original.path)
    with seed.disposable_dc4_copy(original) as (cfg, publish):
        assert not cfg.path.samefile(original.path)
        copied_engine = seed.create_sqlite_engine(cfg)
        try:
            yield cfg, copied_engine, publish, ids, initial
        finally:
            copied_engine.dispose()
    assert not cfg.path.exists()
    assert database_snapshot(original.path) == before


def test_replay_history_both_readers_and_local_damage(prepared_copy, monkeypatch):
    cfg, engine, publish, ids, initial = prepared_copy
    lunch = create_composite_lunch_service(engine)

    def goulash(assessment):
        return next(
            c
            for c in assessment.candidates
            if c.canonical_code == "SCHOOL2022_54_2M_BEEF_GOULASH"
        )

    old = goulash(initial).recipe_version_id
    archives = [None]
    if os.getenv("FOODOS_V8_ARCHIVE"):
        archives.append(Path(os.environ["FOODOS_V8_ARCHIVE"]))
    before = [audit(cfg.path, a) for a in archives]
    previous = lunch.assess(*ids)
    first = publish()
    assert (
        first.ingredient_created_count,
        first.bundle_created_count,
        first.nutrient_value_count,
    ) == (0, 2, 36)
    snapshot = database_snapshot(cfg.path)
    repeat = publish()
    assert repeat.results == tuple(
        replace(r, bundle_created=False) for r in first.results
    )
    for publisher in PUBLISHERS:
        assert {x.status for x in publisher(cfg)} == {"HELD", "EXACT_REPLAY"}
    actual = lunch.assess(*ids)
    assert sum(len(c.known_nutrient_codes) for c in actual.candidates) == 491

    def without(c):
        return replace(
            c,
            ingredient_inputs=tuple(
                r for r in c.ingredient_inputs if r.food not in source.PRODUCTS
            ),
        )

    assert (
        replace(actual, candidates=tuple(map(without, actual.candidates))) == previous
    )
    for archive, base in zip(archives, before, strict=True):
        report = audit(cfg.path, archive)
        _assert_projection(actual.candidates, report)
        for recipe in report["recipes"].values():
            recipe["ingredient_inputs"] = [
                r
                for r in recipe["ingredient_inputs"]
                if r["food"] not in source.PRODUCTS
            ]
        assert report == base
    with monkeypatch.context() as m:
        m.setattr(source, "ROWS_SHA", "f" * 64)
        assert lunch.assess(*ids) == previous
    reader = fic.PreparedRecipeReader(create_recipe_nutrition_v2_service(engine))
    with _LunchReadScope(engine) as scope:
        assert not reader.in_scope(
            scope, scope.versions.get_detail(old)
        ).ingredient_inputs
        detail = scope.versions.get_detail(goulash(actual).recipe_version_id)
        first_row, *rest = detail.ingredients
        for changes in (
            {"quantity": first_row.quantity + 1},
            {"prep_note": "Иная ветвь"},
        ):
            other = replace(detail, ingredients=(replace(first_row, **changes), *rest))
            assert not reader.in_scope(scope, other).ingredient_inputs
        swapped = replace(
            detail,
            ingredients=(
                replace(rest[0], position=1),
                replace(first_row, position=2),
                *rest[1:],
            ),
        )
        assert not reader.in_scope(scope, swapped).ingredient_inputs
        profiles = type(scope.nutrition_profiles)
        compositions = type(scope.compositions)
        vectors = type(scope.nutrient_vectors)
        get = vectors.get

    milk, beef = first.results
    original = profiles.id_by_provenance
    find = compositions.find_version

    def missing(repo, key, *args):
        return None if key == milk.ingredient_id else original(repo, key, *args)

    def substituted(repo, key, version):
        node = find(repo, key, version)
        if key == milk.ingredient_id:
            return replace(node, profile_id=beef.profile_id)
        return node

    # The same contract reference alone cannot establish that the pair exists.
    for cls, attr, fn in (
        (profiles, "id_by_provenance", missing),
        (compositions, "find_version", substituted),
    ):
        with monkeypatch.context() as m:
            m.setattr(cls, attr, fn)
            assert lunch.assess(*ids) == previous
            assert audit(cfg.path) == before[0]

    def damaged(repo, key):
        vec = get(repo, key)
        return (
            replace(vec, observations_json="[]")
            if key == first.results[0].profile_id
            else vec
        )

    with monkeypatch.context() as m:
        m.setattr(vectors, "get", damaged)
        with pytest.raises(NutritionPublicationConflictError):
            publish()
        damaged_result = lunch.assess(*ids)
        assert damaged_result == replace(
            actual,
            candidates=tuple(
                replace(
                    c,
                    ingredient_inputs=tuple(
                        r for r in c.ingredient_inputs if r.food != source.MILK
                    ),
                )
                for c in actual.candidates
            ),
        )

    # Damage a non-identity column only when materialising milk. A full
    # profile SELECT in the pair check would also suppress all beef rows.
    def bad_date(conn, cursor, statement, params, context, many):
        field = "food_nutrition_profiles.verified_at"
        if statement.startswith("SELECT ") and field in statement:
            statement = statement.replace(
                field,
                "CASE WHEN food_nutrition_profiles.source_id = '928' "
                "AND food_nutrition_profiles.source_name = 'FIC_RU_NUT_DB' "
                f"THEN 'bad-date' ELSE {field} END AS verified_at",
                1,
            )
        return statement, params

    event.listen(engine, "before_cursor_execute", bad_date, retval=True)
    try:
        assert lunch.assess(*ids) == damaged_result
    finally:
        event.remove(engine, "before_cursor_execute", bad_date)
    assert database_snapshot(cfg.path) == snapshot
    foreign = TrustedNutritionSeed(
        Decimal(100),
        Decimal(100),
        Decimal(5),
        Decimal(2),
        Decimal(15),
        Decimal(1),
        "LEGACY_SYNTHETIC",
        "CURRENT-1",
        "1",
        "synthetic",
        seed._load_bundles(seed.registry_definitions())[0].profile.verified_at,
    )
    current = create_food_catalogue_service(engine).attach_nutrition_profile(
        first.results[0].ingredient_id, foreign
    )
    assert current.is_current
    unchanged = database_snapshot(cfg.path)
    with pytest.raises(NutritionPublicationConflictError):
        publish()
    assert lunch.assess(*ids) == damaged_result
    assert database_snapshot(cfg.path) == unchanged


def test_partial_history_and_occupied_version(prepared_copy):
    cfg, engine, publish, *_ = prepared_copy
    milk, beef = seed._load_bundles(seed.registry_definitions())
    single = create_nutrition_publication_service(engine)
    with sqlite3.connect(cfg.path) as db:
        db.execute("UPDATE households SET name = 'Другой дом'")
    with pytest.raises(NutritionPublicationConflictError):
        publish()
    with sqlite3.connect(cfg.path) as db:
        db.execute("UPDATE households SET name = 'Синтетическая семья'")
    single.publish(milk)

    def conflict():
        before = database_snapshot(cfg.path)
        with pytest.raises(NutritionPublicationConflictError):
            publish()
        assert database_snapshot(cfg.path) == before

    conflict()
    single.publish(
        replace(beef, atomic_composition=replace(beef.atomic_composition, version=2))
    )
    conflict()


def test_rollback_all_stages_and_commit_uncertainty(prepared_copy, monkeypatch):
    cfg, engine, publish, *_ = prepared_copy
    monkeypatch.setattr(seed, "create_sqlite_engine", lambda *_: engine)
    initial = database_snapshot(cfg.path)

    class Stop(Exception):
        pass

    for table, n in [
        ("food_nutrition_profiles", 1),
        ("food_nutrition_profile_observations", 5),
        ("nutrition_vector_seals", 1),
        ("food_composition_versions", 1),
        ("food_nutrition_profiles", 2),
        ("food_composition_versions", 2),
        ("commit", 1),
    ]:
        seen = []

        def stop(*args, table=table, seen=seen, n=n):
            if table == "commit" or args[2].startswith(f"INSERT INTO {table} "):
                seen.append(1)
                if len(seen) == n:
                    raise Stop()

        key = "commit" if table == "commit" else "after_cursor_execute"
        event.listen(engine, key, stop)
        try:
            with pytest.raises(Stop):
                publish()
        finally:
            event.remove(engine, key, stop)
        assert database_snapshot(cfg.path) == initial
    from app.persistence.sqlalchemy_core.nutrition_publication import (
        SqlAlchemyNutritionPublicationUnitOfWork as Unit,
    )

    commit = Unit.commit

    def lost_ack(unit):
        commit(unit)
        raise Stop()

    with monkeypatch.context() as m:
        m.setattr(Unit, "commit", lost_ack)
        with pytest.raises(Stop):
            publish()
    assert publish().bundle_created_count == 0


def test_concurrent_publication(prepared_copy):
    _, _, publish, *_ = prepared_copy
    barrier = Barrier(2)

    def writer(_):
        barrier.wait(timeout=10)
        try:
            return publish().bundle_created_count
        except OperationalError as error:
            assert error.orig.sqlite_errorcode == sqlite3.SQLITE_BUSY
            return 0

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(writer, range(2))) == [0, 2]
    assert publish().bundle_created_count == 0


def test_missing_publications_never_write(technical_week):
    original, *_ = technical_week
    # Nothing, MR minerals alone, then both MR publications without School2022.
    for publisher in PUBLISHERS:
        before = database_snapshot(original.path)
        with seed.disposable_dc4_copy(original) as (copy, publish):
            snapshot = database_snapshot(copy.path)
            with pytest.raises(
                NutritionPublicationConflictError, match="три публикации"
            ):
                publish()
            assert database_snapshot(copy.path) == snapshot
        assert database_snapshot(original.path) == before
        publisher(original)


@pytest.mark.parametrize("configured", [True, False])
def test_application_path_and_aliases_rejected(tmp_path, monkeypatch, configured):
    path = tmp_path / "app.sqlite"
    path.touch()
    if configured:
        monkeypatch.setenv("FAMILY_FOOD_DB_PATH", str(path))
    else:
        monkeypatch.setattr(seed, "DEFAULT_DATABASE_PATH", path)
    symbolic, hard = tmp_path / "symbolic", tmp_path / "hard"
    symbolic.symlink_to(path)
    hard.hardlink_to(path)
    for alias in (path, symbolic, hard):
        with (
            pytest.raises(ValueError, match="базе приложения"),
            seed.disposable_dc4_copy(DatabaseConfig(alias)),
        ):
            pytest.fail("opened application database")
    assert path.read_bytes() == b""


def test_copy_cannot_be_redirected_to_original(technical_week, monkeypatch):
    original, *_ = technical_week
    before = database_snapshot(original.path)
    with seed.disposable_dc4_copy(original) as (cfg, publish):
        cfg.path.unlink()
        cfg.path.symlink_to(original.path)
        with pytest.raises(ValueError, match="Подменена"):
            publish()
    with pytest.raises(ValueError):
        publish()

    create_engine = seed.create_sqlite_engine

    def redirect(config):
        config.path.unlink()
        config.path.hardlink_to(original.path)
        return create_engine(config)

    monkeypatch.setattr(seed, "create_sqlite_engine", redirect)
    with (
        seed.disposable_dc4_copy(original) as (_, publish),
        pytest.raises(ValueError, match="Подменена"),
    ):
        publish()
    assert database_snapshot(original.path) == before


def test_missing_mineral_parent_with_all_current_heads(prepared_copy, monkeypatch):
    cfg, engine, publish, *_ = prepared_copy
    with _LunchReadScope(engine) as scope:
        cls = type(scope.prepared)
    get = cls.get_authority

    def missing(repo, key):
        row = get(repo, key)
        if row and row.review_reference.startswith(
            "data/curation/mr-prepared-minerals-"
        ):
            return None
        return row

    monkeypatch.setattr(cls, "get_authority", missing)
    before = database_snapshot(cfg.path)
    with pytest.raises(NutritionPublicationConflictError, match="три публикации"):
        publish()
    assert database_snapshot(cfg.path) == before
