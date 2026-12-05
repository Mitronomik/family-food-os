"""Build a five-field USDA Foundation bundle from the trusted source resolver."""

from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal

from app.domain.food_composition import CompositionProvenance, MassState
from app.domain.food_ingredients import NutritionObservationState
from app.domain.nutrient_method_adapters import REGISTRY_V2
from app.domain.nutrient_vector import V2_VALUE_EVIDENCE_SCHEMA
from app.domain.nutrient_vector_backfill_v1 import canonical_json, value_set_digest
from app.seed.food_ingredients import load_seed_entries
from app.services.nutrition_publication import (
    PublicationIngredientAction,
    ReviewedAtomicCompositionSpec,
    ReviewedIngredientSpec,
    ReviewedNutrientValueSpec,
    ReviewedNutrientVectorSpec,
    ReviewedNutritionProfileSpec,
    ReviewedNutritionPublicationBundle,
    ReviewedSourceObservationSpec,
)

from scripts.foodos_publication_source import (
    FOUNDATION_SHA256,
    RELEASE_ID,
    SOURCE_RECEIPT_SHA256,
)
from scripts.import_foodos_v7 import FOODOS_V7

PROFILE_FIELDS = {
    "kcal": "ENERGY_KCAL",
    "protein_g": "PROTEIN",
    "fat_g": "FAT_TOTAL",
    "carbohydrates_g": "CARBOHYDRATE_BY_DIFFERENCE",
}
# This is the verification date of the digest-pinned official receipt, not
# the time of insertion (publication time is owned by the writer).
VERIFIED_AT = datetime(2026, 12, 4, tzinfo=timezone.utc)
SOURCE_VERSION = f"2026-10-29@sha256:{FOUNDATION_SHA256}"


def _ingredient_spec(food_code: str, fdc_id: int) -> ReviewedIngredientSpec:
    entry = next(
        (item for item in load_seed_entries() if item.canonical_code == food_code), None
    )
    if (
        entry is None
        or type(fdc_id) is not int
        or entry.nutrition.source_name != "USDA_FDC"
        or entry.nutrition.source_data_type != "Foundation"
        or entry.nutrition.source_id != str(fdc_id)
    ):
        raise ValueError(
            "Исходная привязка продукта в проверенном каталоге не совпадает."
        )
    return ReviewedIngredientSpec(
        action=PublicationIngredientAction.REUSE_EXISTING,
        canonical_code=entry.canonical_code,
        canonical_name=entry.canonical_name,
        category_code=entry.category_code,
        default_unit=entry.default_unit,
        density_g_per_ml=entry.density_g_per_ml,
        edible_fraction=entry.edible_fraction,
        allergens_reviewed=entry.allergens_reviewed,
        allergen_codes=entry.allergen_codes,
        storage_profile_code=entry.storage_profile_code,
    )


def _value(code, field, profile):
    # The V2 envelope expects the registry's unit spelling. The original source
    # spelling and the exact USDA qualifiers are retained in observations_json.
    literal = field["primary_lexeme"]
    amount = Decimal(literal)
    if not amount.is_finite() or amount <= 0 or amount != Decimal(field["amount"]):
        raise ValueError(
            "Число поля расходится с подтверждённым ненулевым наблюдением."
        )
    source_unit = field["source_unit"].lower()
    if {"ug": "µg"}.get(source_unit, source_unit) != field["unit"]:
        raise ValueError("Единица исходного наблюдения расходится с V2.")
    evidence = {
        "schema_version": V2_VALUE_EVIDENCE_SCHEMA,
        "registry_version": REGISTRY_V2,
        "method_code": field["method_code"],
        "origin": "SOURCE_COMPONENT_CONFIRMED",
        "observation": {
            "audit_identity": f"{profile.source_version}/{profile.source_id}/{field['source_row_id']}",
            "profile_source_name": profile.source_name,
            "profile_source_id": profile.source_id,
            "profile_source_version": profile.source_version,
            "profile_source_data_type": profile.source_data_type,
            "source_component_id": str(field["source_nutrient_id"]),
            "source_component_name": field["nutrient_name"],
            "source_unit": field["unit"],
            "source_value": literal,
            "source_observation_id": field["source_row_id"],
            "source_derivation_id": field["derivation_id"] or None,
            "source_locator": field["source_locator"],
            "uncertainty": None,
        },
        "mapping": {
            "canonical_code": code,
            "mapping_status": field["mapping_status"],
            "definition_reference": field["definition_reference"],
        },
    }
    return ReviewedNutrientValueSpec(code, amount, canonical_json(evidence))


