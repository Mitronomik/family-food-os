"""Approved current recipe rows and source identities from #404."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

from app.services.declared_macros import project_current
from app.services.nutrition_publication import NutritionPublicationConflictError

ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / "data/curation/fic-milk-beef"
RECEIPT = ROOT / "docs/family-food/fic-nutrition-license-receipt.md"
MILK = "MILK_2_5"
BEEF = "BEEF_CATEGORY_1_RAW"
SOURCE_VERSION = "snapshot-2026-09-20-155107ddb381c147"
SOURCE_CODES = {MILK: "928", BEEF: "18"}
REVIEW = "docs/family-food/fic-milk-beef-input-contract.md"
PRODUCTS = {
    MILK: ("Молоко 2,5%", "dairy"),
    BEEF: ("Говядина I категории, сырая", "meat"),
}
ROWS_SHA = "1c73abc11e7b94e08dadf8f4283a0dee9dba924deb13686cb9ade344f165a653"
README_SHA = "3eee44cc3debfabc5cd6201b3847b92066e97847e48c31e6bfeb203b0f8b98ec"
RECEIPT_SHA = "8373beb545149d8828d0e1bd321ec5fee9a90f65d3992371f4ba40cd74858a7c"


def checked_bytes(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Изменилась проверенная выписка ФИЦ ({path.name}).")
    return raw


def approved_rows():
    checked_bytes(RECEIPT, RECEIPT_SHA)
    checked_bytes(PACKAGE / "README.md", README_SHA)
    rows = json.loads(checked_bytes(PACKAGE / "rows.json", ROWS_SHA))
    return frozenset(
        (code, version, seed, position, food, Decimal(net))
        for code, version, seed, position, food, net in rows
    )


def require_prepared_catalogue(scope, nutrition, pins):
    """Verify all current portions, including MR v3's sealed mineral predecessor."""
    message = "Нужны все три публикации готовых порций DC4."
    active = {r.canonical_code: r for r in scope.recipes.list_all() if r.is_active}
    if not pins or active.keys() != pins.keys():
        raise NutritionPublicationConflictError(message)
    for recipe in active.values():
        detail = scope.versions.get_current_verified(recipe.id)
        if detail is None:
            raise NutritionPublicationConflictError(message)
        try:
            profile = nutrition.prepared_canonical_nutrition_in_scope(
                scope, detail.version.id
            )
            portion = project_current(scope, detail, profile, pins)
        except (ValueError, ArithmeticError, LookupError) as exc:
            raise NutritionPublicationConflictError(message) from exc
        if portion is None:
            raise NutritionPublicationConflictError(message)
