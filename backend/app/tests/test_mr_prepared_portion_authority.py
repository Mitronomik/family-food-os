"""Admission, revocation and write-failure regressions for the MR v2 → v3 chain."""

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from threading import Barrier

import pytest
from app.db.config import DatabaseConfig
from app.domain import mr_prepared_mineral_policy as mineral_policy
from app.domain import mr_prepared_portion_policy as portion_policy
from app.domain.nutrient_vector_backfill_v1 import value_set_digest
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyPreparedRecipeNutritionRepository,
)
from app.seed import mr_prepared_minerals as minerals
from app.seed import mr_prepared_portions as portions
from app.services.food_recipes import FoodRecipeCatalogueService
from app.services.recipe_nutrition_v2 import (
    RecipeNutritionV2ConflictError,
    RecipeNutritionV2UnavailableError,
)
from app.tests import test_mr_prepared_minerals as legacy

# Each test gets a disposable copy of the real v1 batch, as in the #371 suite.
baseline = legacy.baseline
database = legacy.database
subjects = legacy.subjects


@pytest.fixture
def engine(database):
    engine = minerals.create_sqlite_engine(database)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def egg(subjects):
    return subjects["4.1"]


def _assert_unreadable(service, pin):
    for read in (
        service.prepared_canonical_nutrition,
        service.prepared_historical_canonical_nutrition,
        service.neutral_consumption_projection,
    ):
        with pytest.raises(RecipeNutritionV2UnavailableError):
            read(pin)


@pytest.mark.parametrize("policy", [mineral_policy, portion_policy])
def test_fresh_requires_both_active_decisions(
    database, engine, egg, monkeypatch, policy
):
    v2 = minerals._publish(engine, egg)
    before = legacy._rows(database)
    monkeypatch.setattr(policy, "ACTIVE_EDITIONS", frozenset())
    # Historical access to v2 survives, but cannot authorize a fresh successor.
    service = minerals.create_recipe_nutrition_v2_service(engine)
    assert (
        service.prepared_historical_canonical_nutrition(
            v2.version_id
        ).per_serving_amount("IRON")
        == 1
    )
    with pytest.raises(RecipeNutritionV2ConflictError):
        portions._publish(engine, egg)
    assert legacy._rows(database) == before


@pytest.mark.parametrize("policy", [mineral_policy, portion_policy])
def test_fresh_v3_uses_current_rights_when_one_archive_is_closed(
    database, engine, egg, monkeypatch, policy
):
    v2 = minerals._publish(engine, egg)
    monkeypatch.setattr(policy, "HISTORICAL_READABLE_EDITIONS", frozenset())
    nutrition = minerals.create_recipe_nutrition_v2_service(engine)
    assert (
        nutrition.prepared_canonical_nutrition(v2.version_id).per_serving_amount("IRON")
        == 1
    )
    v3 = portions._publish(engine, egg)
    assert v3.status == "FRESH"
    engine.dispose()
    assert nutrition.prepared_canonical_nutrition(v3.version_id).per_serving_amount(
        "FAT_TOTAL"
    ) == Decimal("4.6")
    before = legacy._rows(database)
    with pytest.raises(RecipeNutritionV2UnavailableError):
        nutrition.prepared_historical_canonical_nutrition(v3.version_id)
    with pytest.raises(RecipeNutritionV2ConflictError):
        nutrition.publish_prepared(portions.portion_spec(egg))
    with pytest.raises(RecipeNutritionV2ConflictError):
        portions._publish(engine, egg)
    assert legacy._rows(database) == before


