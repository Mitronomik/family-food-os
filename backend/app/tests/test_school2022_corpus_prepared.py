"""V2 exact candidate replay tests. Test-only policy pins are never runtime approval."""

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from threading import Barrier

import pytest
from app.persistence.sqlalchemy_core.food_recipe_uow import (
    reserve_recipe_catalogue_write,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyPreparedRecipeNutritionRepository,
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
    raw = (
        (policy.ROOT / CANDIDATE).read_bytes()
        if obj is None
        else (json.dumps(obj, ensure_ascii=False, sort_keys=True).encode())
    )
    manifest = json.loads(raw)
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


def test_no_production_pin_or_write(database, engine):
    assert not policy.APPROVED_MANIFESTS
    before = _rows(database)
    assert publisher.publish_corpus(database) == ()
    with pytest.raises(RecipeNutritionV2ConflictError):
        publisher.publish_one(engine, RICE, 1)
    assert _rows(database) == before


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
    catalogue.create_trusted(policy.seed_for(row))
    before = _rows(database)
    with pytest.raises(RecipeNutritionV2ConflictError, match="Неполная"):
        publisher.publish_one(engine, RICE, 1)
    with pytest.raises(RecipeNutritionV2ConflictError, match="School2022 V2"):
        publisher.create_recipe_nutrition_v2_service(engine).publish_prepared(
            policy.spec_for(row)
        )
    assert _rows(database) == before
    assert publisher.publish_one(engine, POTATO, 1).status == "FRESH"


@pytest.mark.parametrize("stage", ["authority", "values", "commit"])
def test_rollback_new_root_and_independent_neighbor(
    database, engine, admitted, monkeypatch, stage
):
    before = _rows(database)
    target, method = (
        (publisher.SqlAlchemyRecipeNutritionV2UnitOfWork, "commit")
        if stage == "commit"
        else (SqlAlchemyPreparedRecipeNutritionRepository, f"add_{stage}")
    )
    with monkeypatch.context() as patch:

        def fail(*args):
            raise RuntimeError(f"injected {stage}")

        patch.setattr(target, method, fail)
        with pytest.raises(RuntimeError, match=f"injected {stage}"):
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
        publisher.create_recipe_nutrition_v2_service(
            engine
        ).publish_prepared_in_scope(uow, spec)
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


def test_active_successor_exact_parent_and_deactivated_replay(
    engine, monkeypatch, tmp_path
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
    from types import SimpleNamespace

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
