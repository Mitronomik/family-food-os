"""Driver-independent Step 10-A Recipe Nutrition V2 persistence ports."""

import json
from types import TracebackType
from typing import TYPE_CHECKING, Protocol, Self
from uuid import UUID

from app.domain.food_composition import FoodCompositionVersion
from app.domain.food_ingredients import FoodIngredient
from app.domain.food_recipes import Recipe, RecipeVersion, RecipeVersionDetail
from app.domain.nutrient_vector_backfill_v1 import value_set_digest
from app.domain.recipe_nutrition_v2 import (
    PreparedRecipeNutrientValue,
    PreparedRecipeNutritionAuthority,
    RecipeIngredientCompositionBinding,
)
from app.services.food_composition_contracts import CompositionReader
from app.services.nutrient_vector_contracts import (
    NutrientRegistryReader,
    NutrientVectorReader,
)
from app.services.nutrition_contracts import NutritionProfileReader
from app.services.nutrition_evidence_contracts import NutritionEvidenceReader

if TYPE_CHECKING:
    from app.services.recipe_nutrition_v2 import ReviewedPreparedRecipeNutritionSpec


def prepared_value_provenance(
    recipe_code: str,
    source: "ReviewedPreparedRecipeNutritionSpec | PreparedRecipeNutritionAuthority",
    source_id: str,
) -> str:
    """Canonical row provenance shared by publication and MR decision readback."""
    return json.dumps(
        {
            "schema_version": "R1F_PREPARED_OUTPUT_VALUE_V1",
            "recipe_code": recipe_code,
            "source_name": source.source_name,
            "source_id": source_id,
            "source_version": source.source_version,
            "source_locator": source.source_locator,
            "source_document_sha256": source.source_document_sha256,
            "review_reference": source.review_reference,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def sealed_prepared_amounts(scope, detail, authority):
    """Read the unique, internally sealed, composition-free values for one version."""
    if authority is None or authority.recipe_version_id != detail.version.id:
        return None
    if any(scope.bindings.get(row.id) is not None for row in detail.ingredients):
        return None
    values = scope.prepared.list_values(detail.version.id)
    provenance = prepared_value_provenance(
        detail.recipe.canonical_code, authority, authority.source_id
    )
    if len(values) != authority.value_count or any(
        v.recipe_version_id != detail.version.id or v.provenance_json != provenance
        for v in values
    ):
        return None
    rows = tuple(
        {
            "nutrient_code": v.nutrient_code,
            "amount": v.amount,
            "provenance_json": v.provenance_json,
        }
        for v in values
    )
    if value_set_digest(rows) != authority.value_sha256:
        return None
    return {v.nutrient_code: v.amount for v in values}


class RecipeNutritionV2RecipeReader(Protocol):
    def list_all(self) -> list[Recipe]: ...

    def get_by_code(self, canonical_code: str) -> Recipe | None: ...


class RecipeNutritionV2VersionReader(Protocol):
    def get_current_verified(self, recipe_id: UUID) -> RecipeVersionDetail | None: ...

    def list_for_recipe(self, recipe_id: UUID) -> list[RecipeVersion]: ...

    def get_detail(self, version_id: UUID) -> RecipeVersionDetail | None: ...

    def list_by_provenance(
        self,
        recipe_id: UUID,
        source_name: str,
        source_recipe_id: str,
        source_version: str,
    ) -> list[RecipeVersionDetail]: ...


class RecipeNutritionV2FoodReader(Protocol):
    def get(self, ingredient_id: UUID) -> FoodIngredient | None: ...
    def get_by_code(self, canonical_code: str) -> FoodIngredient | None: ...


class RecipeNutritionV2CompositionReader(CompositionReader, Protocol):
    def get(self, version_id: UUID) -> FoodCompositionVersion: ...

    def atomic_ids_for_profile(self, profile_id: UUID) -> tuple[UUID, ...]: ...

    def find_version(
        self, food_ingredient_id: UUID, version: int
    ) -> FoodCompositionVersion | None: ...


class RecipeIngredientCompositionBindingRepository(Protocol):
    def get(
        self, recipe_ingredient_id: UUID
    ) -> RecipeIngredientCompositionBinding | None: ...

    def add(self, binding: RecipeIngredientCompositionBinding) -> None: ...


class PreparedRecipeNutritionRepository(Protocol):
    def get_authority(
        self, recipe_version_id: UUID
    ) -> PreparedRecipeNutritionAuthority | None: ...

    def list_values(
        self, recipe_version_id: UUID
    ) -> tuple[PreparedRecipeNutrientValue, ...]: ...

    def add_values(self, values: tuple[PreparedRecipeNutrientValue, ...]) -> None: ...

    def add_authority(self, authority: PreparedRecipeNutritionAuthority) -> None: ...


class RecipeNutritionV2ReadScope(Protocol):
    @property
    def evidence(self) -> NutritionEvidenceReader: ...

    @property
    def nutrition_profiles(self) -> NutritionProfileReader: ...

    @property
    def recipes(self) -> RecipeNutritionV2RecipeReader: ...

    @property
    def versions(self) -> RecipeNutritionV2VersionReader: ...

    @property
    def food_ingredients(self) -> RecipeNutritionV2FoodReader: ...

    @property
    def compositions(self) -> RecipeNutritionV2CompositionReader: ...

    @property
    def nutrient_vectors(self) -> NutrientVectorReader: ...

    @property
    def nutrient_registry(self) -> NutrientRegistryReader: ...

    @property
    def bindings(self) -> RecipeIngredientCompositionBindingRepository: ...

    @property
    def prepared(self) -> PreparedRecipeNutritionRepository: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None: ...


class RecipeNutritionV2UnitOfWork(RecipeNutritionV2ReadScope, Protocol):
    def is_fresh_recipe_head(self, recipe_id: UUID, version_id: UUID) -> bool: ...

    def protect_new_inactive_root(self, recipe_id: UUID, version_id: UUID) -> bool: ...

    def commit(self) -> None: ...
    def rollback(self) -> None: ...


class RecipeNutritionV2PersistenceError(RuntimeError):
    """Stable persistence-boundary failure for Step 10-A."""


class RecipeNutritionV2PersistenceConflictError(RecipeNutritionV2PersistenceError):
    """Immutable binding conflicts with persisted authority."""
