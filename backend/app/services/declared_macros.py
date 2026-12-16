"""Source-declared prepared portions. Never a V2 nutrient vector."""

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal, localcontext
from pathlib import Path
from types import MappingProxyType
from uuid import UUID

from app.domain.food_composition import calculation_context
from app.domain.food_recipes import RightsReviewStatus, VerificationStatus
from app.domain.recipe_nutrition_v2 import CanonicalPreparedRecipeVersionNutrition
from app.services.food_recipes import _fixture_persisted_seed
from app.services.mr_prepared_mineral_decisions import seed_digest, source_metadata_digest
from app.services.pr10_ff_typed_ids import FixtureIdentityError
from app.services.recipe_nutrition_v2 import RecipeNutritionV2UnavailableError

PACKAGE = Path(__file__).resolve().parents[3] / "data/curation/declared-macros-v1"
PORTIONS_SHA = "b36655788c9447e172cb9c8f4a0a6cc63f3efead80e5b692afa5d410dc001a2b"
FIELDS = ("kcal", "protein", "fat", "carbohydrates")
UNITS = ("kcal", "g", "g", "g")


@dataclass(frozen=True)
class Declaration:
    field: str
    unit: str
    lexeme: str
    amount: Decimal | None
    hold: str | None
    printed_sum: Decimal | None
    rounding_budget: Decimal | None
    printed_minus_declared: Decimal | None
    method: str = "PUBLISHER_DECLARED_METHOD_UNSPECIFIED"


@dataclass(frozen=True)
class DeclaredPortion:
    recipe_version_id: UUID
    recipe_code: str
    version_number: int
    source: str
    edition: str
    locator: str
    card_sha: str | None
    output_g: Decimal
    fields: tuple[Declaration, ...]
    package_sha: str = PORTIONS_SHA

    def at(self, servings: Decimal) -> tuple[Decimal | None, ...]:
        """Scale only accepted fields, keeping the original portion immutable."""
        if (
            not isinstance(servings, Decimal)
            or not servings.is_finite()
            or servings <= 0
        ):
            raise ValueError("Нужно положительное число порций.")
        with localcontext(calculation_context()):
            return tuple(
                None if x.amount is None else x.amount * servings for x in self.fields
            )


def _unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Повтор записи в выписке.")
    return result


def pinned_json(path, digest, count):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Изменилась редакция выписки.")
    data = json.loads(raw, object_pairs_hook=_unique)
    if not isinstance(data, dict) or len(data) != count:
        raise ValueError("Изменился состав выписки.")
    return data


@dataclass(frozen=True)
class _Pin:
    source: str
    edition: str
    version: int
    output_g: Decimal
    seed: str
    metadata: str
    values: str
    locator: str
    fields: tuple[Declaration, ...]
    card_sha: str | None = None


def _pin(
    lexemes, printed_sums=None, rounding=None, hold=None, *, output_g, **identity
):
    fields = []
    for field, unit, lexeme, total, budget in zip(
        FIELDS,
        UNITS,
        lexemes,
        printed_sums if printed_sums is not None else (None,) * 4,
        rounding if rounding is not None else (None,) * 4,
        strict=True,
    ):
        value = Decimal(lexeme.replace(",", "."))
        reason = None if hold == "CARB_ZERO" and field != "carbohydrates" else hold
        if (
            not value.is_finite()
            or value < 0
            or (value == 0) != (reason == "CARB_ZERO")
        ):
            raise ValueError("Недопустимое значение в выписке.")
        delta = None
        if total is not None:
            total, budget = Decimal(total), Decimal(budget)
            delta = total - value
            if abs(delta) > budget:
                raise ValueError("Итог вне точности печати.")
        fields.append(
            Declaration(
                field, unit, lexeme, None if reason else value, reason, total, budget, delta
            )
        )
    return _Pin(**identity, output_g=Decimal(output_g), fields=tuple(fields))


def load_portions():
    """Called before opening the snapshot. The byte pin fixes keys and column order."""
    try:
        data = pinned_json(PACKAGE / "portions.json", PORTIONS_SHA, 51)
        with localcontext(calculation_context()):
            return MappingProxyType({code: _pin(**row) for code, row in data.items()})
    except (OSError, ValueError, TypeError, ArithmeticError):
        return MappingProxyType({})


def project_current(scope, detail, profile, pins) -> DeclaredPortion | None:
    """Caller supplies the current verified detail and canonical result of the same read."""
    recipe, version = detail.recipe, detail.version
    pin = pins.get(recipe.canonical_code)
    if (
        pin is None
        or not isinstance(profile, CanonicalPreparedRecipeVersionNutrition)
        or profile.recipe_version_id != version.id
        or not recipe.is_active
        or version.recipe_id != recipe.id
        or version.version_number != pin.version
        or version.verification_status is not VerificationStatus.SOURCE_VERIFIED
        or version.rights_review_status is not RightsReviewStatus.REVIEWED
        or version.base_servings != 1
        or version.source_output_g != pin.output_g
        or version.source_document_sha256 != pin.edition
        or version.source_recipe_id != pin.source
        or any(x.stage_code is not None for x in detail.steps)
        or any(
            x.position != n or x.recipe_version_id != version.id
            for rows in (detail.ingredients, detail.steps)
            for n, x in enumerate(rows, 1)
        )
        or any(
            x.optional or x.unit.value != "g" or x.quantity <= 0
            for x in detail.ingredients
        )
    ):
        return None
    authority = scope.prepared.get_authority(version.id)
    if (
        authority is None
        or authority.value_sha256 != pin.values
        or source_metadata_digest(authority) != pin.metadata
    ):
        return None
    for row in detail.ingredients:
        food = scope.food_ingredients.get(row.food_ingredient_id)
        if food is None or not food.is_active or food.default_unit != row.unit:
            return None
    try:
        if seed_digest(_fixture_persisted_seed(scope, detail)) != pin.seed:
            return None
    except (FixtureIdentityError, ValueError, ArithmeticError):
        return None
    for code, field in (("ENERGY_KCAL", pin.fields[0]), ("FAT_TOTAL", pin.fields[2])):
        amount = profile.per_serving_amount(code)
        if amount is None and code == "FAT_TOTAL":
            continue
        if amount != Decimal(field.lexeme.replace(",", ".")):
            return None
    return DeclaredPortion(
        version.id,
        recipe.canonical_code,
        pin.version,
        pin.source,
        pin.edition,
        pin.locator,
        pin.card_sha,
        pin.output_g,
        pin.fields,
    )


class DeclaredRecipeNutrition:
    """Compose the pinned V2 reader without changing its historical implementation."""

    def __init__(self, read_scope_factory, nutrition):
        self._read_scope_factory = read_scope_factory
        self._nutrition = nutrition

    def declared_portion(self, recipe_version_id: UUID) -> DeclaredPortion | None:
        pins = load_portions()
        if not pins:
            return None
        with self._read_scope_factory() as scope:
            detail = scope.versions.get_detail(recipe_version_id)
            if detail is None or detail.recipe.canonical_code not in pins:
                return None
            current = scope.versions.get_current_verified(detail.recipe.id)
            if current is None or current.version.id != recipe_version_id:
                return None
            try:
                profile = self._nutrition.prepared_canonical_nutrition_in_scope(
                    scope, recipe_version_id
                )
            except RecipeNutritionV2UnavailableError:
                return None
            return project_current(scope, current, profile, pins)
