"""Public USDA source rows exercised through the real FoodOS writer and V2 reader."""

import csv
import hashlib
import json
from dataclasses import asdict, replace
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import pytest
from app.domain.nutrient_vector_backfill_v1 import canonical_json, value_set_digest
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.foodos_publication import publish_foodos_bundle
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
)
from app.seed.food_ingredients import load_seed_entries
from app.services.recipe_raw_input_science import (
    ARCHIVE,
    EDITION,
    FOUNDATION_SHA,
    PINS,
    RawScienceUnavailable,
    verified_raw_vector,
)
from app.tests.test_foodos_v7_publication import catalogue, seed  # noqa: F401

from scripts.foodos_batch_bundle import build_batch_bundle
from scripts.foodos_batch_identity import _reuse
from scripts.foodos_publication_source import RELEASE_ID

_ROOT = Path(__file__).resolve().parents[3]
_SOURCE = _ROOT / "data/curation/pr6-nutrient-vector-a"


def _pinned_reference(name):
    file = _SOURCE / name
    return f"{file.relative_to(_ROOT)}@sha256:{hashlib.sha256(file.read_bytes()).hexdigest()}"


def raw_science_bundle(fdc_id, ingredient_seed, *, item_id=None):
    """Sparse public FDC fixtures. The supplier search ID is synthetic and unused by science."""
    with (
        Path(__file__).parent / "fixtures/usda_foundation_raw_rows_2026_10_29.csv"
    ).open(encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["fdc_id"] == str(fdc_id)]
    first = rows[0]
    mappings = {
        (m["canonical_code"], m["source_nutrient_id"]): m
        for m in json.loads((_SOURCE / "source-mappings.json").read_bytes())["mappings"]
        if m["source_data_type"] == "Foundation"
    }
    fields = {}
    mapping_ref = _pinned_reference("source-mappings.json")
    native_ref = _pinned_reference("source-manifest.json")
    for row in rows:
        code, source_id, row_id = row["code"], row["nutrient_id"], row["source_row_id"]
        m = mappings[code, source_id]
        field = {
            "unit": m["canonical_unit"],
            "source_unit": m["source_unit"],
            "amount": row["amount"],
            "primary_lexeme": row["amount"],
            "source_row_id": row_id,
            "source_nutrient_id": int(source_id),
            "nutrient_name": m["source_nutrient_name"],
            "derivation_id": row["derivation"],
            "mapping_status": m["mapping_status"],
            "method_code": row["method"],
            "definition_reference": f"{mapping_ref}#Foundation/{m['source_release']}/{source_id}/{code}",
            "source_locator": f"{ARCHIVE}#FoodData_Central_foundation_food_csv_{EDITION}/food_nutrient.csv/id={row_id}",
            "qualifiers": {
                k: row[k]
                for k in (
                    "data_points",
                    "footnote",
                    "min",
                    "max",
                    "median",
                    "min_year_acquired",
                )
            },
        }
        if first["source_food_note"]:
            field["source_food_note"] = first["source_food_note"]
        if row["april_evidence"] == "1":
            field["method_evidence"] = {
                "source_native": f"{native_ref}#Foundation/{m['source_release']}/food_nutrient.csv/{row_id}"
            }
        fields[code] = field
    science = {
        "card": {
            "fdc_id": fdc_id,
            "item_id": item_id if item_id is not None else f"synthetic-fdc-{fdc_id}",
            "release_id": RELEASE_ID,
            "source_url": f"https://fdc.nal.usda.gov/food-details/{fdc_id}/nutrients",
            "composition_basis": "reported_edible_food",
        },
        "food": {"description": first["primary_description"]},
        "fields": fields,
        "unknown_fields": {},
        "source_issue": None,
        "source_data_type": "Foundation",
        "mass_state": "RAW",
        "mass_evidence": first["mass_evidence"],
        "ndb": first["ndb"],
        "edition": EDITION,
        "archive_url": ARCHIVE,
        "release_sha256": FOUNDATION_SHA,
    }
    key = f"legacy-v1/vegetables/{first['primary_description'].lower()}/raw/reported-edible"
    return build_batch_bundle(science, _reuse(ingredient_seed), key)


# Only the supplier identifiers are synthetic in the public fixture. These
# independent, fixed commitments cover their full expected publication context.
@pytest.fixture
def public_supplier_pins(monkeypatch):
    publications = {
        2258586: "54cac61efd4950ea82a9d4174113ba86bd16e0103f9b045ff0054204bf160e65",
        2258590: "6c73ad65c52afd8e4d2c41e7b39b2f9f529c4e0c199d5abb0d7fbac0f26473ad",
        2346407: "fe500a380557f27567acf3b4afea709ccab2deeca6de9d707b8c14b53f256c62",
        2346408: "0523a46e153c9d39ea8f6d46eb7ee768d45ff4b83b8d4893d1ace2362cb00163",
    }
    for fdc, digest in publications.items():
        monkeypatch.setitem(PINS, fdc, replace(PINS[fdc], publication=digest))


