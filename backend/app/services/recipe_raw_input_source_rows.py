"""Resolve a #374 FNS source row and its independently current PR6 mass assessment."""

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
from uuid import UUID

from app.domain.nutrition import _row_mass
from app.services.food_recipes import (
    TrustedRecipeIngredientSeed,
    TrustedRecipeSeed,
    TrustedRecipeVersionSeed,
    trusted_recipe_seed_matches,
)

_DATA = Path(__file__).resolve().parents[3] / "data"
_B1_MANIFEST_SHA = "df5f8873e65e8f97205d21de4beb2c8ef84db23d03211fd86b8daed6c9ccf9db"
_PR4_RIGHTS_SHA = "73b8923329ac23c5c434d9b452a5a404d72ea518b3f2772f91a72811de25486b"
_APRIL_EXTRACT_SHA = "398d36cf901bed5701ded3dc7a8bd40e7bc03c3e995867d1b5930e09e0af5535"
# Same independently reproduced public food.csv projection in both accepted releases.
FOOD_ROWS_SHA256 = "fcac8c167ff8fbd22db5a6bb5e405e13735f84c08d19147ad15587b08a23df28"

# The edition witness remains reproducible when one recipe row loses admission.
_FOOD_ROW_IDS = frozenset({"2258586", "2258590", "2346407", "2346408"})

# Each PDF and position identifies the exact reviewed form, including its source
# wording. A shared FoodIngredient, FDC or MATCH_WITH_FORM_QUALIFIER is insufficient.
_COLESLAW = "8b8caa1c689cfe967701dcab271c6f1febc2bb3c4f78338183408efd54da43e6"
_CORN = "314657ea1e58eff321c04824e6280b94ab8641b042884fae48be186efd6c46ef"
_TABBOULEH = "ef746c97415426316a78995b42a1e7f5a5d76c0078e6f006ab9940f0120cca49"
_REVIEWED_ROWS = {
    (_COLESLAW, 7): 2346407,
    (_COLESLAW, 8): 2346408,
    (_COLESLAW, 9): 2258586,
    (_CORN, 6): 2258586,
    (_TABBOULEH, 9): 2258590,
}


