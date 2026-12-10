"""Read the source-qualified contribution of weighed RAW ingredients under #374."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from app.domain.food_composition import (
    CompositionUnavailableError,
    MassState,
    exact_product,
)
from app.domain.nutrient_vector import NutrientVectorUnavailableError
from app.domain.recipe_nutrition_v2 import (
    COMPOSITION_CALCULATION_VERSION,
    NUTRIENT_CODES,
    REGISTRY_VERSION,
)
from app.services.food_composition import ApplicabilityAwareCompositionCalculator
from app.services.recipe_nutrition_v2_contracts import RecipeNutritionV2ReadScope
from app.services.recipe_raw_input_science import (
    RawScienceUnavailable,
    verified_raw_vector,
)
from app.services.recipe_raw_input_source_rows import (
    RawRowUnavailable,
    verified_raw_row,
)

RULE_VERSION = "PR4_FNS_FOUNDATION_RAW_INPUT_V1"


@dataclass(frozen=True)
class RawInputPin:
    recipe_version_id: UUID
    recipe_ingredient_id: UUID
    composition_version_id: UUID

    def __post_init__(self):
        if not all(
            isinstance(value, UUID)
            for value in (
                self.recipe_version_id,
                self.recipe_ingredient_id,
                self.composition_version_id,
            )
        ):
            raise TypeError("Для строки сырья требуются три идентификатора UUID.")


@dataclass(frozen=True)
class RawInputNutrient:
    code: str
    unit: str
    amount: Decimal | None


@dataclass(frozen=True)
class RawInputOrigin:
    source_row_reference: str
    source_document_sha256: str
    assessment_id: UUID
    review_version: int
    april_profile_id: UUID
    food_ingredient_id: UUID
    fdc_id: int
    source_version: str
    evidence_digest: str
    rule_version: str = RULE_VERSION
    registry_version: str = REGISTRY_VERSION
    calculation_version: str = COMPOSITION_CALCULATION_VERSION
    mass_state: MassState = MassState.RAW


@dataclass(frozen=True)
class RawInputContribution:
    pins: RawInputPin
    reason: str | None = None
    mass_g: Decimal | None = None
    profile_id: UUID | None = None
    nutrients: tuple[RawInputNutrient, ...] = ()
    origin: RawInputOrigin | None = None

    @property
    def status(self) -> str:
        return "CONFIRMED" if self.origin is not None else "HELD"


def _confirmed(scope, calculator, pin, codes):
    row = verified_raw_row(scope, pin.recipe_version_id, pin.recipe_ingredient_id)
    science = verified_raw_vector(
        scope, pin.composition_version_id, row.food_ingredient_id, row.fdc_id
    )
    result = calculator.calculate(
        pin.composition_version_id,
        registry_version=REGISTRY_VERSION,
        nutrient_codes=codes,
    )
    if (
        len(result.stages) != 1
        or result.root_version_id != pin.composition_version_id
        or result.calculation_version != COMPOSITION_CALCULATION_VERSION
        or result.output_mass_state != MassState.RAW
        or result.input_mass_g != 100
        or result.output_mass_g != 100
        or result.stages[0].mass_state != MassState.RAW
        or result.stages[0].mass_g != 100
        or result.stages[0].transformation_id is not None
        or result.requested_nutrient_codes != codes
    ):
        return RawInputContribution(pin, reason="RAW_INPUT_BASIS_MISMATCH")

    # An untransformed ATOMIC has a single 100 g stage. The calculator preserves
    # its exact amounts here and rounds only its display concentrations.
    amount_by_code = dict(result.stages[0].amounts)
    nutrients = []
    for nutrient in result.nutrients:
        definition = nutrient.definition
        concentration = amount_by_code[definition.code]
        amount = (
            None
            if concentration is None
            else exact_product(concentration, row.mass_g) / 100
        )
        nutrients.append(RawInputNutrient(definition.code, definition.unit, amount))

    origin = RawInputOrigin(
        source_row_reference=row.source_row_reference,
        source_document_sha256=row.source_document_sha256,
        assessment_id=row.assessment_id,
        review_version=row.review_version,
        april_profile_id=row.april_profile_id,
        food_ingredient_id=row.food_ingredient_id,
        fdc_id=row.fdc_id,
        source_version=science.source_version,
        evidence_digest=science.evidence_digest,
    )
    return RawInputContribution(
        pin,
        mass_g=row.mass_g,
        profile_id=science.profile_id,
        nutrients=tuple(nutrients),
        origin=origin,
    )


def calculate_raw_input_contributions(
    scope: RecipeNutritionV2ReadScope,
    pins: Iterable[RawInputPin],
    nutrient_codes: Iterable[str],
) -> tuple[RawInputContribution, ...]:
    codes = tuple(sorted(set(nutrient_codes)))
    if not codes or not set(codes).issubset(NUTRIENT_CODES):
        raise ValueError("Требуются коды нутриентов принятого реестра.")

    by_row: dict[tuple[UUID, UUID], RawInputPin] = {}
    conflicts: set[tuple[UUID, UUID]] = set()
    for pin in pins:
        key = (pin.recipe_version_id, pin.recipe_ingredient_id)
        if by_row.setdefault(key, pin) != pin:
            conflicts.add(key)

    calculator = ApplicabilityAwareCompositionCalculator(
        scope.compositions, scope.nutrient_vectors, scope.nutrient_registry
    )
    results = []
    for key, pin in by_row.items():
        if key in conflicts:
            results.append(
                RawInputContribution(pin, reason="CONFLICTING_COMPOSITION_PINS")
            )
            continue
        try:
            contribution = _confirmed(scope, calculator, pin, codes)
        except (RawRowUnavailable, RawScienceUnavailable) as exc:
            contribution = RawInputContribution(pin, reason=exc.code)
        except (CompositionUnavailableError, NutrientVectorUnavailableError):
            contribution = RawInputContribution(
                pin, reason="RAW_INPUT_COMPOSITION_UNAVAILABLE"
            )
        results.append(contribution)
    return tuple(results)
