"""V2 exact candidate replay tests. Test-only policy pins are never runtime approval."""

import copy
import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from app.persistence.sqlalchemy_core.food_recipe_uow import (
    reserve_recipe_catalogue_write,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyPreparedRecipeNutritionRepository,
    SqlAlchemyRecipeNutritionV2ReadScope,
    _StagedRecipes,
    _StagedRecipeVersions,
)
from app.seed import school2022_corpus_prepared as publisher
from app.services import school2022_corpus_prepared as policy
from app.services.food_recipes import _fixture_persisted_seed
from app.services.mr_prepared_mineral_decisions import (
    seed_digest,
    source_metadata_digest,
)
from app.services.prepared_recipe_activation import (
    PreparedRecipeActivationError,
    activate_prepared_recipe,
)
from app.services.recipe_nutrition_v2 import (
    RecipeNutritionV2ConflictError,
    RecipeNutritionV2UnavailableError,
    ReviewedRecipeIngredientBindingSpec,
)
from app.tests import test_school2022_prepared_publication as v1_batch
from app.tests.test_mr_prepared_minerals import _rows
from app.tests.test_mr_prepared_portion_authority import _restore_with_wrong_value

baseline = v1_batch.baseline
database = v1_batch.database
CANDIDATE = policy.PACKAGE + "revision-2026-12-11.json"
RICE = "SCHOOL2022_54_6G_BOILED_RICE"
POTATO = "SCHOOL2022_54_11G_MASHED_POTATO"


@pytest.fixture
def engine(database):
    engine = publisher.create_sqlite_engine(database)
    try:
        yield engine
    finally:
        engine.dispose()


def install_test_pin(monkeypatch, tmp_path, obj=None):
    """Only tests can explicitly inject a pin; never a production config option."""
    manifest = (
        json.loads((policy.ROOT / CANDIDATE).read_bytes())
        if obj is None
        else copy.deepcopy(obj)
    )
    # Exercise the approved boundary only under test-local pins.
    manifest["review_state"] = "REVIEWED_EXACT_MANIFEST"
    for record in manifest["records"]:
        record["source_review"] = "REVIEWED_EXACT_SOURCE_AND_SEED"
        for ingredient in record["ingredients"]:
            ingredient["form_review"] = "REVIEWED_EXACT_FORM"
    raw = json.dumps(manifest, ensure_ascii=False, sort_keys=True).encode()
    path = policy.PACKAGE + f"revision-{manifest['revision']}.json"
    out = tmp_path / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    pin = policy.ManifestPin(
        path,
        manifest["revision"],
        hashlib.sha256(raw).hexdigest(),
        "TEST_ONLY_NO_PRODUCTION_REVIEW",
        tuple(
            (r["canonical_code"], r["version_number"], r["source_recipe_id"])
            for r in manifest["records"]
        ),
    )
    monkeypatch.setattr(policy, "ROOT", tmp_path)
    monkeypatch.setattr(policy, "APPROVED_MANIFESTS", (pin,))
    monkeypatch.setattr(policy, "ACTIVE_PINS", frozenset({pin.key}))
    monkeypatch.setattr(policy, "HISTORICAL_PINS", frozenset({pin.key}))
    return pin, manifest


@pytest.fixture
def admitted(monkeypatch, tmp_path):
    return install_test_pin(monkeypatch, tmp_path)


@pytest.fixture
def empty_policy(monkeypatch):
    """Test-local absence of authority, independent of live production pins."""
    monkeypatch.setattr(policy, "APPROVED_MANIFESTS", ())
    monkeypatch.setattr(policy, "ACTIVE_PINS", frozenset())
    monkeypatch.setattr(policy, "HISTORICAL_PINS", frozenset())


def test_no_production_pin_or_write(database, engine, empty_policy):
    assert not policy.APPROVED_MANIFESTS
    assert not policy.ACTIVE_PINS
    assert not policy.HISTORICAL_PINS
    before = _rows(database)
    assert publisher.publish_corpus(database) == ()
    for code in (RICE, POTATO):
        with pytest.raises(RecipeNutritionV2ConflictError):
            publisher.publish_one(engine, code, 1)
    assert _rows(database) == before


def _assert_root_publication_delta(before, after, roots):
    """Only the six expected tables may gain rows; preserve every old row."""
    assert before.keys() == after.keys()
    assert all(before[name] <= after[name] for name in before)
    expected_deltas = {
        "food_recipes": len(roots),
        "food_recipe_versions": len(roots),
        "food_recipe_ingredients": sum(len(row["ingredients"]) for row in roots),
        "food_recipe_steps": sum(len(row["steps"]) for row in roots),
        "recipe_prepared_nutrition_authorities": len(roots),
        "recipe_prepared_nutrient_values": sum(len(row["fields"]) for row in roots),
    }
    changed = {name for name in before if before[name] != after[name]}
    assert changed == expected_deltas.keys()
    for name, count in expected_deltas.items():
        assert after[name].total() - before[name].total() == count