def test_real_supplier_authority_holds_synthetic_card_with_exact_science(case):
    engine, seeds = case
    receipt = publish_foodos_bundle(
        engine, raw_science_bundle(2258586, seeds["CARROT"])
    )
    with (
        SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope,
        pytest.raises(RawScienceUnavailable),
    ):
        verified_raw_vector(
            scope, receipt.composition_version_id, receipt.ingredient_id, 2258586
        )


@pytest.fixture
def case(catalogue):  # noqa: F811
    engine = create_sqlite_engine(catalogue)
    seeds = {s.canonical_code: s for s in load_seed_entries()}
    try:
        yield engine, seeds
    finally:
        engine.dispose()


@pytest.mark.parametrize("fdc_id", sorted(PINS))
def test_four_public_scientific_fixtures_pass_with_the_real_writer(
    case, fdc_id, public_supplier_pins
):
    engine, seeds = case
    bundle = raw_science_bundle(fdc_id, seeds[PINS[fdc_id].food_code])
    receipt = publish_foodos_bundle(engine, bundle)
    with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
        result = verified_raw_vector(
            scope, receipt.composition_version_id, receipt.ingredient_id, fdc_id
        )
        assert result.profile_id == receipt.profile_id
        assert result.evidence_digest == PINS[fdc_id].science
        with pytest.raises(RawScienceUnavailable):
            verified_raw_vector(scope, receipt.composition_version_id, uuid4(), fdc_id)


def resealed_amount(bundle, nutrient_code, changed_amount: str):
    """Create one internally consistent but scientifically altered V2 bundle."""
    assert any(v.nutrient_code == nutrient_code for v in bundle.vector.values)
    values = []
    for value in bundle.vector.values:
        if value.nutrient_code == nutrient_code:
            evidence = json.loads(value.provenance_json)
            evidence["observation"]["source_value"] = changed_amount
            value = replace(
                value,
                amount=Decimal(changed_amount),
                provenance_json=canonical_json(evidence),
            )
        values.append(value)
    observations = json.loads(bundle.vector.observations_json)
    for row in observations:
        if row["nutrient_code"] == nutrient_code:
            row.update(amount=changed_amount, primary_lexeme=changed_amount)
    return replace(
        bundle,
        vector=replace(
            bundle.vector,
            values=tuple(values),
            value_sha256=value_set_digest([asdict(v) for v in values]),
            observations_json=canonical_json(observations),
        ),
    )


def test_separate_publication_pin_rejects_resealed_scientific_value(
    case, public_supplier_pins
):
    engine, seeds = case
    bundle = raw_science_bundle(2258586, seeds["CARROT"])
    corrupt = resealed_amount(bundle, "CALCIUM", "30.49")
    receipt = publish_foodos_bundle(engine, corrupt)
    with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
        actual = scope.nutrient_vectors.get(receipt.profile_id)
        assert actual.amount("CALCIUM") == Decimal("30.49")
        with pytest.raises(RawScienceUnavailable):
            verified_raw_vector(
                scope, receipt.composition_version_id, receipt.ingredient_id, 2258586
            )


def test_absent_code_still_requires_the_accepted_registry_definition(
    case, public_supplier_pins
):
    engine, seeds = case
    receipt = publish_foodos_bundle(
        engine, raw_science_bundle(2258586, seeds["CARROT"])
    )
    with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
        actual = scope.nutrient_registry
        assert (
            scope.nutrient_vectors.get(receipt.profile_id).amount("VITAMIN_B12") is None
        )

        def definition(version, code):
            result = actual.get(version, code)
            return replace(result, unit="mg") if code == "VITAMIN_B12" else result

        restored = Mock(wraps=scope)
        restored.nutrient_registry.get.side_effect = definition
        # Keep every other read on the real transaction.
        restored.food_ingredients = scope.food_ingredients
        restored.compositions = scope.compositions
        restored.nutrient_vectors = scope.nutrient_vectors
        with pytest.raises(RawScienceUnavailable):
            verified_raw_vector(
                restored, receipt.composition_version_id, receipt.ingredient_id, 2258586
            )


def test_local_value_envelope_must_match_the_external_method_and_locator(
    case, public_supplier_pins
):
    engine, seeds = case
    bundle = raw_science_bundle(2258586, seeds["CARROT"])
    values = []
    for value in bundle.vector.values:
        if value.nutrient_code == "CALCIUM":
            evidence = json.loads(value.provenance_json)
            evidence["mapping"]["definition_reference"] += "-different-definition"
            value = replace(value, provenance_json=canonical_json(evidence))
        values.append(value)
    corrupt = replace(
        bundle,
        vector=replace(
            bundle.vector,
            values=tuple(values),
            value_sha256=value_set_digest([asdict(v) for v in values]),
        ),
    )
    receipt = publish_foodos_bundle(engine, corrupt)
    with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
        local = scope.nutrient_vectors.get(receipt.profile_id)
        assert local.observations_json == bundle.vector.observations_json
        assert local.amount("CALCIUM") == Decimal("30.48")
        with pytest.raises(RawScienceUnavailable):
            verified_raw_vector(
                scope, receipt.composition_version_id, receipt.ingredient_id, 2258586
            )