@pytest.mark.parametrize("policy", [mineral_policy, portion_policy])
def test_active_revocation_preserves_permitted_history(
    database, engine, egg, monkeypatch, policy
):
    v2 = minerals._publish(engine, egg)
    v3 = portions._publish(engine, egg)
    spec = portions.portion_spec(egg)
    service = minerals.create_recipe_nutrition_v2_service(engine)
    before = legacy._rows(database)
    monkeypatch.setattr(policy, "ACTIVE_EDITIONS", frozenset())
    for read in (
        service.prepared_canonical_nutrition,
        service.neutral_consumption_projection,
    ):
        with pytest.raises(RecipeNutritionV2UnavailableError):
            read(v3.version_id)
    assert service.prepared_historical_canonical_nutrition(
        v3.version_id
    ).per_serving_amount("THIAMIN") == Decimal("0.03")
    assert service.publish_prepared(spec).disposition.value == "EXACT_REPLAY"
    assert portions._publish(engine, egg).version_id == v3.version_id
    if policy is portion_policy:
        prior = service.prepared_canonical_nutrition(v2.version_id)
        assert prior.per_serving_amount("IRON") == 1
        assert prior.per_serving_amount("FAT_TOTAL") is None
    else:
        with pytest.raises(RecipeNutritionV2UnavailableError):
            service.prepared_canonical_nutrition(v2.version_id)
    assert legacy._rows(database) == before


@pytest.mark.parametrize("policy", [mineral_policy, portion_policy])
def test_historical_revocation_is_independent(
    database, engine, egg, monkeypatch, policy
):
    v2 = minerals._publish(engine, egg)
    v3 = portions._publish(engine, egg)
    service = minerals.create_recipe_nutrition_v2_service(engine)
    before = legacy._rows(database)
    monkeypatch.setattr(policy, "HISTORICAL_READABLE_EDITIONS", frozenset())
    with pytest.raises(RecipeNutritionV2UnavailableError):
        service.prepared_historical_canonical_nutrition(v3.version_id)
    with pytest.raises(RecipeNutritionV2ConflictError):
        service.publish_prepared(portions.portion_spec(egg))
    # With neither active policy revoked the ordinary read remains distinct.
    assert service.prepared_canonical_nutrition(v3.version_id).per_serving_amount(
        "FAT_TOTAL"
    ) == Decimal("4.6")
    if policy is portion_policy:
        monkeypatch.setattr(portion_policy, "ACTIVE_EDITIONS", frozenset())
        receipt = minerals._publish(engine, egg)
        assert receipt.status == "EXACT_REPLAY" and receipt.version_id == v2.version_id
        assert set(receipt.admitted) == set(mineral_policy.CODES)
        prior = service.publish_prepared(legacy._direct_spec(egg))
        assert {v.nutrient_code for v in prior.values} == set(mineral_policy.CODES) | {
            "ENERGY_KCAL"
        }
    else:
        with pytest.raises(RecipeNutritionV2UnavailableError):
            service.prepared_historical_canonical_nutrition(v2.version_id)
    assert legacy._rows(database) == before


def test_independent_prepared_authority_survives_both_mr_revocations(
    engine, monkeypatch
):
    evidence = minerals.r1f._load_evidence()
    seeds = minerals.r1f._recipe_seeds(evidence)
    _, chicken = minerals.r1f._prepared_specs(evidence, seeds)
    assert chicken.source_name == "DIETETIC_RECIPES_1988"
    for policy in (mineral_policy, portion_policy):
        monkeypatch.setattr(policy, "ACTIVE_EDITIONS", frozenset())
        monkeypatch.setattr(policy, "HISTORICAL_READABLE_EDITIONS", frozenset())
    nutrition = minerals.create_recipe_nutrition_v2_service(engine)
    old = nutrition.publish_prepared(replace(chicken, recipe_version_number=1))
    assert old.disposition.value == "EXACT_REPLAY"
    for read in (
        nutrition.prepared_canonical_nutrition,
        nutrition.prepared_historical_canonical_nutrition,
    ):
        assert read(old.authority.recipe_version_id).per_serving_amount(
            "ENERGY_KCAL"
        ) == Decimal("167.7")