def test_production_policy_publishes_and_replays_approved_roots(database):
    """Exercise real reviewed pins on disposable DC4, never TEST_ONLY pins."""
    entries = policy.approved_entries()
    keys = {pin.key for pin, _ in entries}
    assert policy.ACTIVE_PINS <= keys
    assert policy.HISTORICAL_PINS <= keys
    assert all(
        "TEST_ONLY" not in pin.independent_review_reference for pin, _ in entries
    )
    before = _rows(database)
    if not entries:
        assert publisher.publish_corpus(database) == ()
        assert _rows(database) == before
        pytest.skip("NO_ADMITTED_MANIFEST: ordinary V2 publication NOT_RUN")

    # The first publication is an inactive root. Test all such roots for
    # which both current use and historical replay are actually authorized.
    # A successor or revoked entry has different prerequisites/permissions.
    roots = [
        row
        for pin, row in entries
        if row["kind"] == "NEW_INACTIVE_ROOT"
        and pin.key in policy.ACTIVE_PINS
        and pin.key in policy.HISTORICAL_PINS
    ]
    if not roots:
        pytest.skip("No reviewed root with current and historical permissions")
    roots.sort(key=lambda row: (row["canonical_code"], row["version_number"]))

    def publish(engine):
        # Use the normal corpus operator for the first admitted root batch.
        # If later policy contains successors/revocations, exercise these
        # independent roots through the same ordinary per-record writer.
        if len(roots) == len(entries):
            return publisher.publish_corpus(database)
        return tuple(
            publisher.publish_one(engine, row["canonical_code"], row["version_number"])
            for row in roots
        )

    initial = publisher.create_sqlite_engine(database)
    try:
        fresh = publish(initial)
    finally:
        initial.dispose()

    expected_keys = [(row["canonical_code"], row["version_number"]) for row in roots]
    assert [(r.recipe_code, r.version_number) for r in fresh] == expected_keys
    assert all(r.status == "FRESH" and r.version_id is not None for r in fresh)
    assert len({r.version_id for r in fresh}) == len(roots)
    after = _rows(database)
    _assert_root_publication_delta(before, after, roots)

    cold = publisher.create_sqlite_engine(database)
    try:
        service = publisher.create_recipe_nutrition_v2_service(cold)
        catalogue = publisher.create_food_recipe_catalogue_service(cold)
        # No unreviewed rice root may accompany the independent potato batch.
        if RICE not in {row["canonical_code"] for _, row in entries}:
            with SqlAlchemyRecipeNutritionV2ReadScope(cold) as scope:
                assert scope.recipes.get_by_code(RICE) is None
        for row, receipt in zip(roots, fresh, strict=True):
            assert set(receipt.available_fields) == set(row["fields"])
            recipe = catalogue.get_by_code(receipt.recipe_code)
            assert recipe is not None and not recipe.is_active
            detail = catalogue.get_latest_verified(recipe.id)
            assert detail.version.id == receipt.version_id
            assert detail.version.version_number == row["version_number"]
            assert detail.version.source_output_g == Decimal(row["source_output_g"])
            for reader in (
                service.prepared_canonical_nutrition,
                service.prepared_historical_canonical_nutrition,
            ):
                canonical = reader(receipt.version_id)
                for code, field in row["fields"].items():
                    assert canonical.per_serving_amount(code) == Decimal(
                        field["amount"]
                    )
                for code in row["unknown"]:
                    assert canonical.per_serving_amount(code) is None
            assert service.neutral_consumption_projection(
                receipt.version_id
            ).exact_energy_ready
        replay = publish(cold)
        assert [r.status for r in replay] == ["EXACT_REPLAY"] * len(fresh)
        assert [(r.recipe_code, r.version_number) for r in replay] == expected_keys
        assert [r.version_id for r in replay] == [r.version_id for r in fresh]
        assert [r.available_fields for r in replay] == [
            r.available_fields for r in fresh
        ]
        for receipt in replay:
            assert not catalogue.get_by_code(receipt.recipe_code).is_active
        assert _rows(database) == after
    finally:
        cold.dispose()

    print(
        json.dumps(
            {
                "scope": "ORDINARY_PRODUCTION_POLICY_DISPOSABLE_DC4",
                "fresh": len(fresh),
                "exact_replay": len(replay),
                "available_fields": sum(len(r.available_fields) for r in fresh),
                "activated": 0,
            },
            sort_keys=True,
        )
    )


def test_candidate_identity_receipt(database, engine):
    """Read the actual six code owners from the disposable accepted DC4 seed."""
    before = _rows(database)
    candidate = json.loads((policy.ROOT / CANDIDATE).read_bytes())
    expected = {}
    for record in candidate["records"]:
        for ingredient in record["ingredients"]:
            code = ingredient["food_code"]
            binding = ingredient["identity_binding"]
            assert ingredient["form_review"].startswith("PROPOSED_")
            assert expected.setdefault(code, binding) == binding
    assert len(expected) == 6
    receipt = []
    with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
        for code, binding in sorted(expected.items()):
            food = scope.food_ingredients.get_by_code(code)
            assert food is not None and food.is_active
            assert scope.food_ingredients.get(food.id) == food
            actual = policy.food_identity_snapshot(food)
            assert actual == binding["expected"]
            assert policy.food_identity_sha256(actual) == binding["identity_sha256"]
            receipt.append(
                {
                    "canonical_code": code,
                    "target_uuid": str(food.id),
                    "identity_sha256": policy.food_identity_sha256(actual),
                    "creation_git_blob": binding["creation_git_blob"],
                }
            )
    assert len({row["target_uuid"] for row in receipt}) == 6
    assert _rows(database) == before
    print(
        json.dumps(
            {
                "scope": "DISPOSABLE_DC4_IDENTITY_READBACK",
                "review": "CANDIDATE_ONLY_NO_PRODUCTION_AUTHORITY",
                "identities": receipt,
                "writes": 0,
            },
            sort_keys=True,
        )
    )


