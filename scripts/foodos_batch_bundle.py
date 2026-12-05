"""Translate one eligible FoodOS source record into the existing publication contract."""

from dataclasses import asdict
from decimal import Decimal

from app.domain.food_composition import CompositionProvenance, MassState
from app.domain.food_ingredients import (
    MAX_KCAL,
    MAX_MACRO_GRAMS,
    NutritionObservationState,
)
from app.domain.nutrient_vector_backfill_v1 import canonical_json, value_set_digest
from app.services.nutrition_publication import (
    PublicationIngredientAction,
    ReviewedAtomicCompositionSpec,
    ReviewedIngredientSpec,
    ReviewedNutrientVectorSpec,
    ReviewedNutritionProfileSpec,
    ReviewedNutritionPublicationBundle,
    ReviewedSourceObservationSpec,
)

from scripts.foodos_publication_bundle import (
    PROFILE_FIELDS,
    REGISTRY_V2,
    VERIFIED_AT,
    _value,
)
from scripts.import_foodos_v7 import FOODOS_V7

CONTRACT = "docs/family-food/foodos-batch-catalogue-contract-2026-12-04.md"
IDENTITY_RULE = "FOODOS_V7_CATALOGUE_1"


class HeldProfile(ValueError):
    """Machine-readable reason why a scientifically usable card lacks a writable bundle."""


def build_batch_bundle(
    science: dict,
    ingredient: ReviewedIngredientSpec,
    semantic_key: str,
    *,
    proven_pair=None,
):
    card = science["card"]
    # The sealed V2 envelope requires equal source/canonical magnitudes and units.
    fields = {
        code: field
        for code, field in science["fields"].items()
        if field["mapping_status"] != "UNIT_CONVERSION_REQUIRED"
    }
    if science["source_issue"]:
        raise HeldProfile(science["source_issue"])
    if not fields:
        raise HeldProfile("NO_ACCEPTED_NUMERIC_FIELD")
    if not science["mass_evidence"] or science["mass_state"] not in (
        MassState.RAW,
        MassState.COOKED,
        MassState.DRAINED,
        MassState.INPUT,
    ):
        raise HeldProfile("UNPROVEN_ATOMIC_MASS_STATE")

    unknown = science["unknown_fields"]
    amounts = {}
    observations = []
    for name, code in {**PROFILE_FIELDS, "fiber_g": "FIBER_TOTAL_DIETARY"}.items():
        if code in fields:
            field = fields[code]
            literal = field["primary_lexeme"]
            amount = Decimal(literal)
            maximum = MAX_KCAL if name == "kcal" else MAX_MACRO_GRAMS
            if amount > maximum:
                raise HeldProfile("LEGACY_PROJECTION_OUT_OF_RANGE")
            amounts[name] = amount
            observations.append(
                ReviewedSourceObservationSpec(
                    name,
                    NutritionObservationState.VALUE,
                    literal,
                    field["method_code"],
                    field["source_locator"],
                )
            )
        else:
            amounts[name] = None
            if evidence := unknown.get(code):
                state = NutritionObservationState(evidence["state"].lower())
                if state == NutritionObservationState.VALUE:
                    raise HeldProfile("UNRESOLVED_PROFILE_FIELD")
                observations.append(
                    ReviewedSourceObservationSpec(
                        name,
                        state,
                        evidence["source_literal"],
                        evidence["method_reference"],
                        evidence["source_locator"],
                    )
                )
            elif name != "fiber_g":
                raise HeldProfile("UNRESOLVED_PROFILE_FIELD")
    profile = ReviewedNutritionProfileSpec(
        **amounts,
        basis_grams=Decimal(100),
        source_name="USDA_FDC",
        source_id=str(card["fdc_id"]),
        source_version=f"{science['edition']}@sha256:{science['release_sha256']}",
        source_data_type=science["source_data_type"],
        verified_at=VERIFIED_AT,
        estimated=None,
        observations=tuple(observations),
    )
    facts = {
        "food_code": ingredient.canonical_code,
        "item_id": card["item_id"],
        "fdc_id": card["fdc_id"],
        "identity_rule": IDENTITY_RULE,
        "catalogue_policy_revision": "f94d30f6fb43c75d96342117c259917541fd33b9",
        "identity_action": PublicationIngredientAction(ingredient.action).value,
        "source_use_policy": "docs/family-food/scientific-data-authority-2026-12-04.md",
        "semantic_key": semantic_key,
        "ndb": science["ndb"],
        "edition": science["edition"],
        "source_data_type": science["source_data_type"],
        "release_id": card["release_id"],
        "release_sha256": science["release_sha256"],
        "archive_url": science["archive_url"],
        "source_url": card["source_url"],
        "foodos_zip_sha256": FOODOS_V7.zip_sha256,
        "foodos_sqlite_sha256": FOODOS_V7.sqlite_sha256,
        "composition_basis": card["composition_basis"],
        "mass_state": science["mass_state"],
        "mass_evidence": science["mass_evidence"],
    }
    if proven_pair is not None:
        facts["proven_pair"] = proven_pair
        facts["identity_rule"] = proven_pair["rule"]
        facts["catalogue_policy_revision"] = "7c87eb2067662e807c3db4cb256a0dcd4225e394"
    values = tuple(
        _value(code, field, profile) for code, field in sorted(fields.items())
    )
    return ReviewedNutritionPublicationBundle(
        ingredient=ingredient,
        profile=profile,
        vector=ReviewedNutrientVectorSpec(
            registry_version=REGISTRY_V2,
            values=values,
            value_count=len(values),
            value_sha256=value_set_digest([asdict(value) for value in values]),
            observations_json=canonical_json(
                [
                    {**facts, **field, "nutrient_code": code}
                    for code, field in sorted(fields.items())
                ]
            ),
        ),
        atomic_composition=ReviewedAtomicCompositionSpec(
            version=1,
            input_state=MassState(science["mass_state"]),
            provenance=CompositionProvenance(
                source=profile.source_name,
                source_version=profile.source_version,
                evidence_reference=f"{science['archive_url']}#food.csv/fdc_id={profile.source_id}",
                review_reference=CONTRACT,
            ),
        ),
    )
