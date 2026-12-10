"""Verify the independently pinned source on ordinary writer, cold reader and replay."""

from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from app.seed import school2022_prepared_portions as publisher
from app.services import school2022_prepared_source as source
from app.services.recipe_nutrition_v2 import (
    RecipeNutritionV2ConflictError,
    RecipeNutritionV2UnavailableError,
)
from app.tests import test_school2022_prepared_publication as batch
from app.tests.test_mr_prepared_portion_authority import _restore_with_wrong_value

baseline = batch.baseline
database = batch.database


@pytest.fixture
def engine(database):
    engine = publisher.create_sqlite_engine(database)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def goulash():
    return next(card for card in source.school_cards() if card.card == "54-2м")


def successor_spec(engine, card):
    with publisher.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as scope:
        recipe = scope.recipes.get_by_code(card.recipe_code)
        parent = scope.versions.list_for_recipe(recipe.id)[
            card.parent_version_number - 1
        ]
        return publisher._successor_spec(
            scope, scope.versions.get_detail(parent.id), card
        )


@pytest.mark.parametrize(
    "damage", ["field", "reporting_unit", "original_document", "unlabelled_totals"]
)
def test_witness_requires_independent_source_and_contract_commitments(damage):
    path = Path(__file__).resolve().parents[3] / source.PACKAGE
    rows = (path / "portion-rows.txt").read_bytes()
    pins = (path / "source-and-parent-pins.json").read_bytes()
    if damage == "field":
        rows = rows.replace(b"|97|258|12|", b"|97|12|258|")
    elif damage == "unlabelled_totals":
        rows = rows.replace(
            source.UNLABELLED_TOTAL.encode(), source.NAMED_OUTPUT.encode()
        )
    elif damage == "reporting_unit":
        pins = pins.replace("Se (мкг)".encode(), "Se (мг)".encode())
    else:
        pins = pins.replace(source.EDITION_SHA256.encode(), b"0" * 64)
    with pytest.raises(ValueError, match="целостность"):
        source._load(rows, pins)


@pytest.mark.parametrize(
    "damage",
    ["swap_K_Ca", "missing_field", "wrong_card", "unreviewed_protein", "unmarked"],
)
def test_ordinary_writer_cannot_install_unqualified_candidate(engine, goulash, damage):
    nutrition = publisher.create_recipe_nutrition_v2_service(engine)
    catalogue = publisher.create_food_recipe_catalogue_service(engine)
    spec = successor_spec(engine, goulash)
    values = dict(spec.expected_available_amounts)
    if damage == "swap_K_Ca":
        values["POTASSIUM"], values["CALCIUM"] = values["CALCIUM"], values["POTASSIUM"]
    elif damage == "missing_field":
        values.pop("THIAMIN")
    elif damage == "unreviewed_protein":
        values["PROTEIN"] = Decimal("7.4")
    elif damage == "wrong_card":
        alternate = next(card for card in source.school_cards() if card.card == "54-1р")
        spec = replace(spec, review_reference=alternate.review_reference)
    else:
        current = catalogue.get_latest_verified(
            catalogue.get_by_code(goulash.recipe_code).id
        )
        with publisher.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as scope:
            prior = scope.prepared.get_authority(current.version.id)
        spec = replace(
            spec,
            review_reference=prior.review_reference,
            trusted_recipe_seed=replace(
                spec.trusted_recipe_seed,
                version=replace(
                    spec.trusted_recipe_seed.version, change_note="Иная версия"
                ),
            ),
        )
    spec = replace(
        spec,
        expected_available_amounts=tuple(values.items()),
        expected_unknown_codes=tuple(
            k for k in publisher.NUTRIENT_CODES if k not in values
        ),
    )
    r = catalogue.get_by_code(goulash.recipe_code)
    with publisher.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as scope:
        catalogue.append_trusted_version_in_scope(
            scope, r.id, spec.trusted_recipe_seed.version
        )
        with pytest.raises(RecipeNutritionV2ConflictError, match="School2022"):
            nutrition.publish_prepared_in_scope(scope, spec)
    assert (
        catalogue.get_latest_verified(r.id).version.version_number
        == goulash.parent_version_number
    )


@pytest.mark.parametrize("damage", ["amount", "provenance"])
def test_local_reseal_does_not_replace_primary_evidence(
    database, engine, goulash, tmp_path, damage
):
    pin = publisher._publish_card(engine, goulash).version_id
    restored = _restore_with_wrong_value(
        database, tmp_path / "corrupt.sqlite", pin, "POTASSIUM", damage
    )
    cold = publisher.create_sqlite_engine(restored)
    try:
        nutrition = publisher.create_recipe_nutrition_v2_service(cold)
        for reader in (
            nutrition.prepared_historical_canonical_nutrition,
            nutrition.neutral_consumption_projection,
        ):
            with pytest.raises(RecipeNutritionV2UnavailableError):
                reader(pin)
        with pytest.raises(RecipeNutritionV2ConflictError):
            nutrition.publish_prepared(successor_spec(cold, goulash))
    finally:
        cold.dispose()


@pytest.mark.parametrize("revoked", ["ACTIVE_EDITIONS", "HISTORICAL_READABLE_EDITIONS"])
def test_withdrawal_denies_replay_and_preserves_independent_energy(
    engine, goulash, monkeypatch, revoked
):
    pin = publisher._publish_card(engine, goulash).version_id
    service = publisher.create_recipe_nutrition_v2_service(engine)
    spec = successor_spec(engine, goulash)
    with publisher.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as scope:
        parent = scope.versions.get_detail(pin).version.created_from_version_id
    monkeypatch.setattr(source, revoked, frozenset())
    with pytest.raises(RecipeNutritionV2ConflictError):
        service.publish_prepared(spec)
    denied = (
        service.prepared_canonical_nutrition
        if revoked == "ACTIVE_EDITIONS"
        else service.prepared_historical_canonical_nutrition
    )
    permitted = (
        service.prepared_historical_canonical_nutrition
        if revoked == "ACTIVE_EDITIONS"
        else service.prepared_canonical_nutrition
    )
    with pytest.raises(RecipeNutritionV2UnavailableError):
        denied(pin)
    assert permitted(pin).per_serving_amount("IRON") == Decimal("1.98")
    assert denied(parent).per_serving_amount("ENERGY_KCAL") == Decimal("185.6")