def test_next_candidate_group_identity_and_lineage_receipt(database, engine):
    """Read candidate target identities/lineage, never confer authority or write."""
    before = _rows(database)
    paths = (
        "revision-2026-12-12-cabbage-candidate-r1.json",
        "revision-2026-12-12-simple-sides-candidate-r1.json",
    )
    candidates = []
    candidate_state = "CANDIDATE_ONLY_NO_ACTIVE_OR_HISTORICAL_PERMISSION"
    for path in paths:
        obj = json.loads((policy.ROOT / policy.PACKAGE / path).read_bytes())
        assert obj["review_state"] == candidate_state
        candidates.extend(obj["records"])
    assert len(candidates) == 3
    receipt = []
    with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
        versions = [
            version
            for recipe in scope.recipes.list_all()
            for version in scope.versions.list_for_recipe(recipe.id)
        ]
        for row in candidates:
            identities = []
            for ingredient in row["ingredients"]:
                assert ingredient["form_review"].startswith("PROPOSED_")
                binding = ingredient["identity_binding"]
                code = ingredient["food_code"]
                food = scope.food_ingredients.get_by_code(code)
                assert food is not None and food.is_active
                assert scope.food_ingredients.get(food.id) == food
                actual = policy.food_identity_snapshot(food)
                assert actual == binding["expected"]
                assert policy.food_identity_sha256(actual) == binding["identity_sha256"]
                identities.append(
                    {
                        "canonical_code": code,
                        "target_uuid": str(food.id),
                        "identity_sha256": binding["identity_sha256"],
                    }
                )
            assert len({i["target_uuid"] for i in identities}) == len(identities)
            assert scope.recipes.get_by_code(row["canonical_code"]) is None
            assert not any(
                version.source_name == row["source_name"]
                and version.source_recipe_id == row["source_recipe_id"]
                and version.source_document_sha256 == policy.EDITION
                for version in versions
            )
            receipt.append(
                {
                    "recipe_code": row["canonical_code"],
                    "source_recipe_id": row["source_recipe_id"],
                    "existing_source_versions": 0,
                    "identities": identities,
                }
            )
    assert _rows(database) == before
    print(
        json.dumps(
            {
                "scope": "NEXT_CANDIDATE_GROUP_DC4_READBACK",
                "review": "CANDIDATE_ONLY_NO_PRODUCTION_AUTHORITY",
                "records": receipt,
                "writes": 0,
            },
            sort_keys=True,
        )
    )


@pytest.mark.parametrize(
    "damage",
    ["candidate", "source", "proposed", "missing", "wrong_code", "wrong_digest"],
)
def test_unreviewed_or_invalid_identity_binding_rejected(admitted, damage):
    pin, obj = admitted
    record = obj["records"][0]
    ingredient = record["ingredients"][0]
    if damage == "candidate":
        obj["review_state"] = "CANDIDATE_ONLY_NO_ACTIVE_OR_HISTORICAL_PERMISSION"
    elif damage == "source":
        record["source_review"] = "PENDING"
    elif damage == "proposed":
        ingredient["form_review"] = "PROPOSED_REUSE_PRIOR_SCHOOL2022_EXACT_FORM"
    elif damage == "missing":
        ingredient.pop("identity_binding")
    elif damage == "wrong_code":
        ingredient["identity_binding"]["expected"]["canonical_code"] = "WATER"
    else:
        ingredient["identity_binding"]["identity_sha256"] = "0" * 64
    raw = json.dumps(obj, ensure_ascii=False).encode()
    with pytest.raises(ValueError):
        policy._load(raw, replace(pin, sha256=hashlib.sha256(raw).hexdigest()))


def _change_rice_identity(database):
    # Adversarial mutation only in a disposable test catalogue.
    with sqlite3.connect(database.path) as connection:
        connection.execute(
            "UPDATE food_ingredients SET category_code = ? WHERE canonical_code = ?",
            ("dairy", "RICE_GROATS"),
        )


def test_fresh_rejects_changed_identity_without_partial_write(
    database, engine, admitted
):
    _change_rice_identity(database)
    before = _rows(database)
    with pytest.raises(RecipeNutritionV2ConflictError, match="School2022 V2"):
        publisher.publish_one(engine, RICE, 1)
    assert _rows(database) == before
    assert publisher.publish_one(engine, POTATO, 1).status == "FRESH"


def _rebind_rice_row(connection, version_id):
    return connection.execute(
        """UPDATE food_recipe_ingredients
           SET food_ingredient_id = (
               SELECT id FROM food_ingredients WHERE canonical_code = 'WATER'
           )
           WHERE position = 1 AND recipe_version_id = ?""",
        (version_id.hex,),
    ).rowcount


