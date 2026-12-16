"""Pinned Nutrition for an unchanged edible form. Admission is checked separately."""

from dataclasses import dataclass
from decimal import Decimal, DecimalException, Inexact, Rounded, localcontext
from uuid import UUID

from app.domain.food_composition import (
    CompositionKind,
    CompositionStatus,
    MassState,
    calculation_context,
    snapshot_digest,
)
from app.domain.nutrient_vector_backfill_v1 import REGISTRY_VERSION
from app.domain.units import UnitCode
from app.services.food_composition import CompositionCalculator
from app.services.recipe_nutrition_v2_contracts import RecipeNutritionV2ReadScope

_FIELDS = (
    ("ENERGY_KCAL", "kcal"),
    ("PROTEIN", "g"),
    ("FAT_TOTAL", "g"),
    ("CARBOHYDRATE_BY_DIFFERENCE", "g"),
    ("FIBER_TOTAL_DIETARY", "g"),
)


class ReadyFoodUnavailable(ValueError):
    """This candidate has no usable five-field contribution."""


@dataclass(frozen=True)
class ReadyFoodFacts:
    code: str
    fingerprint: str
    composition_id: UUID
    profile_id: UUID
    _per_100_g: tuple[tuple[str, str, Decimal], ...]

    def portion(self, grams: Decimal) -> tuple[tuple[str, str, Decimal], ...]:
        if type(grams) is not Decimal or not grams.is_finite() or grams <= 0:
            raise ReadyFoodUnavailable("Некорректная съедобная масса.")
        try:
            with localcontext(calculation_context()) as ctx:
                ctx.prec = len(grams.as_tuple().digits) + max(
                    len(value.as_tuple().digits) for _, _, value in self._per_100_g
                )
                ctx.traps[Inexact] = ctx.traps[Rounded] = True
                return tuple(
                    (code, unit, value * grams / 100)
                    for code, unit, value in self._per_100_g
                )
        except (DecimalException, ValueError, OverflowError):
            raise ReadyFoodUnavailable("Невозможно точно рассчитать порцию.") from None


def ready_food_facts(
    scope: RecipeNutritionV2ReadScope, food_id: UUID, version: int
) -> ReadyFoodFacts:
    """Resolve the requested version and its current profile in the caller's snapshot."""
    if (
        type(food_id) is not UUID
        or type(version) is not int
        or not 1 <= version < 2**63
    ):
        raise ReadyFoodUnavailable("Некорректная ссылка на состав продукта.")
    try:
        with localcontext(calculation_context()):
            return _read(scope, food_id, version)
    except ReadyFoodUnavailable:
        raise
    except (ValueError, KeyError, TypeError, DecimalException):
        raise ReadyFoodUnavailable("Недоступны проверенные данные продукта.") from None


def _read(scope, food_id, version):
    food = scope.food_ingredients.get(food_id)
    if (
        not food
        or food.id != food_id
        or not food.is_active
        or food.default_unit is not UnitCode.GRAM
    ):
        raise ReadyFoodUnavailable("Продукт недоступен для порционирования в граммах.")
    atom = scope.compositions.find_version(food_id, version)
    if (
        atom is None
        or atom.food_ingredient_id != food_id
        or atom.version != version
        or atom.kind is not CompositionKind.ATOMIC
        or atom.nodes
        or atom.steps
        or atom.input_state in {MassState.DISCARD, MassState.GROSS_PURCHASE}
    ):
        raise ReadyFoodUnavailable("Нет подтверждённого неизменённого состава.")
    profile = scope.nutrition_profiles.get_current(food_id)
    if (
        profile is None
        or not profile.is_current
        or profile.id != atom.profile_id
        or profile.food_ingredient_id != food_id
        or profile.basis_grams != 100
    ):
        raise ReadyFoodUnavailable(
            "Закреплённый профиль не соответствует действующему."
        )
    result = CompositionCalculator(
        scope.compositions, scope.nutrient_vectors
    ).calculate(atom.id, nutrient_codes=tuple(code for code, _ in _FIELDS))
    (evidence,) = result.atomic_evidence
    (stage,) = result.stages
    if (
        result.compositions != (atom,)
        or evidence.registry_version != REGISTRY_VERSION
        or evidence.profile_id != profile.id
        or evidence.food_ingredient_id != food_id
        or evidence.basis_grams != 100
        or stage.mass_g != 100
        or stage.mass_state is not atom.input_state
        or stage.transformation_id is not None
        or result.status is not CompositionStatus.COMPLETE
        or {(n.definition.code, n.definition.unit) for n in result.nutrients}
        != set(_FIELDS)
    ):
        raise ReadyFoodUnavailable("Неполный или несовместимый профиль на 100 г.")
    # The stage retains unrounded amounts. The full sealed evidence includes
    # non-requested values, definitions, provenance and held observations.
    amounts = dict(stage.amounts)
    fingerprint = snapshot_digest(
        (
            result.calculation_version,
            food.canonical_code,
            food.canonical_name,
            food.default_unit,
            atom,
            evidence,
            profile.source_name,
            profile.source_id,
            profile.source_version,
            profile.source_data_type,
            profile.verified_at.isoformat(),
            profile.estimated,
            profile.kcal,
            profile.protein_g,
            profile.fat_g,
            profile.carbohydrates_g,
            profile.fiber_g,
        )
    )
    return ReadyFoodFacts(
        food.canonical_code,
        fingerprint,
        atom.id,
        profile.id,
        tuple((code, unit, amounts[code]) for code, unit in _FIELDS),
    )
