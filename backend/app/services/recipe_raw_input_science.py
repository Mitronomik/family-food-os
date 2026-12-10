"""Verify the October Foundation facts used by the bounded raw-row reader (#374)."""

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from uuid import UUID

from app.domain.decimal_utils import quantize_decimal
from app.domain.food_composition import (
    CompositionKind,
    CompositionProvenance,
    MassState,
)
from app.domain.food_ingredients import NUTRIENT_QUANT
from app.domain.nutrient_method_adapters import REGISTRY_V2
from app.domain.nutrient_vector import NutrientDefinition
from app.domain.nutrient_vector_backfill_v1 import canonical_json, value_set_digest

EDITION = "2026-10-29"
FOUNDATION_SHA = "c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a"
SOURCE_VERSION = f"{EDITION}@sha256:{FOUNDATION_SHA}"
ARCHIVE = f"https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_foundation_food_csv_{EDITION}.zip"
BATCH_CONTRACT = "docs/family-food/foodos-batch-catalogue-contract-2026-12-04.md"
_REGISTRY_FILE = (
    Path(__file__).resolve().parents[3]
    / "data/curation/nutrient-registry-v2/registry.json"
)
_REGISTRY_SHA = "2593c075ecbe892ad5557c818842cef6c931876d12be65d85de6e494db713fea"
_FIELD_KEYS = (
    "source_row_id",
    "source_nutrient_id",
    "source_locator",
    "nutrient_name",
    "source_unit",
    "primary_lexeme",
    "amount",
    "derivation_id",
    "method_code",
    "method_evidence",
    "definition_reference",
    "mapping_status",
    "qualifiers",
)
_PROFILE_FIELDS = {
    "kcal": "ENERGY_KCAL",
    "protein_g": "PROTEIN",
    "fat_g": "FAT_TOTAL",
    "carbohydrates_g": "CARBOHYDRATE_BY_DIFFERENCE",
    "fiber_g": "FIBER_TOTAL_DIETARY",
}


@dataclass(frozen=True)
class SciencePin:
    food_code: str
    science: str
    values: str
    publication: str


# Reproduce from the two scientific archives and the pinned supplier input using
# scripts.verify_foodos_raw_input_science, independently of any catalogue DB.
PINS = {
    2258586: SciencePin(
        food_code="CARROT",
        science="0745dd097be7f53fddef38454b9f9ceece05229ab4079b6fcf4221e17a5b47af",
        values="89018cfc73e1aed65f228c07d7884efba8ee0b805c59766c297b748f5478c8c7",
        publication="c58f6c18e21f3fb52dc001cf29c8562ccef793f2750d56979f28d6a44000144d",
    ),
    2258590: SciencePin(
        food_code="BELL_PEPPER_RED",
        science="5520651a0190175790d2d28d4a7383e1f4e5e2c0cf14bee907bf3d84104d68da",
        values="98c62ae57afd68f1ade5b83319793a4b3e2a36efd6bc94ea13e595c2e9de76dc",
        publication="79cc6a0a904897ef0bda2d4f0529324f5f1e51dbe502562d00ad0579a033cbac",
    ),
    2346407: SciencePin(
        food_code="CABBAGE_GREEN",
        science="fc3da321831ebd5e6cfbb574d8ac3ae5e12a05f931a4eae869eb898c52de4a79",
        values="0cad0287dcbef8f9536fddb5d553b81a2906c66a92106bfc7163cbc9f244f58d",
        publication="fa7529c16b2923cf906111d546832dfeb4826faf731df8f995b405a7039118d5",
    ),
    2346408: SciencePin(
        food_code="CABBAGE_RED",
        science="4c9214e0341565cfaec00fabd6c28936fbcd65d8bfc8b6a36a0f19ee6a0d9467",
        values="b25ef4d8438560d14856f90bb88055d492b9ee22521e15169082f9c1fcb5ecbd",
        publication="037f1901fa0212d06d709de8e2cd91c21d51ec056f682e18574d7386aa209900",
    ),
}


class RawScienceUnavailable(ValueError):
    code = "RAW_SCIENCE_UNAVAILABLE"

    def __init__(self):
        super().__init__(self.code)


@dataclass(frozen=True)
class VerifiedRawVector:
    profile_id: UUID
    evidence_digest: str
    source_version: str


def _require(ok):
    if not ok:
        raise RawScienceUnavailable()


def _digest(obj):
    return hashlib.sha256(canonical_json(obj).encode()).hexdigest()


@lru_cache(maxsize=1)
def registry_definitions():
    raw = _REGISTRY_FILE.read_bytes()
    _require(hashlib.sha256(raw).hexdigest() == _REGISTRY_SHA)
    return tuple(
        NutrientDefinition(
            row["canonical_code"],
            row["display_name_ru"],
            row["canonical_unit"],
            REGISTRY_V2,
            row["definition"],
            row["definition_kind"],
        )
        for row in sorted(
            json.loads(raw)["entries"], key=lambda row: row["canonical_code"]
        )
    )


