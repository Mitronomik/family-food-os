"""One independent FoodOS unit on a real catalogue and independent SQLite connections."""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event
from uuid import UUID, uuid4

import pytest
from app.domain.food_ingredients import IngredientAlias, normalize_unicode_search_key
from app.domain.nutrient_vector_backfill_v1 import canonical_json
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.foodos_publication import (
    FoodOSPublicationConflict,
    linked_foods,
    publish_foodos_bundle,
)
from app.persistence.sqlalchemy_core.nutrition_publication import (
    SqlAlchemyNutritionPublicationUnitOfWork,
)
from app.seed.ru_nut_db_step4 import load_ru_nut_db_step4_bundles
from app.services.nutrition_publication import (
    NutritionPublicationContractError,
    ReviewedIngredientSpec,
)
from app.tests import test_foodos_v7_publication as pilot
from sqlalchemy import event

from scripts.foodos_batch_bundle import build_batch_bundle
from scripts.foodos_batch_identity import CatalogueIdentities
from scripts.foodos_publication_bundle import build_bundle
from scripts.foodos_publication_source import resolve_profile_source
from scripts.publish_foodos_profile import _publish_verified_bundle

seed = pilot.seed
artifact = pilot.artifact
catalogue = pilot.catalogue


@pytest.fixture
def make_bundle(artifact):
    source = resolve_profile_source(artifact)

    def make(
        *,
        code="TEST_FOOD_A",
        name="Тестовый сырой плод А",
        fdc=90000001,
        item="FI_TEST_A",
        key="plant-v1/fruit/feijoa/fruit/raw/unpreserved/single/edible",
        ndb="099001",
        reuse=False,
        edition="2026-10-29",
        data_type="Foundation",
        ingredient=None,
    ):
        spec = ingredient or (
            build_bundle(source).ingredient
            if reuse
            else ReviewedIngredientSpec("CREATE_REVIEWED", code, name, "fruit", "g")
        )
        science = {
            **source,
            "source_issue": None,
            "unknown_fields": {},
            "mass_state": "RAW",
            "mass_evidence": "Тестовое подтверждение сырой съедобной массы образца.",
            "ndb": ndb,
            "edition": edition,
            "source_data_type": data_type,
            "card": {**source, "item_id": item, "fdc_id": fdc},
        }
        return build_batch_bundle(science, spec, key)

    return make


@pytest.fixture
def engine(catalogue):
    engine = create_sqlite_engine(catalogue)
    yield engine
    engine.dispose()


def _publish(engine, bundle):
    return publish_foodos_bundle(
        engine, bundle, possible_name_match=CatalogueIdentities.possible_name_match
    )


def test_fresh_replay_cold_uuids_and_noncurrent_profile(engine, make_bundle):
    bundle = make_bundle()
    first = _publish(engine, bundle)
    assert first.bundle_created and first.ingredient_created
    engine.dispose()
    assert linked_foods(engine, (90000001, 90000002)) == {
        90000001: [
            {
                "canonical_code": "TEST_FOOD_A",
                "food_ingredient_id": str(first.ingredient_id),
                "is_active": True,
            }
        ]
    }
    with SqlAlchemyNutritionPublicationUnitOfWork(engine) as scope:
        profile = scope.nutrition_profiles.get_by_provenance(
            first.ingredient_id,
            "USDA_FDC",
            bundle.profile.source_id,
            bundle.profile.source_version,
        )
        assert profile and profile.id == first.profile_id and not profile.is_current
        atomic = scope.compositions.find_version(first.ingredient_id, 1)
        assert atomic and atomic.id == first.composition_version_id
        assert atomic.profile_id == profile.id
    assert _publish(engine, bundle) == replace(
        first, bundle_created=False, ingredient_created=False
    )