@pytest.mark.parametrize("version", [2, 3])
@pytest.mark.parametrize("code", ["FAT_TOTAL", "THIAMIN"])
def test_unmarked_mr_profiles_with_only_one_new_field(
    database, engine, egg, version, code
):
    catalogue = minerals.create_food_recipe_catalogue_service(engine)
    nutrition = minerals.create_recipe_nutrition_v2_service(engine)
    recipe = catalogue.get_by_code(egg.original.recipe_code)
    (original,) = catalogue.list_versions(recipe.id)
    if version == 3:
        minerals._publish(engine, egg)
    template = portions.portion_spec(egg)
    values = tuple(
        (k, v)
        for k, v in template.expected_available_amounts
        if k in {"ENERGY_KCAL", code}
    )
    wrong = replace(
        template,
        recipe_version_number=version,
        trusted_recipe_seed=replace(
            template.trusted_recipe_seed,
            version=replace(
                template.trusted_recipe_seed.version, change_note="Обычная версия"
            ),
        ),
        review_reference=egg.original.review_reference,
        expected_available_amounts=values,
        expected_unknown_codes=tuple(
            k for k in minerals.NUTRIENT_CODES if k not in dict(values)
        ),
    )
    before = legacy._rows(database)
    with minerals.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as scope:
        candidate = catalogue.append_trusted_version_in_scope(
            scope, recipe.id, wrong.trusted_recipe_seed.version
        )
        assert candidate.version.version_number == version
        with pytest.raises(RecipeNutritionV2ConflictError):
            nutrition.publish_prepared_in_scope(scope, wrong)
    assert legacy._rows(database) == before

    # Model a legacy copy which already contains the unqualified profile with
    # a matching row count, digest and unmarked source provenance.
    with minerals.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as scope:
        candidate = catalogue.append_trusted_version_in_scope(
            scope, recipe.id, wrong.trusted_recipe_seed.version
        )
        vid = candidate.version.id
        source = scope.prepared.get_authority(original.id)
        (energy,) = scope.prepared.list_values(original.id)
        rows = tuple(
            replace(energy, recipe_version_id=vid, nutrient_code=k, amount=v)
            for k, v in values
        )
        seal = value_set_digest(
            tuple(
                {
                    "nutrient_code": r.nutrient_code,
                    "amount": r.amount,
                    "provenance_json": r.provenance_json,
                }
                for r in rows
            )
        )
        scope.prepared.add_values(rows)
        scope.prepared.add_authority(
            replace(
                source, recipe_version_id=vid, value_count=len(rows), value_sha256=seal
            )
        )
        scope.commit()
    engine.dispose()
    before = legacy._rows(database)
    _assert_unreadable(nutrition, vid)
    with pytest.raises(RecipeNutritionV2ConflictError):
        nutrition.publish_prepared(wrong)
    assert legacy._rows(database) == before


@pytest.mark.parametrize("kind", ["orphan", "newer_head", "foreign_v3"])
def test_fresh_does_not_attach_to_unexpected_heads(database, engine, egg, kind):
    minerals._publish(engine, egg)
    catalogue = minerals.create_food_recipe_catalogue_service(engine)
    service = minerals.create_recipe_nutrition_v2_service(engine)
    recipe_id = catalogue.get_by_code(egg.original.recipe_code).id
    spec = portions.portion_spec(egg)
    seed = spec.trusted_recipe_seed.version
    if kind == "newer_head":
        before = legacy._rows(database)
        with minerals.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as scope:
            catalogue.append_trusted_version_in_scope(scope, recipe_id, seed)
            head = catalogue.append_trusted_version_in_scope(
                scope, recipe_id, replace(seed, change_note="Поздняя версия")
            )
            assert head.version.version_number == 4
            with pytest.raises(RecipeNutritionV2ConflictError):
                service.publish_prepared_in_scope(scope, spec)
    else:
        if kind == "foreign_v3":
            seed = replace(seed, change_note="Иное решение")
        catalogue.append_trusted_version(recipe_id, seed)
        before = legacy._rows(database)
        with pytest.raises(RecipeNutritionV2ConflictError):
            portions._publish(engine, egg)
        with pytest.raises(RecipeNutritionV2ConflictError):
            service.publish_prepared(spec)
        # A foreign or unfinished v3 is not a validated successor for v2 replay.
        with pytest.raises(RecipeNutritionV2ConflictError):
            minerals._publish(engine, egg)
    assert legacy._rows(database) == before


