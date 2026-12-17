"""Verified FIC inputs for current prepared recipes, before processing.
Данные о химическом составе продуктов предоставлены ФГБУН «ФИЦ питания и биотехнологии» (база «Химический состав пищевых продуктов, используемых в Российской Федерации»).
https://ion.ru/nauka/baza-dannykh-khimicheskogo-sostava/1-1-baza-dannykh/1.1_baza%20dannih.html
"""

import hashlib
import json
from dataclasses import asdict, dataclass
from decimal import Decimal, localcontext
from functools import lru_cache, partial
from uuid import UUID

from app.domain.food_composition import (
    CompositionKind,
    MassState,
    calculation_context,
    exact_product,
)
from app.domain.nutrient_vector_backfill_v1 import value_set_digest
from app.domain.recipe_nutrition_v2 import (
    NUTRIENT_CODES,
    REGISTRY_VERSION,
    CanonicalPreparedRecipeVersionNutrition,
)
from app.services import fic_milk_beef as pair
from app.services.declared_macros import DeclaredPortion, load_portions, project_current
from app.services.food_composition import ApplicabilityAwareCompositionCalculator
from app.services.recipe_raw_input_science import registry_definitions

BUTTER = "BUTTER_PEASANT_72_5_UNSALTED"
ONION = "ONION_BULB_FRESH"

# Hash the stable content of the reviewed publications, never local database IDs.
_PUBLICATIONS = {
    pair.MILK: "6b6526f696f772e287c798d68677fd15a0947a01d9886612092a9042505099d3",
    pair.BEEF: "d0eeeaf1c2fc01c91d96fdee4ccecd3f6a83e79e039f5a606cb708bdd258cf4b",
    BUTTER: "c9cbcbf547c0c528e7f6338c5303481e46cac3a0c4de71bc0033f694f7be2cc0",
    ONION: "b401bca0856b0e18da7b9e0b8e297e2830cb1338907a348a40b21230522bbad8",
}
# Recipe identity, steps, ingredient order and weights are pinned by project_current.
_BUTTER_USE = {
    ("MR2019_1_16_POTATO_SPLIT_PEA_SOUP", 3): "VEGETABLES",
    ("MR2019_1_3_LENINGRAD_RASSOLNIK_SOUR_CREAM", 8): "VEGETABLES",
    ("MR2019_1_4_OAT_VEGETABLE_SOUP_SOUR_CREAM", 6): "VEGETABLES",
    ("MR2019_2_11_BEEF_VEGETABLE_RAGOUT", 4): "VEGETABLES",
    ("MR2019_2_15_STEAMED_CHICKEN_SOUFFLE", 6): "GREASE_ONLY",
    ("MR2019_2_9_STEAMED_BEEF_ROLL_OMELET", 7): "MIX",
    ("MR2019_6_9_VERMICELLI_HARD_CHEESE", 5): "AFTER_DRAIN",
}


@dataclass(frozen=True)
class IngredientInput:
    version_id: UUID
    ingredient_id: UUID
    position: int
    food: str
    mass_g: Decimal
    purpose: str
    composition_id: UUID
    profile_id: UUID
    source_id: str
    source_version: str
    seal: str
    amounts: tuple[tuple[str, str, Decimal | None], ...]


@dataclass(frozen=True)
class PreparedBreakdown:
    prepared: CanonicalPreparedRecipeVersionNutrition
    declared: DeclaredPortion | None
    ingredient_inputs: tuple[IngredientInput, ...]