def build_bundle(source: dict) -> ReviewedNutritionPublicationBundle:
    """Serialize a verified source result; operator input must go through load_profile_source."""
    if (
        source["release_id"] != RELEASE_ID
        or source["release_sha256"] != FOUNDATION_SHA256
        or source["source_receipt_sha256"] != SOURCE_RECEIPT_SHA256
        or source["composition_basis"] != "reported_edible_food"
    ):
        raise ValueError(
            "Для этой формы и редакции нет принимаемого первичного основания."
        )
    # Only the production archive reader supplies these two verified digests.
    # A connection-only fixture does not establish either archive identity.
    if ("foodos_zip_sha256" in source or "foodos_sqlite_sha256" in source) and (
        source.get("foodos_zip_sha256"),
        source.get("foodos_sqlite_sha256"),
    ) != (FOODOS_V7.zip_sha256, FOODOS_V7.sqlite_sha256):
        raise ValueError("Подтверждённая редакция архива FoodOS не совпадает.")
    ingredient = _ingredient_spec(source["food_code"], source["fdc_id"])
    fields = source["fields"]
    if set(fields) != {*PROFILE_FIELDS.values(), "POTASSIUM"}:
        raise ValueError("Ожидались пять подтверждённых полей проверенного профиля.")

    profile = ReviewedNutritionProfileSpec(
        basis_grams=Decimal(100),
        **{
            name: Decimal(fields[code]["primary_lexeme"])
            for name, code in PROFILE_FIELDS.items()
        },
        fiber_g=None,
        source_name="USDA_FDC",
        source_id=str(source["fdc_id"]),
        source_version=SOURCE_VERSION,
        source_data_type="Foundation",
        verified_at=VERIFIED_AT,
        estimated=None,
        observations=tuple(
            ReviewedSourceObservationSpec(
                source_field=name,
                state=NutritionObservationState.VALUE,
                source_literal=fields[code]["primary_lexeme"],
                method_reference=fields[code]["method_code"],
                source_locator=fields[code]["source_locator"],
            )
            for name, code in PROFILE_FIELDS.items()
        ),
    )
    # Keep only source identifiers and facts consumed by this publication.
    source_metadata = {
        key: source[key]
        for key in (
            "food_code",
            "fdc_id",
            "release_id",
            "release_sha256",
            "item_id",
            "composition_basis",
            "source_url",
            "archive_url",
            "source_receipt_sha256",
        )
    }
    for key in ("foodos_zip_sha256", "foodos_sqlite_sha256"):
        if key in source:
            source_metadata[key] = source[key]
    observations = []
    values = []
    for code, field in sorted(fields.items()):
        values.append(_value(code, field, profile))
        observations.append(
            {
                **source_metadata,
                "nutrient_code": code,
                "amount": field["amount"],
                "unit": field["unit"],
                "source_unit": field["source_unit"],
                "source_row_id": field["source_row_id"],
                "source_nutrient_id": field["source_nutrient_id"],
                "primary_lexeme": field["primary_lexeme"],
                "qualifiers": field["qualifiers"],
                "source_locator": field["source_locator"],
                "method_code": field["method_code"],
                "derivation_id": field["derivation_id"],
            }
        )

    return ReviewedNutritionPublicationBundle(
        ingredient=ingredient,
        profile=profile,
        vector=ReviewedNutrientVectorSpec(
            registry_version=REGISTRY_V2,
            values=tuple(values),
            observations_json=canonical_json(observations),
            value_count=len(values),
            value_sha256=value_set_digest([asdict(value) for value in values]),
        ),
        atomic_composition=ReviewedAtomicCompositionSpec(
            version=1,
            input_state=MassState.INPUT,
            provenance=CompositionProvenance(
                source=profile.source_name,
                source_version=profile.source_version,
                evidence_reference=f"{source['archive_url']}#food.csv/fdc_id={profile.source_id};receipt-sha256={source['source_receipt_sha256']}",
                review_reference="docs/family-food/scientific-data-authority-2026-12-04.md",
            ),
        ),
    )