@pytest.mark.parametrize(
    "target,method",
    [
        (FoodRecipeCatalogueService, "append_trusted_version_in_scope"),
        (SqlAlchemyPreparedRecipeNutritionRepository, "add_values"),
        (SqlAlchemyPreparedRecipeNutritionRepository, "add_authority"),
        (minerals.SqlAlchemyRecipeNutritionV2UnitOfWork, "commit"),
    ],
)
def test_failure_rolls_back_this_recipe(
    database, engine, egg, monkeypatch, target, method
):
    minerals._publish(engine, egg)
    before = legacy._rows(database)
    original = getattr(target, method)

    def fail(self, *args, **kwargs):
        if method != "commit":
            original(self, *args, **kwargs)
        raise RuntimeError("injected v3 failure")

    with monkeypatch.context() as m:
        m.setattr(target, method, fail)
        with pytest.raises(RuntimeError, match="injected v3 failure"):
            portions._publish(engine, egg)
    assert legacy._rows(database) == before
    assert portions._publish(engine, egg).status == "FRESH"


def test_concurrent_publication_returns_one_pinned_v3(engine, egg):
    minerals._publish(engine, egg)
    start = Barrier(2)

    def publish():
        start.wait(timeout=10)
        return portions._publish(engine, egg)

    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = [
            f.result(timeout=20) for f in [pool.submit(publish), pool.submit(publish)]
        ]
    assert {a.status, b.status} == {"FRESH", "EXACT_REPLAY"}
    assert a.version_id == b.version_id
    catalogue = minerals.create_food_recipe_catalogue_service(engine)
    recipe = catalogue.get_by_code(egg.original.recipe_code)
    assert [v.version_number for v in catalogue.list_versions(recipe.id)] == [1, 2, 3]


def _restore_with_wrong_value(database, target_path, version_id, code, damage):
    """Build a corrupted *new* test image; leave the original and its guards intact."""
    params = (version_id.hex, code)
    with (
        sqlite3.connect(database.path.as_uri() + "?mode=ro", uri=True) as src,
        sqlite3.connect(target_path) as dst,
    ):
        # Install the schema's triggers after loading the simulated historical data,
        # as in an ordinary SQLite dump/restore. They are present on every cold read.
        triggers = []
        for statement in src.iterdump():
            if statement.startswith("CREATE TRIGGER"):
                triggers.append(statement)
            elif statement != "COMMIT;":
                dst.execute(statement)
        amount, provenance = dst.execute(
            "SELECT amount, provenance_json FROM recipe_prepared_nutrient_values "
            "WHERE recipe_version_id=? AND nutrient_code=?",
            params,
        ).fetchone()
        if damage == "amount":
            amount = str(Decimal(amount) + 1)
        else:
            record = json.loads(provenance)
            record["source_locator"] = "urn:fixture:another-source-row"
            provenance = json.dumps(
                record, sort_keys=True, ensure_ascii=False, separators=(",", ":")
            )
        assert (
            dst.execute(
                "UPDATE recipe_prepared_nutrient_values SET amount=?, provenance_json=? "
                "WHERE recipe_version_id=? AND nutrient_code=?",
                (amount, provenance, *params),
            ).rowcount
            == 1
        )
        rows = [
            {"nutrient_code": n, "amount": Decimal(a), "provenance_json": p}
            for n, a, p in dst.execute(
                "SELECT nutrient_code, amount, provenance_json FROM recipe_prepared_nutrient_values "
                "WHERE recipe_version_id=?",
                (version_id.hex,),
            )
        ]
        seal = value_set_digest(rows)
        old_seal, count = dst.execute(
            "SELECT value_sha256, value_count FROM recipe_prepared_nutrition_authorities "
            "WHERE recipe_version_id=?",
            (version_id.hex,),
        ).fetchone()
        assert old_seal != seal and len(rows) == count
        assert (
            dst.execute(
                "UPDATE recipe_prepared_nutrition_authorities SET value_sha256=? WHERE recipe_version_id=?",
                (seal, version_id.hex),
            ).rowcount
            == 1
        )
        for statement in triggers:
            dst.execute(statement)
        assert not dst.execute("PRAGMA foreign_key_check").fetchall()
    return DatabaseConfig(path=target_path)