def _restore_with_wrong_ingredient(database, target_path, version_id):
    """Corrupt a new test image during restore; reinstall every original trigger."""
    with (
        sqlite3.connect(database.path.as_uri() + "?mode=ro", uri=True) as src,
        sqlite3.connect(target_path) as dst,
    ):
        triggers = []
        for statement in src.iterdump():
            if statement.startswith("CREATE TRIGGER"):
                triggers.append(statement)
            elif statement != "COMMIT;":
                dst.execute(statement)
        assert _rebind_rice_row(dst, version_id) == 1
        for statement in triggers:
            dst.execute(statement)
        assert not dst.execute("PRAGMA foreign_key_check").fetchall()
        source_triggers = src.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='trigger' ORDER BY name"
        ).fetchall()
        restored_triggers = dst.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='trigger' ORDER BY name"
        ).fetchall()
        assert restored_triggers == source_triggers
    return replace(database, path=target_path)


@pytest.mark.parametrize("damage", ["identity", "rebind"])
def test_cold_read_and_replay_reject_changed_ingredient(
    database, engine, admitted, damage, tmp_path
):
    receipt = publisher.publish_one(engine, RICE, 1)
    if damage == "identity":
        _change_rice_identity(database)
        restored = database
        original_rows = None
    else:
        original_rows = _rows(database)
        # Ordinary writes cannot rebind immutable ingredient rows.
        with (
            sqlite3.connect(database.path) as connection,
            pytest.raises(sqlite3.IntegrityError, match="immutable"),
        ):
            _rebind_rice_row(connection, receipt.version_id)
        assert _rows(database) == original_rows
        restored = _restore_with_wrong_ingredient(
            database, tmp_path / "rebound.sqlite", receipt.version_id
        )
    before = _rows(restored)
    cold = publisher.create_sqlite_engine(restored)
    try:
        service = publisher.create_recipe_nutrition_v2_service(cold)
        for reader in (
            service.prepared_canonical_nutrition,
            service.prepared_historical_canonical_nutrition,
            service.neutral_consumption_projection,
        ):
            with pytest.raises(RecipeNutritionV2UnavailableError):
                reader(receipt.version_id)
        with pytest.raises(RecipeNutritionV2ConflictError):
            publisher.publish_one(cold, RICE, 1)
        assert _rows(restored) == before
        if original_rows is not None:
            assert _rows(database) == original_rows
    finally:
        cold.dispose()


def test_potato_candidate_can_be_qualified_independently(
    database, engine, monkeypatch, tmp_path, empty_policy
):
    """Separate candidate unit: no rice authority or implicit activation."""
    full = json.loads((policy.ROOT / CANDIDATE).read_bytes())
    raw = (
        policy.ROOT / policy.PACKAGE / "revision-2026-12-11-potato-only.json"
    ).read_bytes()
    candidate = json.loads(raw)
    assert candidate["review_state"] == full["review_state"]
    assert (
        candidate["review_state"] == "CANDIDATE_ONLY_NO_ACTIVE_OR_HISTORICAL_PERMISSION"
    )
    original = next(row for row in full["records"] if row["canonical_code"] == POTATO)
    assert candidate["records"] == [
        {
            **original,
            "review_reference": (
                policy.PACKAGE
                + "revision-2026-12-11-potato-only.json#"
                + POTATO
                + ".v1"
            ),
        }
    ]
    assert not policy.APPROVED_MANIFESTS
    before = _rows(database)
    assert publisher.publish_corpus(database) == ()
    assert _rows(database) == before

    # A simulated independent acceptance, never a production policy change.
    install_test_pin(monkeypatch, tmp_path, candidate)
    result = publisher.publish_corpus(database)
    assert len(result) == 1
    receipt = result[0]
    assert receipt.recipe_code == POTATO and receipt.status == "FRESH"
    assert len(receipt.available_fields) == 12
    with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
        assert scope.recipes.get_by_code(RICE) is None
        assert not scope.recipes.get_by_code(POTATO).is_active
    service = publisher.create_recipe_nutrition_v2_service(engine)
    canonical = service.prepared_canonical_nutrition(receipt.version_id)
    assert canonical.per_serving_amount("ENERGY_KCAL") == Decimal("139.4")
    assert canonical.per_serving_amount("FAT_TOTAL") == Decimal("5.2")
    assert canonical.per_serving_amount("PROTEIN") is None
    after = _rows(database)
    _assert_root_publication_delta(before, after, candidate["records"])
    replay = publisher.publish_corpus(database)
    assert len(replay) == 1
    assert replay[0].status == "EXACT_REPLAY"
    assert replay[0].version_id == receipt.version_id
    assert _rows(database) == after


