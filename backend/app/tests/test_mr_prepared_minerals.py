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
from app.domain.nutrient_vector_backfill_v1 import value_set_digest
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
    pack = mr.source_manifest()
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
        # A revoked fresh write is local. The unaffected historical v2 still replays.
        batch = mr.publish_mr_prepared_minerals(database)
        assert Counter(r.status for r in batch) == {
            "CONFLICT": 5,
            "HELD": 5,
            "EXACT_REPLAY": 1,
        }
        (replayed,) = (r for r in batch if r.status == "EXACT_REPLAY")
        assert replayed.recipe_code == subjects["6.9"].original.recipe_code
        assert all(r.version_id is None for r in batch if r.status == "CONFLICT")
        with pytest.raises(RecipeNutritionV2UnavailableError):
            nut.prepared_canonical_nutrition(receipts[0].version_id)
        assert (
            nut.prepared_canonical_nutrition(old).per_serving_amount("ENERGY_KCAL")
            == 63
        )
        assert before == _rows(database)
    finally:
        eng.dispose()


def _direct_spec(d):
    original = d.original
    version = replace(
        original.trusted_recipe_seed.version, change_note=f"{policy.RULE} {d.reference}"
    )
    seed = replace(original.trusted_recipe_seed, version=version)
    amounts = original.expected_available_amounts + d.admitted
    return replace(
        original,
        trusted_recipe_seed=seed,
        recipe_version_number=2,
        require_recipe_inactive=False,
        review_reference=d.reference,
        expected_available_amounts=amounts,
        expected_unknown_codes=tuple(
            k for k in mr.NUTRIENT_CODES if k not in dict(amounts)
        ),
    )


@pytest.mark.parametrize(
    "damage",
    [
        "withdrawn",
        "another_card",
        "invented_digest",
        "different_amount",
        "ordinary_reference",
        "stripped_fields",
        "changed_structure",
        "unmarked_revision",
    ],
)
def test_normal_writer_cannot_publish_outside_the_exact_mr_decision(
    database, subjects, monkeypatch, damage
):
    d = subjects["4.1"]
    spec = _direct_spec(d)
    if damage == "changed_structure":
        spec = replace(
            spec,
            trusted_recipe_seed=replace(
                spec.trusted_recipe_seed,
                version=replace(
                    spec.trusted_recipe_seed.version,
                    steps=("Совсем другая технология",),
                ),
            ),
        )
    if damage == "unmarked_revision":
        spec = replace(
            spec,
            review_reference=d.original.review_reference,
            trusted_recipe_seed=replace(
                spec.trusted_recipe_seed,
                version=replace(
                    spec.trusted_recipe_seed.version, change_note="Another revision"
                ),
            ),
        )
    eng = mr.create_sqlite_engine(database)
    try:
        cat = mr.create_food_recipe_catalogue_service(eng)
        rid = cat.get_by_code(d.original.recipe_code).id
        if damage == "withdrawn":
            monkeypatch.setattr(policy, "ACTIVE_EDITIONS", frozenset())
        elif damage == "another_card":
            spec = replace(spec, review_reference=subjects["6.9"].reference)
        elif damage == "invented_digest":
            spec = replace(
                spec, review_reference=spec.review_reference[:-64] + "0" * 64
            )
        elif damage == "different_amount":
            spec = replace(
                spec,
                expected_available_amounts=tuple(
                    (k, v + 1 if k == "IRON" else v)
                    for k, v in spec.expected_available_amounts
                ),
            )
        elif damage == "ordinary_reference":
            spec = replace(spec, review_reference=d.original.review_reference)
        elif damage == "stripped_fields":
            spec = replace(
                spec,
                expected_available_amounts=spec.expected_available_amounts[:-1],
                expected_unknown_codes=spec.expected_unknown_codes + ("IRON",),
            )
        before = _rows(database)
        with (
            pytest.raises(RecipeNutritionV2ConflictError),
            mr.SqlAlchemyRecipeNutritionV2UnitOfWork(eng) as u,
        ):
            cat.append_trusted_version_in_scope(
                u, rid, spec.trusted_recipe_seed.version
            )
            mr.create_recipe_nutrition_v2_service(eng).publish_prepared_in_scope(
                u, spec
            )
        assert before == _rows(database)
    finally:
        eng.dispose()