def _signature(profile, observations, observations_json, seal, provenance):
    amounts = [
        profile.kcal,
        profile.protein_g,
        profile.fat_g,
        profile.carbohydrates_g,
        profile.fiber_g,
    ]
    fields = (
        profile.source_name,
        profile.source_version,
        profile.source_id,
        profile.source_data_type,
        profile.estimated,
        profile.verified_at.isoformat() if profile.verified_at else None,
        [None if x is None else format(x.normalize(), "f") for x in amounts],
        sorted(
            (
                x.source_field,
                x.state.value,
                x.source_literal,
                x.method_reference,
                x.source_locator,
            )
            for x in observations
        ),
        observations_json,
        seal,
        asdict(provenance),
    )
    return hashlib.sha256(
        json.dumps(fields, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _atomic(definitions, scope, food):
    if scope.nutrition_profiles.get_current(food.id) is not None:
        return None
    node = scope.compositions.find_version(food.id, 1)
    if (
        node is None
        or node.version != 1
        or node.kind is not CompositionKind.ATOMIC
        or node.input_state is not MassState.INPUT
        or node.nodes
        or node.steps
        or node.food_ingredient_id != food.id
        or scope.compositions.atomic_ids_for_profile(node.profile_id) != (node.id,)
    ):
        return None
    vector = scope.nutrient_vectors.get(node.profile_id)
    p = vector.profile
    if (
        p.id != node.profile_id
        or p.food_ingredient_id != food.id
        or p.is_current
        or p.basis_grams != 100
        or vector.registry_version != REGISTRY_VERSION
    ):
        return None
    seal = value_set_digest(
        [
            {
                "nutrient_code": z.definition.code,
                "amount": z.amount,
                "provenance_json": z.provenance.evidence_json,
            }
            for z in vector.values
        ]
    )
    if (
        _signature(
            p,
            scope.nutrition_profiles.list_observations(p.id),
            vector.observations_json,
            seal,
            node.provenance,
        )
        != _PUBLICATIONS[food.canonical_code]
    ):
        return None
    result = ApplicabilityAwareCompositionCalculator(
        scope.compositions, scope.nutrient_vectors, scope.nutrient_registry
    ).calculate(
        node.id, registry_version=REGISTRY_VERSION, nutrient_codes=NUTRIENT_CODES
    )
    if (
        result.root_version_id != node.id
        or result.input_mass_g != 100
        or result.output_mass_g != 100
        or len(result.stages) != 1
        or result.stages[0].transformation_id is not None
        or result.output_mass_state is not MassState.INPUT
        or {n.definition.code: n.definition for n in result.nutrients}
        != {d.code: d for d in definitions}
    ):
        return None
    known = {z.definition.code: z.amount for z in vector.values}
    if dict(result.stages[0].amounts) != {
        d.code: known.get(d.code) for d in definitions
    }:
        return None
    return (
        node.id,
        p,
        seal,
        tuple((d.code, d.unit, known.get(d.code)) for d in definitions),
    )


def _pair_present(scope):
    # Reject a lone publication. Verify each member separately in _atomic so
    # a broken vector cannot invalidate its independent sibling.
    for code, source_id in pair.SOURCE_CODES.items():
        item = scope.food_ingredients.get_by_code(code)
        if item is None:
            return False
        profile = scope.nutrition_profiles.get_by_provenance(
            item.id, "FIC_RU_NUT_DB", source_id, pair.SOURCE_VERSION
        )
        if profile is None or profile.food_ingredient_id != item.id:
            return False
        node = scope.compositions.find_version(item.id, 1)
        if (
            node is None
            or node.kind is not CompositionKind.ATOMIC
            or node.food_ingredient_id != item.id
            or node.profile_id != profile.id
            or node.provenance.source != profile.source_name
            or node.provenance.source_version != pair.SOURCE_VERSION
            or node.provenance.review_reference != pair.REVIEW
            or scope.compositions.atomic_ids_for_profile(profile.id) != (node.id,)
        ):
            return False
    return True


def _inputs(scope, detail, resolve, allowed, seed, present):
    for row in detail.ingredients:
        food = scope.food_ingredients.get(row.food_ingredient_id)
        if food is None or food.canonical_code not in _PUBLICATIONS:
            continue
        try:
            if food.canonical_code in pair.PRODUCTS:
                target = (
                    detail.recipe.canonical_code,
                    detail.version.version_number,
                    seed,
                    row.position,
                    food.canonical_code,
                    row.quantity,
                )
                if (
                    target not in allowed
                    or (food.canonical_name, food.category_code)
                    != pair.PRODUCTS[food.canonical_code]
                    or not present(scope)
                ):
                    continue
            if scope.bindings.get(row.id) is not None:
                continue
            with localcontext(calculation_context()):
                atomic = resolve(scope, food)
                if atomic is None:
                    continue
                composition_id, p, seal, values = atomic
                amounts = tuple(
                    (
                        code,
                        unit,
                        None if v is None else exact_product(v, row.quantity) / 100,
                    )
                    for code, unit, v in values
                )
        except (ValueError, TypeError, ArithmeticError, LookupError, OSError):
            # Invalid optional evidence cannot invalidate a verified prepared portion.
            continue
        key = (detail.recipe.canonical_code, row.position)
        purpose = (
            _BUTTER_USE.get(key, "INPUT_ONLY")
            if food.canonical_code == BUTTER
            else "INPUT_ONLY"
        )
        yield IngredientInput(
            detail.version.id,
            row.id,
            row.position,
            food.canonical_code,
            row.quantity,
            purpose,
            composition_id,
            p.id,
            p.source_id,
            p.source_version,
            seal,
            amounts,
        )


class PreparedRecipeReader:
    """Load verified assets before the read. All database reads use the caller's snapshot."""

    def __init__(self, nutrition):
        self._nutrition = nutrition
        self._pins = load_portions()
        # One reader per assessment. Single-use scope identity is part of the key.
        try:
            definitions = registry_definitions() if self._pins else ()
        except (ValueError, TypeError, ArithmeticError, LookupError, OSError):
            definitions = ()
        try:
            self._allowed = pair.approved_rows() if definitions else frozenset()
        except (OSError, ValueError):
            self._allowed = frozenset()
        self._present = lru_cache(maxsize=1)(_pair_present)
        self._resolve = (
            lru_cache(maxsize=len(_PUBLICATIONS))(partial(_atomic, definitions))
            if definitions
            else None
        )

    @property
    def recipe_codes(self):
        return tuple(self._pins)

    def in_scope(self, scope, detail) -> PreparedBreakdown:
        profile = self._nutrition.prepared_canonical_nutrition_in_scope(
            scope, detail.version.id
        )
        portion = project_current(scope, detail, profile, self._pins)
        if (
            portion is None
            or scope.versions.get_current_verified(detail.recipe.id) != detail
        ):
            return PreparedBreakdown(profile, None, ())
        inputs = (
            tuple(
                _inputs(
                    scope,
                    detail,
                    self._resolve,
                    self._allowed,
                    self._pins[detail.recipe.canonical_code].seed,
                    self._present,
                )
            )
            if self._resolve
            else ()
        )
        return PreparedBreakdown(profile, portion, inputs)