@pytest.mark.parametrize(
    ("kwargs", "reason"),
    [
        ({"fdc": 90000001}, "FDC_OWNER_CONFLICT"),
        ({"item": "FI_TEST_A"}, "FOOD_IDENTITY_CONFLICT"),
        (
            {"key": "plant-v1/fruit/feijoa/fruit/raw/unpreserved/single/edible"},
            "FOOD_IDENTITY_CONFLICT",
        ),
        ({"ndb": "99001"}, "FOOD_IDENTITY_CONFLICT"),
        ({"name": "ТЕСТОВЫЙ СЫРОЙ ПЛОД А"}, "NAME_OR_ALIAS_CONFLICT"),
    ],
)
def test_other_identity_never_acquires_second_uuid(
    engine, catalogue, make_bundle, kwargs, reason
):
    initial = _publish(engine, make_bundle())
    args = {
        "code": "TEST_FOOD_B",
        "name": "Тестовый сырой плод Б",
        "fdc": 90000002,
        "item": "FI_TEST_B",
        "key": "plant-v1/fruit/cherimoya/fruit/raw/unpreserved/single/edible",
        "ndb": "99002",
    } | kwargs
    before = pilot._dump(catalogue)
    with pytest.raises(FoodOSPublicationConflict, match=reason):
        _publish(engine, make_bundle(**args))
    assert pilot._dump(catalogue) == before
    assert linked_foods(engine, (90000001,))[90000001][0]["food_ingredient_id"] == str(
        initial.ingredient_id
    )


def test_archived_and_pilot_editions_cannot_be_republished(
    engine, catalogue, artifact, make_bundle
):
    historic = build_bundle(resolve_profile_source(artifact))
    before = pilot._dump(catalogue)
    with pytest.raises(FoodOSPublicationConflict, match="SEALED_SOURCE_EDITION"):
        _publish(engine, make_bundle(fdc=2346406, reuse=True, edition="2026-04-30"))
    assert pilot._dump(catalogue) == before
    _publish_verified_bundle(engine, historic)
    before = pilot._dump(catalogue)
    with pytest.raises(FoodOSPublicationConflict):
        _publish(engine, make_bundle(fdc=2346406, item="FI_synthetic", reuse=True))
    assert pilot._dump(catalogue) == before


def test_inactive_name_alias_and_fdc_owners(engine, catalogue, make_bundle):
    with engine.begin() as conn:
        ingredient, code, name, alias = (
            conn.exec_driver_sql("""SELECT f.id,f.canonical_code,f.canonical_name,a.alias FROM food_ingredients f
             JOIN food_ingredient_aliases a ON f.id=a.food_ingredient_id LIMIT 1""").one()
        )
        fdc = conn.exec_driver_sql(
            "SELECT source_id FROM food_nutrition_profiles WHERE food_ingredient_id=?",
            (ingredient,),
        ).scalar_one()
        conn.exec_driver_sql(
            "UPDATE food_ingredients SET is_active=0 WHERE id=?", (ingredient,)
        )
    assert linked_foods(engine, (int(fdc),))[int(fdc)] == [
        {
            "food_ingredient_id": str(UUID(ingredient)),
            "canonical_code": code,
            "is_active": False,
        }
    ]
    before = pilot._dump(catalogue)
    for bundle, reason in [
        (make_bundle(name=alias), "NAME_OR_ALIAS_CONFLICT"),
        (make_bundle(name=name), "NAME_OR_ALIAS_CONFLICT"),
        (make_bundle(code=code), "INACTIVE_CANONICAL_FOOD"),
        (make_bundle(fdc=int(fdc)), "FDC_OWNER_CONFLICT"),
    ]:
        with pytest.raises(FoodOSPublicationConflict, match=reason):
            _publish(engine, bundle)
    assert pilot._dump(catalogue) == before


def test_mixed_observation_provenance_fails_before_writes(
    engine, catalogue, make_bundle
):
    bundle = make_bundle()
    rows = json.loads(bundle.vector.observations_json)
    rows[-1]["item_id"] += "_OTHER"
    bundle = replace(
        bundle, vector=replace(bundle.vector, observations_json=canonical_json(rows))
    )
    before = pilot._dump(catalogue)
    with pytest.raises(NutritionPublicationContractError):
        _publish(engine, bundle)
    assert pilot._dump(catalogue) == before