class RawRowUnavailable(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class VerifiedRawRow:
    food_ingredient_id: UUID
    fdc_id: int
    mass_g: Decimal
    assessment_id: UUID
    april_profile_id: UUID
    source_document_sha256: str
    source_row_reference: str
    review_version: int


@lru_cache(maxsize=5)
def _verified_json(raw: bytes, digest: str) -> dict:
    if hashlib.sha256(raw).hexdigest() != digest:
        raise RawRowUnavailable("RAW_SOURCE_PACKAGE_CHANGED")
    return json.loads(raw)


def _load(relative: str, digest: str) -> dict:
    try:
        # Verify the bytes in hand. A changed file cannot reuse a cached parse.
        return _verified_json((_DATA / relative).read_bytes(), digest)
    except OSError as exc:
        raise RawRowUnavailable("RAW_SOURCE_PACKAGE_UNAVAILABLE") from exc


def _source_records(recipe_code: str, position: int, fdc_id: int):
    manifest = _load("seed/nutrition_measure_evidence/manifest.json", _B1_MANIFEST_SHA)
    recipes = _load(
        "seed/recipes/recipes.json",
        manifest["production_input_sha256"]["data/seed/recipes/recipes.json"],
    )
    assessments = _load(
        "seed/nutrition_measure_evidence/assessments.json",
        manifest["payload_sha256"]["assessments.json"],
    )
    rights = _load("seed/recipes/source-manifest.json", _PR4_RIGHTS_SHA)
    extract = _load(
        "curation/pr6-nutrient-vector-a/source-manifest.json", _APRIL_EXTRACT_SHA
    )
    foods = sorted(
        (
            food
            for source in extract["fdc_selected_extracts"]
            if source["source_data_type"] == "Foundation"
            and source["source_release"] == "2026-04-30"
            for food in source["food_rows"]
            if food["fdc_id"] in _FOOD_ROW_IDS
        ),
        key=lambda food: int(food["fdc_id"]),
    )
    raw_projection = json.dumps(
        foods, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    if hashlib.sha256(raw_projection).hexdigest() != FOOD_ROWS_SHA256:
        raise RawRowUnavailable("RAW_FOOD_IDENTITY_CHANGED")
    recipe = next(
        (r for r in recipes["recipes"] if r["canonical_code"] == recipe_code), None
    )
    if recipe is None:
        raise RawRowUnavailable("RAW_RECIPE_VERSION_CHANGED")
    version = recipe["version"]
    notice = next(
        (
            r
            for r in rights["sources"]
            if r["recipe_source_id"] == version["source_recipe_id"]
        ),
        None,
    )
    if (
        notice is None
        or notice["rights_review_status"] != "REVIEWED"
        or any(
            notice[key] != version[key]
            for key in (
                "source_document_sha256",
                "source_url",
                "source_version",
                "rights_basis",
                "rights_review_status",
            )
        )
    ):
        raise RawRowUnavailable("RAW_SOURCE_RIGHTS_UNAVAILABLE")
    review = next(
        (
            r
            for r in assessments["assessments"]
            if r["recipe_canonical_code"] == recipe_code
            and r["ingredient_position"] == position
        ),
        None,
    )
    if review is None or review["profile"]["source_id"] != str(fdc_id):
        raise RawRowUnavailable("RAW_ROW_OUTSIDE_REVIEW")
    return recipe, review


def _recipe_seed(recipe: dict) -> TrustedRecipeSeed:
    version = recipe["version"].copy()
    version["ingredients"] = tuple(
        TrustedRecipeIngredientSeed(**{**row, "quantity": Decimal(row["quantity"])})
        for row in version["ingredients"]
    )
    for key in ("base_servings", "source_original_servings"):
        version[key] = Decimal(version[key])
    for key in ("source_retrieved_at", "verified_at"):
        version[key] = datetime.fromisoformat(version[key])
    for key in ("steps", "equipment_codes"):
        version[key] = tuple(version[key])
    return TrustedRecipeSeed(
        recipe["canonical_code"],
        recipe["canonical_name"],
        TrustedRecipeVersionSeed(**version),
    )


def _verify_april_profile(current, expected, food_id: UUID) -> None:
    if (
        current is None
        or not current.is_current
        or current.food_ingredient_id != food_id
    ):
        raise RawRowUnavailable("RAW_APRIL_PROFILE_STALE")
    for key, value in expected.items():
        if value is not None and key in (
            "basis_grams",
            "kcal",
            "protein_g",
            "fat_g",
            "carbohydrates_g",
            "fiber_g",
        ):
            value = Decimal(value)
        elif key == "verified_at":
            value = datetime.fromisoformat(value)
        if getattr(current, key) != value:
            raise RawRowUnavailable("RAW_APRIL_PROFILE_STALE")


def _verified_current_mass(scope, row, review):
    assessment = scope.evidence.get_current_assessment(row.id)
    current = scope.nutrition_profiles.get_current(row.food_ingredient_id)
    _verify_april_profile(current, review["profile"], row.food_ingredient_id)
    mass, warnings = _row_mass(row, current, assessment, None)
    if warnings or mass is None or mass != Decimal(review["recipe_quantity"]):
        raise RawRowUnavailable("RAW_B1_ASSESSMENT_UNAVAILABLE")
    if (
        assessment.assessment_version != review["assessment_version"]
        or assessment.status_code != review["status_code"]
        or assessment.semantic_compatibility_code
        != review["semantic_compatibility_code"]
        or assessment.source_audit_operation != review["source_audit_operation"]
        or assessment.source_audit_key != review["source_audit_key"]
        or assessment.review_note != review["review_note"]
        or assessment.conversion_decision_code is not None
        or assessment.measure_evidence_id is not None
        or assessment.reviewed_at != datetime.fromisoformat(review["reviewed_at"])
        or assessment.created_at != datetime.fromisoformat(review["created_at"])
    ):
        raise RawRowUnavailable("RAW_B1_ASSESSMENT_CHANGED")
    return assessment, mass


def verified_raw_row(scope, recipe_version_id: UUID, row_id: UUID) -> VerifiedRawRow:
    """Resolve the current PR6 decision on its April pin inside the caller's read scope."""
    if not isinstance(recipe_version_id, UUID) or not isinstance(row_id, UUID):
        raise RawRowUnavailable("RAW_RECIPE_ROW_UNAVAILABLE")
    try:
        return _read_row(scope, recipe_version_id, row_id)
    except RawRowUnavailable:
        raise
    except (ValueError, TypeError, InvalidOperation) as exc:
        # A corrupt historic record may fail domain reconstruction before its
        # fields can be compared. Keep the refusal local to its row.
        raise RawRowUnavailable("RAW_SOURCE_RECORD_INVALID") from exc


def _read_row(scope, recipe_version_id: UUID, row_id: UUID) -> VerifiedRawRow:
    detail = scope.versions.get_detail(recipe_version_id)
    if (
        detail is None
        or detail.version.version_number != 1
        or detail.version.created_from_version_id is not None
    ):
        raise RawRowUnavailable("RAW_RECIPE_VERSION_UNAVAILABLE")
    row = next((r for r in detail.ingredients if r.id == row_id), None)
    if row is None:
        raise RawRowUnavailable("RAW_RECIPE_ROW_UNAVAILABLE")
    document = detail.version.source_document_sha256
    fdc_id = _REVIEWED_ROWS.get((document, row.position))
    if fdc_id is None:
        raise RawRowUnavailable("RAW_ROW_OUTSIDE_REVIEW")
    if scope.bindings.get(row.id) is not None:
        raise RawRowUnavailable("RAW_ROW_BINDING_CONFLICT")
    recipe, review = _source_records(detail.recipe.canonical_code, row.position, fdc_id)
    if not trusted_recipe_seed_matches(scope, detail, _recipe_seed(recipe)) or any(
        step.stage_code is not None for step in detail.steps
    ):
        raise RawRowUnavailable("RAW_RECIPE_VERSION_CHANGED")
    assessment, mass = _verified_current_mass(scope, row, review)
    return VerifiedRawRow(
        food_ingredient_id=row.food_ingredient_id,
        fdc_id=fdc_id,
        mass_g=mass,
        assessment_id=assessment.id,
        april_profile_id=assessment.nutrition_profile_id,
        source_document_sha256=document,
        source_row_reference=assessment.source_audit_key,
        review_version=assessment.assessment_version,
    )