def projection_digest(fdc_id, fields):
    """The complement of the 54-code source registry is explicitly UNKNOWN."""
    entries = []
    for definition in registry_definitions():
        row = fields.get(definition.code)
        entry = {
            "code": definition.code,
            "canonical_unit": definition.unit,
            "outcome": "UNKNOWN" if row is None else "KNOWN",
        }
        if row is not None:
            _require(row["unit"] == definition.unit)
            entry.update({key: row.get(key) for key in _FIELD_KEYS})
        entries.append(entry)
    return _digest(
        {
            "format": "raw-fdc-observations-v1",
            "fdc_id": fdc_id,
            "release": f"USDA Foundation {EDITION}",
            "release_sha256": FOUNDATION_SHA,
            "registry": REGISTRY_V2,
            "basis_grams": "100",
            "state": "RAW",
            "entries": entries,
        }
    )


def publication_digest(rows):
    # The supplier's private search ID is not a scientific identifier. Hash the
    # publisher policy, mass evidence, canonical identity, releases and source
    # classification. All observations must belong to this same publication.
    excluded = {*_FIELD_KEYS, "unit", "nutrient_code", "item_id"}
    contexts = {
        canonical_json({k: v for k, v in row.items() if k not in excluded})
        for row in rows
    }
    item_ids = {row["item_id"] for row in rows}
    _require(
        len(contexts) == 1
        and len(item_ids) == 1
        and all(isinstance(i, str) and i for i in item_ids)
    )
    return hashlib.sha256(contexts.pop().encode()).hexdigest()


def _verify(scope, composition_id, food_ingredient_id, fdc_id):
    pin = PINS[fdc_id]
    food = scope.food_ingredients.get(food_ingredient_id)
    composition = scope.compositions.get(composition_id)
    _require(
        food is not None
        and food.id == food_ingredient_id
        and food.canonical_code == pin.food_code
    )
    _require(
        composition.id == composition_id
        and composition.food_ingredient_id == food_ingredient_id
        and composition.kind is CompositionKind.ATOMIC
        and composition.input_state is MassState.RAW
        and not composition.steps
        and not composition.nodes
        and composition.profile_id is not None
    )
    _require(
        scope.compositions.atomic_ids_for_profile(composition.profile_id)
        == (composition_id,)
    )
    _require(
        composition.provenance
        == CompositionProvenance(
            "USDA_FDC",
            SOURCE_VERSION,
            f"{ARCHIVE}#food.csv/fdc_id={fdc_id}",
            BATCH_CONTRACT,
        )
    )

    # These repository reads also verify the composition snapshot and the
    # stored count/value seal, and decode each value's V2 provenance envelope.
    vector = scope.nutrient_vectors.get(composition.profile_id)
    profile = vector.profile
    _require(
        profile.id == composition.profile_id
        and profile.food_ingredient_id == food_ingredient_id
        and profile.source_name == "USDA_FDC"
        and profile.source_data_type == "Foundation"
        and profile.source_version == SOURCE_VERSION
        and profile.source_id == str(fdc_id)
        and profile.basis_grams == Decimal(100)
        and not profile.is_current
        and profile.estimated is None
        and vector.registry_version == REGISTRY_V2
    )
    definitions = {}
    for expected in registry_definitions():
        definition = scope.nutrient_registry.get(REGISTRY_V2, expected.code)
        _require(definition == expected)
        definitions[expected.code] = definition

    rows = json.loads(vector.observations_json)
    _require(
        isinstance(rows, list) and canonical_json(rows) == vector.observations_json
    )
    fields = {row["nutrient_code"]: row for row in rows}
    _require(len(fields) == len(rows) and fields.keys() <= definitions.keys())
    _require(publication_digest(rows) == pin.publication)
    _require(projection_digest(fdc_id, fields) == pin.science)

    values = {value.definition.code: value for value in vector.values}
    _require(len(values) == len(vector.values) and values.keys() == fields.keys())
    evidence = []
    for code, value in values.items():
        _require(
            value.definition == definitions[code]
            and value.amount == Decimal(fields[code]["amount"])
        )
        evidence.append(
            {
                "nutrient_code": code,
                "amount": value.amount,
                "provenance_json": value.provenance.evidence_json,
            }
        )
    _require(value_set_digest(evidence) == pin.values)
    for attribute, code in _PROFILE_FIELDS.items():
        # Legacy profile columns have six places. The calculator uses the
        # separately verified full-precision values above.
        amount = (
            quantize_decimal(values[code].amount, NUTRIENT_QUANT, field=attribute)
            if code in values
            else None
        )
        _require(getattr(profile, attribute) == amount)
    return VerifiedRawVector(profile.id, pin.science, profile.source_version)


def verified_raw_vector(
    scope, composition_id: UUID, food_ingredient_id: UUID, fdc_id: int
) -> VerifiedRawVector:
    """Verify one pinned ATOMIC within the caller's existing read transaction."""
    try:
        _require(type(fdc_id) is int)
        return _verify(scope, composition_id, food_ingredient_id, fdc_id)
    except RawScienceUnavailable:
        raise
    except (
        ValueError,
        TypeError,
        LookupError,
        ArithmeticError,
        OSError,
    ) as exc:
        raise RawScienceUnavailable() from exc