def test_failure_after_seal_rolls_back_only_fresh_unit(engine, catalogue, make_bundle):
    first = _publish(engine, make_bundle())
    new = make_bundle(
        code="TEST_FOOD_B",
        name="Тестовый сырой плод Б",
        fdc=90000002,
        item="FI_TEST_B",
        key="plant-v1/fruit/cherimoya/fruit/raw/unpreserved/single/edible",
        ndb=None,
    )
    before = pilot._dump(catalogue)

    def fail(conn, cursor, statement, params, ctx, many):
        if statement.lower().startswith("insert into food_composition_versions"):
            assert (
                conn.exec_driver_sql("""SELECT count(*) FROM food_ingredients f JOIN food_nutrition_profiles p ON f.id=p.food_ingredient_id
             JOIN nutrition_vector_seals s ON p.id=s.profile_id WHERE f.canonical_code='TEST_FOOD_B' """).scalar_one()
                == 1
            )
            raise RuntimeError("injected after full vector seal")

    event.listen(engine, "before_cursor_execute", fail)
    try:
        with pytest.raises(RuntimeError, match="after full vector seal"):
            _publish(engine, new)
    finally:
        event.remove(engine, "before_cursor_execute", fail)
    engine.dispose()
    assert pilot._dump(catalogue) == before
    assert _publish(engine, make_bundle()).ingredient_id == first.ingredient_id
    assert _publish(engine, new).ingredient_created


@pytest.mark.parametrize("colliding", [True, False])
def test_reservation_serializes_first_read(engine, catalogue, make_bundle, colliding):
    first = make_bundle()
    second = (
        make_bundle(
            code="TEST_FOOD_B",
            name="Тестовый сырой плод Б",
            fdc=90000002,
            item="FI_TEST_B",
            ndb="99002",
        )
        if colliding
        else first
    )
    peer = create_sqlite_engine(catalogue)
    reserved, release, contender, observed = (Event() for _ in range(4))

    def pause_after_reservation(conn, cursor, statement, params, ctx, many):
        if statement.lower().startswith("update food_ingredients"):
            assert cursor.rowcount == 0
            reserved.set()
            assert release.wait(5)

    def track_early_read(conn, cursor, statement, params, ctx, many):
        if statement.lower().startswith("update food_ingredients"):
            contender.set()
        if statement.lower().startswith("select"):
            observed.set()

    event.listen(engine, "after_cursor_execute", pause_after_reservation)
    event.listen(peer, "before_cursor_execute", track_early_read)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(_publish, engine, first)
            assert reserved.wait(5)
            b = pool.submit(_publish, peer, second)
            try:
                assert contender.wait(5)
                assert not observed.wait(0.1)
            finally:
                release.set()
            created = a.result(timeout=5)
            if colliding:
                with pytest.raises(
                    FoodOSPublicationConflict, match="FOOD_IDENTITY_CONFLICT"
                ):
                    b.result(timeout=5)
                assert 90000002 not in linked_foods(peer, (90000002,))
            else:
                assert b.result(timeout=5) == replace(
                    created, bundle_created=False, ingredient_created=False
                )
            assert observed.is_set()
    finally:
        release.set()
        event.remove(engine, "after_cursor_execute", pause_after_reservation)
        peer.dispose()


def test_noncanonical_historical_id_and_release_cannot_bypass_guard(
    engine, catalogue, make_bundle
):
    # The generic historical publisher accepts opaque external ID/version text.
    # A second spelling must not make it safe to create a different owner.
    old = make_bundle(fdc="00090000001", edition="2018-04-01", data_type="SR Legacy")
    accepted = _publish_verified_bundle(engine, old)
    assert linked_foods(engine, (90000001,))[90000001][0]["food_ingredient_id"] == str(
        accepted.ingredient_id
    )
    before = pilot._dump(catalogue)
    with pytest.raises(FoodOSPublicationConflict, match="FDC_OWNER_CONFLICT"):
        _publish(
            engine,
            make_bundle(
                code="OTHER_TEST",
                name="Другое имя",
                item="FI_OTHER",
                key="other/form",
                ndb=None,
            ),
        )
    with pytest.raises(FoodOSPublicationConflict, match="UNRESOLVED_SOURCE_EDITION"):
        _publish(engine, make_bundle(edition="2018-04", data_type="SR Legacy"))
    assert pilot._dump(catalogue) == before


def test_create_without_form_name_rule_returns_conflict(engine, catalogue, make_bundle):
    before = pilot._dump(catalogue)
    with pytest.raises(FoodOSPublicationConflict, match="MISSING_FORM_NAME_RULE"):
        publish_foodos_bundle(engine, make_bundle())
    assert pilot._dump(catalogue) == before