def test_two_real_source_candidates_fresh_cold_replay_and_unknown(
    database, engine, admitted
):
    before = _rows(database)
    result = publisher.publish_corpus(database)
    assert {r.recipe_code for r in result} == {RICE, POTATO}
    assert [r.status for r in result] == ["FRESH", "FRESH"]
    assert sum(len(r.available_fields) for r in result) == 24
    after = _rows(database)
    assert all(before[k] <= after[k] for k in before)
    assert after["food_recipes"].total() - before["food_recipes"].total() == 2
    assert (
        after["food_recipe_versions"].total() - before["food_recipe_versions"].total()
        == 2
    )
    assert (
        after["recipe_prepared_nutrient_values"].total()
        - before["recipe_prepared_nutrient_values"].total()
    ) == 24
    cold = publisher.create_sqlite_engine(database)
    try:
        service = publisher.create_recipe_nutrition_v2_service(cold)
        catalogue = publisher.create_food_recipe_catalogue_service(cold)
        by_code = {r.recipe_code: r.version_id for r in result}
        for code, energy, fat in ((RICE, "203.5", "4.8"), (POTATO, "139.4", "5.2")):
            recipe = catalogue.get_by_code(code)
            assert not recipe.is_active
            detail = catalogue.get_latest_verified(recipe.id)
            assert detail.version.id == by_code[code]
            assert detail.version.source_output_g == Decimal(150)
            canonical = service.prepared_canonical_nutrition(by_code[code])
            assert canonical.per_serving_amount("ENERGY_KCAL") == Decimal(energy)
            assert canonical.per_serving_amount("FAT_TOTAL") == Decimal(fat)
            assert canonical.per_serving_amount("PROTEIN") is None
            assert canonical.per_serving_amount("CARBOHYDRATE_BY_DIFFERENCE") is None
            assert service.neutral_consumption_projection(
                by_code[code]
            ).exact_energy_ready
        replay = publisher.publish_corpus(database)
        assert [r.status for r in replay] == ["EXACT_REPLAY", "EXACT_REPLAY"]
        assert [r.version_id for r in replay] == [r.version_id for r in result]
        assert _rows(database) == after
    finally:
        cold.dispose()


def test_reject_manifest_with_own_hash_and_tampered_row(admitted):
    pin, data = admitted
    data["records"][0]["fields"]["ENERGY_KCAL"]["amount"] = "999"
    data["records"][0]["fields"]["ENERGY_KCAL"]["lexeme"] = "999"
    data["sha256"] = hashlib.sha256(b"self-declared").hexdigest()
    (policy.ROOT / pin.path).write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match="контрольная сумма"):
        policy.approved_entries()


def test_manifest_duplicate_key_rejected_even_under_test_pin(admitted):
    pin, _ = admitted
    raw = (
        (policy.ROOT / pin.path)
        .read_bytes()
        .replace(b'"schema":', b'"schema": "fake", "schema":', 1)
    )
    with pytest.raises(ValueError, match="Повторяющийся"):
        policy._load(raw, replace(pin, sha256=hashlib.sha256(raw).hexdigest()))


@pytest.mark.parametrize(
    "damage", ["field", "unit", "zero", "wrong_source", "unknown", "variant"]
)
def test_manifest_semantic_rejections(admitted, damage):
    pin, obj = admitted
    row = obj["records"][0]
    if damage == "field":
        row["fields"]["PROTEIN"] = row["fields"].pop("FAT_TOTAL")
        row["unknown"].pop("PROTEIN")
        row["unknown"]["FAT_TOTAL"] = "held"
    elif damage == "unit":
        row["fields"]["SELENIUM"]["unit"] = "mg"
    elif damage == "zero":
        row["fields"]["FAT_TOTAL"].update(lexeme="0", amount="0")
    elif damage == "wrong_source":
        row["source_version"] = "sha256:" + "a" * 64
    elif damage == "unknown":
        row["unknown"].pop("PROTEIN")
    else:
        row["source_variant_id"] = "wrong"
    raw = json.dumps(obj, ensure_ascii=False).encode()
    with pytest.raises(ValueError):
        policy._load(raw, replace(pin, sha256=hashlib.sha256(raw).hexdigest()))


def test_separately_committed_root_is_not_repaired(database, engine, admitted):
    _pin, row = publisher._entry(RICE, 1)
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    detail = catalogue.create_trusted(policy.seed_for(row))
    before = _rows(database)
    _assert_no_fallback(
        publisher.create_recipe_nutrition_v2_service(engine), detail.version.id
    )
    with pytest.raises(RecipeNutritionV2ConflictError, match="Неполная"):
        publisher.publish_one(engine, RICE, 1)
    with pytest.raises(RecipeNutritionV2ConflictError, match="School2022 V2"):
        publisher.create_recipe_nutrition_v2_service(engine).publish_prepared(
            policy.spec_for(row)
        )
    assert _rows(database) == before
    assert publisher.publish_one(engine, POTATO, 1).status == "FRESH"


def _assert_no_fallback(service, version_id):
    legacy = Mock(side_effect=AssertionError("Unexpected legacy fallback"))
    service._legacy_recipe_nutrition = legacy
    for reader in (
        service.prepared_canonical_nutrition,
        service.prepared_historical_canonical_nutrition,
        service.neutral_consumption_projection,
    ):
        with pytest.raises(RecipeNutritionV2UnavailableError):
            reader(version_id)
    for reader in (service.calculate, service.consumption_projection):
        with pytest.raises(RecipeNutritionV2UnavailableError, match="School2022 V2"):
            reader(version_id)
    legacy.assert_not_called()