def test_held_card_checks_current_head_and_leaves_valid_siblings_available(
    database, subjects
):
    eng = mr.create_sqlite_engine(database)
    try:
        cat = mr.create_food_recipe_catalogue_service(eng)
        d = subjects["2.9"]
        assert mr._publish(eng, d).status == "HELD"
        v = cat.append_trusted_version(
            cat.get_by_code(d.original.recipe_code).id,
            replace(
                d.original.trusted_recipe_seed.version,
                change_note="Independent recipe revision",
            ),
        )
        before = _rows(database)
        with pytest.raises(RecipeNutritionV2ConflictError):
            mr._publish(eng, d)
        assert before == _rows(database)
        results = mr.publish_mr_prepared_minerals(database)
        r = next(r for r in results if r.recipe_code == d.original.recipe_code)
        assert (
            r.status == "CONFLICT"
            and cat.get_latest_verified(v.recipe.id).version.id == v.version.id
        )
        assert sum(r.status == "FRESH" for r in results) == 6
    finally:
        eng.dispose()


def test_inactive_ingredient_blocks_only_its_recipe(database, subjects):
    from app.persistence.sqlalchemy_core.food_ingredient_composition import (
        create_food_catalogue_service,
    )

    eng = mr.create_sqlite_engine(database)
    try:
        food = create_food_catalogue_service(eng)
        cat = mr.create_food_recipe_catalogue_service(eng)
        food.deactivate(food.get_by_code("CABBAGE_GREEN").id)
        code = subjects["1.2а"].original.recipe_code
        rid = cat.get_by_code(code).id
        old = cat.list_versions(rid)
        rows = mr.publish_mr_prepared_minerals(database)
        assert Counter(r.status for r in rows) == {"FRESH": 5, "HELD": 5, "CONFLICT": 1}
        assert next(
            r for r in rows if r.recipe_code == code
        ).status == "CONFLICT" and old == cat.list_versions(rid)
    finally:
        eng.dispose()


def test_exact_historical_receipt_remains_distinct_from_current_permission(
    database, subjects, monkeypatch
):
    eng = mr.create_sqlite_engine(database)
    try:
        d = subjects["4.1"]
        r = mr._publish(eng, d)
        svc = mr.create_recipe_nutrition_v2_service(eng)
        spec = _direct_spec(d)
        before = _rows(database)
        monkeypatch.setattr(policy, "ACTIVE_EDITIONS", frozenset())
        assert svc.publish_prepared(spec).disposition.value == "EXACT_REPLAY"
        assert svc.prepared_historical_canonical_nutrition(
            r.version_id
        ).per_serving_amount("IRON") == Decimal(1)
        with pytest.raises(RecipeNutritionV2UnavailableError):
            svc.neutral_consumption_projection(r.version_id)
        monkeypatch.setattr(policy, "HISTORICAL_READABLE_EDITIONS", frozenset())
        with pytest.raises(RecipeNutritionV2UnavailableError):
            svc.prepared_historical_canonical_nutrition(r.version_id)
        with pytest.raises(RecipeNutritionV2ConflictError):
            svc.publish_prepared(spec)
        assert before == _rows(database)
    finally:
        eng.dispose()


def test_stored_well_sealed_but_unqualified_values_are_unusable_cold(
    database, subjects, monkeypatch
):
    import app.services.recipe_nutrition_v2 as owning

    eng = mr.create_sqlite_engine(database)
    try:
        d = subjects["2.15"]
        spec = _direct_spec(d)
        cat = mr.create_food_recipe_catalogue_service(eng)
        rid = cat.get_by_code(d.original.recipe_code).id
        wrong = replace(
            spec,
            expected_available_amounts=tuple(
                (k, v + 1 if k == "IRON" else v)
                for k, v in spec.expected_available_amounts
            ),
        )
        # Simulate the former writer: it creates a valid storage seal for a wrong figure.
        with monkeypatch.context() as legacy:
            legacy.setattr(
                owning, "matches_prepared_mr_decision", lambda *a, **kw: True
            )
            with mr.SqlAlchemyRecipeNutritionV2UnitOfWork(eng) as u:
                detail = cat.append_trusted_version_in_scope(
                    u, rid, spec.trusted_recipe_seed.version
                )
                mr.create_recipe_nutrition_v2_service(eng).publish_prepared_in_scope(
                    u, wrong
                )
                u.commit()
    finally:
        eng.dispose()
    eng = mr.create_sqlite_engine(database)
    try:
        svc = mr.create_recipe_nutrition_v2_service(eng)
        with pytest.raises(RecipeNutritionV2UnavailableError):
            svc.prepared_canonical_nutrition(detail.version.id)
        with pytest.raises(RecipeNutritionV2UnavailableError):
            svc.prepared_historical_canonical_nutrition(detail.version.id)
        with pytest.raises(RecipeNutritionV2ConflictError):
            svc.publish_prepared(wrong)
    finally:
        eng.dispose()