@pytest.mark.parametrize("old_alias", [None, "Черимойя"])
def test_possible_form_on_unlinked_inactive_uuid(
    engine, catalogue, make_bundle, old_alias
):
    name = "Старая карточка фрукта" if old_alias else "Мякоть черимойи, сырая"
    with SqlAlchemyNutritionPublicationUnitOfWork(engine) as scope:
        owner = replace(
            scope.ingredients.get_by_code("CUCUMBER"),
            id=uuid4(),
            canonical_code="TEST_OLD_FRUIT",
            canonical_name=name,
            canonical_name_key=normalize_unicode_search_key(name),
            is_active=False,
        )
        scope.ingredients.add(owner)
        if old_alias:
            scope.aliases.add(
                IngredientAlias(
                    uuid4(),
                    owner.id,
                    old_alias,
                    normalize_unicode_search_key(old_alias),
                    "ru",
                    owner.created_at,
                )
            )
        scope.commit()
    bundle = make_bundle(
        name="Черимойя сырая",
        key="plant-v1/fruit/cherimoya/fruit/raw/unpreserved/single/edible",
    )
    before = pilot._dump(catalogue)
    with pytest.raises(FoodOSPublicationConflict, match="POSSIBLE_EXISTING_FORM_NAME"):
        _publish(engine, bundle)
    assert pilot._dump(catalogue) == before


def test_source_id_spelling_is_part_of_exact_replay(engine, catalogue, make_bundle):
    _publish_verified_bundle(engine, make_bundle(fdc="00090000001"))
    before = pilot._dump(catalogue)
    with pytest.raises(FoodOSPublicationConflict, match="SEALED_SOURCE_EDITION"):
        _publish(engine, make_bundle())
    assert pilot._dump(catalogue) == before


def test_independent_release_appends_then_replays_old_version_after_newer_one(
    engine, catalogue, make_bundle
):
    fic = next(
        b
        for b in load_ru_nut_db_step4_bundles()
        if b.ingredient.canonical_code == "BEET"
    )
    old = _publish_verified_bundle(engine, fic)
    with SqlAlchemyNutritionPublicationUnitOfWork(engine) as scope:
        v1 = scope.compositions.get(old.composition_version_id)
        current = scope.nutrition_profiles.get_current(old.ingredient_id)
    assert v1.version == 1 and v1.provenance.source == "FIC_RU_NUT_DB"
    assert current.source_name == "USDA_FDC" and current.source_version == "2026-04-30"
    a = make_bundle(ingredient=fic.ingredient, fdc=2685576)
    b = make_bundle(ingredient=fic.ingredient, fdc=2685576, edition="2027-04-29")
    first = _publish(engine, a)
    second = _publish(engine, b)
    engine.dispose()
    with SqlAlchemyNutritionPublicationUnitOfWork(engine) as scope:
        assert scope.nutrition_profiles.get_current(old.ingredient_id) == current
        assert scope.compositions.get(old.composition_version_id) == v1
        for result, version in ((old, 1), (first, 2), (second, 3)):
            atomic = scope.compositions.find_version(old.ingredient_id, version)
            assert (
                atomic.id == result.composition_version_id
                and atomic.profile_id == result.profile_id
            )
        assert scope.compositions.find_version(old.ingredient_id, 4) is None
    before = pilot._dump(catalogue)
    assert _publish(engine, a) == replace(first, bundle_created=False)
    assert pilot._dump(catalogue) == before


def test_exact_profile_without_unique_atomic_never_allocates_new_version(
    engine, catalogue, make_bundle
):
    a = make_bundle()
    first = _publish(engine, a)
    with SqlAlchemyNutritionPublicationUnitOfWork(engine) as scope:
        v1 = scope.compositions.get(first.composition_version_id)
        scope.compositions.add_versions((replace(v1, id=uuid4(), version=2),))
        scope.commit()
    before = pilot._dump(catalogue)
    with pytest.raises(
        FoodOSPublicationConflict, match="MISSING_OR_AMBIGUOUS_ATOMIC_VERSION"
    ):
        _publish(engine, a)
    assert pilot._dump(catalogue) == before