@pytest.mark.parametrize("identity", ["marker", "code", "source"])
def test_incomplete_root_blocks_legacy_composition_and_bindings(
    database, engine, admitted, identity
):
    _, row = publisher._entry(RICE, 1)
    seed = policy.seed_for(row)
    if identity != "code":
        seed = replace(
            seed, canonical_code="TEST_OTHER", canonical_name="Тестовая карта"
        )
    seed = replace(
        seed,
        version=replace(
            seed.version,
            source_recipe_id=seed.version.source_recipe_id
            if identity == "source"
            else "test:other",
            change_note=seed.version.change_note if identity == "marker" else "Тест",
        ),
    )
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    detail = catalogue.create_trusted(seed)
    service = publisher.create_recipe_nutrition_v2_service(engine)
    before = _rows(database)
    _assert_no_fallback(service, detail.version.id)
    ingredient = seed.version.ingredients[0]
    binding = ReviewedRecipeIngredientBindingSpec(
        trusted_recipe_seed=seed,
        recipe_code=seed.canonical_code,
        source_name=seed.version.source_name,
        source_recipe_id=seed.version.source_recipe_id,
        source_version=seed.version.source_version,
        recipe_version_number=1,
        ingredient_position=1,
        food_ingredient_code=ingredient.food_ingredient_code,
        quantity=ingredient.quantity,
        unit=ingredient.unit,
        composition_version=1,
        composition_kind="ATOMIC",
        composition_input_state="INPUT",
        expected_available_amounts=(),
        expected_unknown_codes=tuple(policy.NUTRIENT_CODES),
    )
    with pytest.raises(RecipeNutritionV2ConflictError, match="School2022 V2"):
        service.publish_binding(binding)
    assert _rows(database) == before


def test_unmarked_successor_cannot_downgrade_to_generic_energy(
    database, engine, admitted, monkeypatch
):
    receipt = publisher.publish_one(engine, RICE, 1)
    _, row = publisher._entry(RICE, 1)
    seed = policy.seed_for(row)
    seed = replace(seed, version=replace(seed.version, change_note="Тест"))
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    successor = catalogue.append_trusted_version(
        catalogue.get_by_code(RICE).id, seed.version
    )
    assert successor.version.created_from_version_id == receipt.version_id
    assert successor.version.version_number == 2
    energy_only = replace(
        policy.spec_for(row),
        trusted_recipe_seed=seed,
        recipe_version_number=2,
        review_reference="TEST_ONLY_ENERGY_AUTHORITY",
        expected_available_amounts=(("ENERGY_KCAL", Decimal("203.5")),),
        expected_unknown_codes=tuple(
            k for k in policy.NUTRIENT_CODES if k != "ENERGY_KCAL"
        ),
    )
    service = publisher.create_recipe_nutrition_v2_service(engine)
    before = _rows(database)
    with pytest.raises(RecipeNutritionV2ConflictError, match="School2022 V2"):
        service.publish_prepared(energy_only)
    _assert_no_fallback(service, successor.version.id)
    assert _rows(database) == before

    # Simulate an existing, internally sealed receipt from before this guard.
    with monkeypatch.context() as patch:
        patch.setattr(policy, "APPROVED_MANIFESTS", ())
        service.publish_prepared(energy_only)
    before = _rows(database)
    cold = publisher.create_recipe_nutrition_v2_service(engine)
    _assert_no_fallback(cold, successor.version.id)
    with pytest.raises(RecipeNutritionV2ConflictError, match="School2022 V2"):
        cold.publish_prepared(energy_only)
    assert cold.prepared_historical_canonical_nutrition(
        receipt.version_id
    ).per_serving_amount("FAT_TOTAL") == Decimal("4.8")
    assert _rows(database) == before


def test_duplicate_source_and_orphan_identity_rejected(database, engine, admitted):
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    _, rice = publisher._entry(RICE, 1)
    catalogue.create_trusted(
        replace(
            policy.seed_for(rice),
            canonical_code="TEST_DUPLICATE",
            canonical_name="Дубликат",
        )
    )
    _, potato = publisher._entry(POTATO, 1)
    with publisher.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
        reserve_recipe_catalogue_write(uow)
        uow.recipes.add(
            catalogue._new_recipe(policy.seed_for(potato), catalogue._clock())
        )
        uow.commit()
    before = _rows(database)
    with pytest.raises(RecipeNutritionV2ConflictError, match="School2022 V2"):
        publisher.publish_one(engine, RICE, 1)
    with pytest.raises(RecipeNutritionV2ConflictError, match="Осиротевшая"):
        publisher.publish_one(engine, POTATO, 1)
    assert _rows(database) == before


@pytest.mark.parametrize(
    ("target", "method"),
    [
        (_StagedRecipes, "add"),
        (_StagedRecipeVersions, "add_detail"),
        (SqlAlchemyPreparedRecipeNutritionRepository, "add_authority"),
        (SqlAlchemyPreparedRecipeNutritionRepository, "add_values"),
        (publisher.SqlAlchemyRecipeNutritionV2UnitOfWork, "commit"),
    ],
)
def test_rollback_new_root_and_independent_neighbor(
    database, engine, admitted, monkeypatch, target, method
):
    before = _rows(database)
    original = getattr(target, method)
    with monkeypatch.context() as patch:

        def fail(*args):
            if method in ("add", "add_detail"):
                original(*args)
            raise RuntimeError(f"injected {method}")

        patch.setattr(target, method, fail)
        with pytest.raises(RuntimeError, match=f"injected {method}"):
            publisher.publish_one(engine, RICE, 1)
    assert _rows(database) == before
    assert publisher.publish_one(engine, POTATO, 1).status == "FRESH"