@pytest.mark.parametrize(
    "version,code,damage",
    [
        (3, "FAT_TOTAL", "amount"),
        (3, "THIAMIN", "locator"),
        (3, "ENERGY_KCAL", "locator"),
        (3, "IRON", "amount"),
        (2, "IRON", "locator"),
        (2, "ENERGY_KCAL", "amount"),
    ],
)
def test_cold_untrusted_restore_rechecks_parent_and_rows(
    database, engine, egg, tmp_path, version, code, damage
):
    v2 = minerals._publish(engine, egg)
    v3 = portions._publish(engine, egg)
    current = minerals.create_recipe_nutrition_v2_service(engine)
    assert current.prepared_canonical_nutrition(v3.version_id).per_serving_amount(
        "THIAMIN"
    ) == Decimal("0.03")
    engine.dispose()
    damaged = _restore_with_wrong_value(
        database,
        tmp_path / "untrusted.sqlite",
        v2.version_id if version == 2 else v3.version_id,
        code,
        damage,
    )
    cold = minerals.create_sqlite_engine(damaged)
    try:
        # A plain storage digest and row-count check cannot detect this damage.
        target = v2.version_id if version == 2 else v3.version_id
        with minerals.SqlAlchemyRecipeNutritionV2UnitOfWork(cold) as u:
            values = u.prepared.list_values(target)
            authority = u.prepared.get_authority(target)
            assert authority.value_sha256 == value_set_digest(
                tuple(
                    {
                        "nutrient_code": v.nutrient_code,
                        "amount": v.amount,
                        "provenance_json": v.provenance_json,
                    }
                    for v in values
                )
            )
            assert authority.value_count == len(values)
        svc = minerals.create_recipe_nutrition_v2_service(cold)
        before = legacy._rows(damaged)
        _assert_unreadable(svc, v3.version_id)
        with pytest.raises(RecipeNutritionV2ConflictError):
            svc.publish_prepared(portions.portion_spec(egg))
        # The legacy receipt is not a way to accept a forged child as the head.
        with pytest.raises(RecipeNutritionV2ConflictError):
            minerals._publish(cold, egg)
        assert legacy._rows(damaged) == before
    finally:
        cold.dispose()


def test_competing_authority_on_v1_blocks_both_successors(database, engine, subjects):
    soup = subjects["1.2а"]
    v2 = minerals._publish(engine, soup)
    v3 = portions._publish(engine, soup)
    neighbor = subjects["4.1"]
    minerals._publish(engine, neighbor)
    unaffected = portions._publish(engine, neighbor)

    catalogue = minerals.create_food_recipe_catalogue_service(engine)
    v1 = catalogue.get_version(v2.version_id).created_from_version_id
    with sqlite3.connect(database.path) as db:
        db.execute("PRAGMA foreign_keys = ON")
        # Model a pre-existing, FK-valid input binding alongside the prepared authority.
        ingredient, composition = db.execute(
            "SELECT i.id, c.id FROM food_recipe_ingredients i JOIN food_composition_versions c "
            "ON c.food_ingredient_id = i.food_ingredient_id WHERE i.recipe_version_id = ? "
            "ORDER BY i.position, c.version LIMIT 1",
            (v1.hex,),
        ).fetchone()
        db.execute(
            "INSERT INTO recipe_ingredient_composition_bindings "
            "(recipe_ingredient_id, composition_version_id, registry_version, nutrient_set_version, "
            "composition_calculation_version, recipe_calculation_version, created_at) "
            "VALUES (?, ?, 'RU_NUTRIENT_REGISTRY_V2', 'RECIPE_V2_NUTRIENT_SET_V1', "
            "'FOOD_COMPOSITION_APPLICABILITY_V2', 'RECIPE_COMPOSITION_NUTRITION_V1', "
            "'2026-12-10 00:00:00.000000')",
            (ingredient, composition),
        )
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    before = legacy._rows(database)
    service = minerals.create_recipe_nutrition_v2_service(engine)
    for pin in (v1, v2.version_id, v3.version_id):
        _assert_unreadable(service, pin)
    for spec in (minerals.mineral_spec(soup), portions.portion_spec(soup)):
        with pytest.raises(RecipeNutritionV2ConflictError):
            service.publish_prepared(spec)
    with pytest.raises(RecipeNutritionV2ConflictError):
        portions._publish(engine, soup)
    assert service.prepared_canonical_nutrition(
        unaffected.version_id
    ).per_serving_amount("THIAMIN") == Decimal("0.03")
    assert before == legacy._rows(database)