@pytest.mark.parametrize("code", ["IRON", "ENERGY_KCAL"])
def test_well_sealed_mr_row_with_wrong_provenance_is_rejected_cold(
    database, subjects, monkeypatch, code
):
    repository = SqlAlchemyPreparedRecipeNutritionRepository
    original_add_values = repository.add_values
    original_add_authority = repository.add_authority
    damaged_values = ()

    def digest(values):
        return value_set_digest(
            tuple(
                {
                    "nutrient_code": value.nutrient_code,
                    "amount": value.amount,
                    "provenance_json": value.provenance_json,
                }
                for value in values
            )
        )

    def add_damaged_values(self, values):
        nonlocal damaged_values
        rows = []
        for value in values:
            if value.nutrient_code == code:
                provenance = json.loads(value.provenance_json)
                provenance["source_locator"] = "https://example.invalid/another-card"
                value = replace(
                    value,
                    provenance_json=json.dumps(
                        provenance,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                )
            rows.append(value)
        damaged_values = tuple(rows)
        original_add_values(self, damaged_values)

    def add_resealed_authority(self, authority):
        assert len(damaged_values) == authority.value_count
        original_add_authority(
            self, replace(authority, value_sha256=digest(damaged_values))
        )

    spec = _direct_spec(subjects["4.1"])
    eng = mr.create_sqlite_engine(database)
    try:
        cat = mr.create_food_recipe_catalogue_service(eng)
        rid = cat.get_by_code(spec.recipe_code).id
        # Simulate a defective writer that persists a valid seal for one wrong
        # source reference, without altering the amounts or the decision.
        with (
            monkeypatch.context() as legacy,
            mr.SqlAlchemyRecipeNutritionV2UnitOfWork(eng) as u,
        ):
            legacy.setattr(repository, "add_values", add_damaged_values)
            legacy.setattr(repository, "add_authority", add_resealed_authority)
            detail = cat.append_trusted_version_in_scope(
                u, rid, spec.trusted_recipe_seed.version
            )
            result = mr.create_recipe_nutrition_v2_service(
                eng
            ).publish_prepared_in_scope(u, spec)
            u.commit()
    finally:
        eng.dispose()

    eng = mr.create_sqlite_engine(database)
    try:
        vid = detail.version.id
        with mr.SqlAlchemyRecipeNutritionV2UnitOfWork(eng) as u:
            authority = u.prepared.get_authority(vid)
            stored = u.prepared.list_values(vid)
            assert authority is not None
            assert authority.value_sha256 == digest(stored)
            assert authority.value_count == len(stored)
            assert authority.review_reference == result.authority.review_reference
            assert {v.nutrient_code: v.amount for v in stored} == dict(
                spec.expected_available_amounts
            )
            expected = {v.nutrient_code: v.provenance_json for v in result.values}
            assert {
                v.nutrient_code
                for v in stored
                if v.provenance_json != expected[v.nutrient_code]
            } == {code}
        svc = mr.create_recipe_nutrition_v2_service(eng)
        before = _rows(database)
        for read in (
            svc.prepared_canonical_nutrition,
            svc.prepared_historical_canonical_nutrition,
            svc.neutral_consumption_projection,
        ):
            with pytest.raises(
                RecipeNutritionV2UnavailableError, match="row provenance mismatch"
            ):
                read(vid)
        with pytest.raises(RecipeNutritionV2ConflictError):
            svc.publish_prepared(spec)
        assert before == _rows(database)
    finally:
        eng.dispose()


@pytest.mark.parametrize("damage", ["committed_orphan", "newer_head", "inactive"])
def test_normal_fresh_authority_requires_same_uow_current_active_successor(
    database, subjects, damage
):
    d = subjects["4.1"]
    spec = _direct_spec(d)
    eng = mr.create_sqlite_engine(database)
    try:
        cat = mr.create_food_recipe_catalogue_service(eng)
        rid = cat.get_by_code(d.original.recipe_code).id
        nut = mr.create_recipe_nutrition_v2_service(eng)
        if damage == "committed_orphan":
            cat.append_trusted_version(rid, spec.trusted_recipe_seed.version)
            before = _rows(database)
            with pytest.raises(RecipeNutritionV2ConflictError):
                nut.publish_prepared(spec)
        else:
            if damage == "inactive":
                cat.deactivate(rid)
            before = _rows(database)
            with (
                pytest.raises(RecipeNutritionV2ConflictError),
                mr.SqlAlchemyRecipeNutritionV2UnitOfWork(eng) as u,
            ):
                cat.append_trusted_version_in_scope(
                    u, rid, spec.trusted_recipe_seed.version
                )
                if damage == "newer_head":
                    cat.append_trusted_version_in_scope(
                        u,
                        rid,
                        replace(
                            spec.trusted_recipe_seed.version,
                            change_note="Newer approved head",
                        ),
                    )
                nut.publish_prepared_in_scope(u, spec)
        assert before == _rows(database)
    finally:
        eng.dispose()


@pytest.mark.parametrize(
    "field,value",
    [
        ("source_data_type", "LABORATORY_MEASUREMENT"),
        ("rights_review_status", "BOUNDED_FACTUAL_USE_REVIEWED"),
    ],
)
def test_predecessor_own_seal_does_not_authorize_wrong_source_metadata(
    tmp_path, subjects, field, value, monkeypatch
):
    from app.seed.food_ingredients import seed_food_ingredients

    d = subjects["4.1"]
    cfg = DatabaseConfig(path=tmp_path / "prior.sqlite")
    seed_food_ingredients(cfg)
    eng = mr.create_sqlite_engine(cfg)
    try:
        cat = mr.create_food_recipe_catalogue_service(eng)
        nut = mr.create_recipe_nutrition_v2_service(eng)
        cat.reconcile_seed((d.original.trusted_recipe_seed,))
        old = nut.publish_prepared(replace(d.original, **{field: value}))
        assert old.disposition.value == "FRESH"
        rid = cat.get_by_code(d.original.recipe_code).id
        cat._activate_after_policy_check(rid)
        assert (
            nut.prepared_canonical_nutrition(
                old.authority.recipe_version_id
            ).per_serving_amount("ENERGY_KCAL")
            == 63
        )
        before = _rows(cfg)
        spec = replace(_direct_spec(d), **{field: value})
        with (
            pytest.raises(RecipeNutritionV2ConflictError),
            mr.SqlAlchemyRecipeNutritionV2UnitOfWork(eng) as u,
        ):
            cat.append_trusted_version_in_scope(
                u, rid, spec.trusted_recipe_seed.version
            )
            nut.publish_prepared_in_scope(u, spec)
        assert before == _rows(cfg)
        import app.services.recipe_nutrition_v2 as owning

        # The previous reader would have accepted these correctly hashed but wrong source fields.
        with (
            monkeypatch.context() as legacy,
            mr.SqlAlchemyRecipeNutritionV2UnitOfWork(eng) as u,
        ):
            legacy.setattr(
                owning, "matches_prepared_mr_decision", lambda *a, **kw: True
            )
            v = cat.append_trusted_version_in_scope(
                u, rid, spec.trusted_recipe_seed.version
            )
            nut.publish_prepared_in_scope(u, spec)
            u.commit()
        eng.dispose()
        with pytest.raises(RecipeNutritionV2UnavailableError):
            nut.prepared_canonical_nutrition(v.version.id)

    finally:
        eng.dispose()


def test_committed_concurrent_recipe_append_cannot_be_repaired_by_the_mineral_writer(
    database, subjects
):
    from threading import Event

    from sqlalchemy import event

    d = subjects["4.1"]
    spec = _direct_spec(d)
    eng = mr.create_sqlite_engine(database)
    cat = mr.create_food_recipe_catalogue_service(eng)
    rid = cat.get_by_code(d.original.recipe_code).id
    reserving = Event()

    def before_cursor(conn, cursor, stmt, params, context, executemany):
        if stmt.startswith("UPDATE food_recipes "):
            reserving.set()

    event.listen(eng, "before_cursor_execute", before_cursor)
    try:
        with ThreadPoolExecutor(1) as pool:
            with mr.SqlAlchemyRecipeNutritionV2UnitOfWork(eng) as other:
                partial = cat.append_trusted_version_in_scope(
                    other, rid, spec.trusted_recipe_seed.version
                )
                future = pool.submit(mr._publish, eng, d)
                assert reserving.wait(3)
                other.commit()
            with pytest.raises(RecipeNutritionV2ConflictError):
                future.result(timeout=5)
        with mr.SqlAlchemyRecipeNutritionV2UnitOfWork(eng) as u:
            assert u.prepared.get_authority(partial.version.id) is None
            assert len(u.versions.list_for_recipe(rid)) == 2
    finally:
        event.remove(eng, "before_cursor_execute", before_cursor)
        eng.dispose()