def test_activation_in_root_uow_rolls_back(database, engine, admitted):
    _pin, row = publisher._entry(RICE, 1)
    spec = policy.spec_for(row)
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    nutrition = publisher.create_recipe_nutrition_v2_service(engine)
    before = _rows(database)
    with (
        pytest.raises(publisher.RecipeNutritionV2PersistenceConflictError),
        publisher.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow,
    ):
        reserve_recipe_catalogue_write(uow)
        catalogue.reconcile_seed_in_scope(
            uow, (spec.trusted_recipe_seed,), strict_history=True
        )
        nutrition.publish_prepared_in_scope(uow, spec)
        recipe = uow.recipes.get_by_code(RICE)
        catalogue._activate_after_policy_check_in_scope(
            uow, recipe.id, now=recipe.created_at
        )
        uow.commit()
    assert _rows(database) == before


def test_active_initial_write_rejected(database, engine, admitted):
    _pin, row = publisher._entry(RICE, 1)
    spec = policy.spec_for(row)
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    before = _rows(database)
    with (
        pytest.raises(RecipeNutritionV2ConflictError, match="School2022 V2"),
        publisher.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow,
    ):
        reserve_recipe_catalogue_write(uow)
        catalogue.reconcile_seed_in_scope(
            uow,
            (replace(spec.trusted_recipe_seed, initial_is_active=True),),
            strict_history=True,
        )
        publisher.create_recipe_nutrition_v2_service(engine).publish_prepared_in_scope(
            uow, spec
        )
    assert _rows(database) == before


def test_concurrent_same_root(engine, admitted):
    barrier = Barrier(2)

    def publish():
        barrier.wait(timeout=15)
        return publisher.publish_one(engine, RICE, 1)

    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = [pool.submit(publish) for _ in range(2)]
        results = [a.result(), b.result()]
    assert {r.status for r in results} == {"FRESH", "EXACT_REPLAY"}
    assert results[0].version_id == results[1].version_id


@pytest.mark.parametrize("damage", ["amount", "provenance"])
def test_resealed_wrong_row_refused(database, engine, admitted, tmp_path, damage):
    receipt = publisher.publish_one(engine, RICE, 1)
    restored = _restore_with_wrong_value(
        database, tmp_path / "corrupt.sqlite", receipt.version_id, "POTASSIUM", damage
    )
    cold = publisher.create_sqlite_engine(restored)
    try:
        service = publisher.create_recipe_nutrition_v2_service(cold)
        for reader in (
            service.prepared_canonical_nutrition,
            service.prepared_historical_canonical_nutrition,
            service.neutral_consumption_projection,
        ):
            with pytest.raises(RecipeNutritionV2UnavailableError):
                reader(receipt.version_id)
        with pytest.raises(RecipeNutritionV2ConflictError):
            publisher.publish_one(cold, RICE, 1)
    finally:
        cold.dispose()


def test_current_and_history_permissions_are_independent(engine, admitted, monkeypatch):
    pin, _ = admitted
    receipt = publisher.publish_one(engine, RICE, 1)
    service = publisher.create_recipe_nutrition_v2_service(engine)
    monkeypatch.setattr(policy, "ACTIVE_PINS", frozenset())
    with pytest.raises(RecipeNutritionV2UnavailableError):
        service.prepared_canonical_nutrition(receipt.version_id)
    with pytest.raises(RecipeNutritionV2UnavailableError):
        service.neutral_consumption_projection(receipt.version_id)
    assert service.prepared_historical_canonical_nutrition(
        receipt.version_id
    ).per_serving_amount("ENERGY_KCAL") == Decimal("203.5")
    assert publisher.publish_one(engine, RICE, 1).status == "EXACT_REPLAY"
    with pytest.raises(RecipeNutritionV2ConflictError):
        publisher.publish_one(engine, POTATO, 1)
    monkeypatch.setattr(policy, "ACTIVE_PINS", frozenset({pin.key}))
    monkeypatch.setattr(policy, "HISTORICAL_PINS", frozenset())
    assert service.prepared_canonical_nutrition(receipt.version_id).per_serving_amount(
        "ENERGY_KCAL"
    ) == Decimal("203.5")
    with pytest.raises(RecipeNutritionV2UnavailableError):
        service.prepared_historical_canonical_nutrition(receipt.version_id)
    with pytest.raises(RecipeNutritionV2ConflictError):
        publisher.publish_one(engine, RICE, 1)


def test_no_activation_for_current_candidates(engine, admitted):
    publisher.publish_one(engine, RICE, 1)
    _pin, row = publisher._entry(RICE, 1)
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    with pytest.raises(RecipeNutritionV2ConflictError, match="Активация"):
        publisher.activate_one(engine, None, RICE, 1)
    with pytest.raises(PreparedRecipeActivationError, match="guarded activation"):
        activate_prepared_recipe(
            catalogue=catalogue,
            nutrition=publisher.create_recipe_nutrition_v2_service(engine),
            planner=None,
            spec=policy.spec_for(row),
        )
    assert not catalogue.get_by_code(RICE).is_active


def test_separate_activation_conflict_and_rollback_preserve_root(
    database, engine, monkeypatch, tmp_path
):
    obj = json.loads((policy.ROOT / CANDIDATE).read_bytes())
    row = next(r for r in obj["records"] if r["canonical_code"] == RICE)
    row.update(
        activation_status="REVIEWED_PASS", activation_review_reference="TEST_ONLY"
    )
    install_test_pin(monkeypatch, tmp_path, obj)
    receipt = publisher.publish_one(engine, RICE, 1)
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    recipe = catalogue.get_by_code(RICE)
    before = _rows(database)
    admission = SimpleNamespace(
        recipe_id=recipe.id,
        recipe_version_id=None,
        is_active=False,
        eligible=False,
        blockers=(publisher.PlannerAdmissionBlocker.INACTIVE,),
        exact_energy_ready=True,
    )
    planner = SimpleNamespace(compose_candidate_admission=lambda: [admission])
    with pytest.raises(RecipeNutritionV2ConflictError, match="Planner"):
        publisher.activate_one(engine, planner, RICE, 1)
    assert _rows(database) == before
    admission.recipe_version_id = receipt.version_id

    def fail_commit(uow):
        assert uow.recipes.get_by_code(RICE).is_active
        raise RuntimeError("activation commit")

    with monkeypatch.context() as patch:
        patch.setattr(
            publisher.SqlAlchemyRecipeNutritionV2UnitOfWork, "commit", fail_commit
        )
        with pytest.raises(RuntimeError, match="activation commit"):
            publisher.activate_one(engine, planner, RICE, 1)
    assert _rows(database) == before
    assert not catalogue.get_by_code(RICE).is_active
    assert publisher.publish_one(engine, RICE, 1).version_id == receipt.version_id


def test_active_successor_exact_parent_and_deactivated_replay(
    engine, monkeypatch, tmp_path, empty_policy
):
    # Isolated fixture: create a real source seed but simulate an already
    # independently energy-approved predecessor. Not a production publication.
    obj = json.loads((policy.ROOT / CANDIDATE).read_bytes())
    row = copy.deepcopy(obj["records"][0])
    spec = policy.spec_for(row)
    old_seed = replace(
        spec.trusted_recipe_seed,
        version=replace(
            spec.trusted_recipe_seed.version, change_note="Test-only exact energy root"
        ),
    )
    old_spec = replace(
        spec,
        trusted_recipe_seed=old_seed,
        review_reference="TEST_ONLY_ENERGY_AUTHORITY",
        expected_available_amounts=(("ENERGY_KCAL", Decimal("203.5")),),
        expected_unknown_codes=tuple(
            k for k in policy.NUTRIENT_CODES if k != "ENERGY_KCAL"
        ),
    )
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    service = publisher.create_recipe_nutrition_v2_service(engine)
    with publisher.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
        reserve_recipe_catalogue_write(uow)
        catalogue.reconcile_seed_in_scope(uow, (old_seed,), strict_history=True)
        old = service.publish_prepared_in_scope(uow, old_spec)
        parent = uow.versions.get_detail(old.authority.recipe_version_id)
        parent_pin = {
            "version": 1,
            "seed_sha256": seed_digest(_fixture_persisted_seed(uow, parent)),
            "authority_metadata_sha256": source_metadata_digest(old.authority),
            "authority_value_sha256": old.authority.value_sha256,
        }
        catalogue._activate_after_policy_check_in_scope(
            uow, parent.recipe.id, now=parent.recipe.created_at
        )
        uow.commit()
    row.update(
        kind="ACTIVE_SUCCESSOR",
        version_number=2,
        review_reference=CANDIDATE + "#" + RICE + ".v2",
        predecessors=[parent_pin],
    )
    obj["records"] = [row]
    install_test_pin(monkeypatch, tmp_path, obj)
    result = publisher.publish_one(engine, RICE, 2)
    assert result.status == "FRESH"
    assert service.prepared_canonical_nutrition(result.version_id).per_serving_amount(
        "FAT_TOTAL"
    ) == Decimal("4.8")
    assert (
        service.prepared_canonical_nutrition(
            old.authority.recipe_version_id
        ).per_serving_amount("FAT_TOTAL")
        is None
    )
    catalogue.deactivate(catalogue.get_by_code(RICE).id)
    assert publisher.publish_one(engine, RICE, 2).version_id == result.version_id
    assert not catalogue.get_by_code(RICE).is_active


def test_legacy_dispatch_does_not_open_later_packages(engine, admitted, monkeypatch):
    # The independent target index must not route unrelated old roots.
    def unexpected_read(*args):
        pytest.fail("Legacy dispatch opened a later source package")

    monkeypatch.setattr(policy, "approved_entries", unexpected_read)
    monkeypatch.setattr(policy.v1, "school_cards", unexpected_read)
    detail = SimpleNamespace(
        recipe=SimpleNamespace(canonical_code="SCHOOL2022_LEGACY"),
        version=SimpleNamespace(
            version_number=1,
            change_note="legacy",
            source_name="ru-school2022",
            source_document_sha256=policy.EDITION,
            source_recipe_id="ru-school2022:recipe:legacy",
        ),
    )
    source = SimpleNamespace(
        review_reference="legacy",
        source_name="ru-school2022",
        source_document_sha256=policy.EDITION,
    )
    assert not policy.is_corpus_decision(detail, source, {})
    detail.recipe.canonical_code = RICE
    assert policy.is_corpus_decision(detail, source, {})
