"""SQLAlchemy Core Step 10-A Recipe Nutrition V2 adapters."""

from functools import cached_property
from typing import Self
from uuid import UUID

from sqlalchemy import insert, select
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.domain.food_recipes import RecipeVersionDetail
from app.domain.recipe_nutrition_v2 import (
    PreparedRecipeNutrientValue,
    PreparedRecipeNutritionAuthority,
    RecipeIngredientCompositionBinding,
)
from app.persistence.sqlalchemy_core.food_composition_repository import (
    SqlAlchemyFoodCompositionRepository,
)
from app.persistence.sqlalchemy_core.food_ingredient_repositories import (
    SqlAlchemyFoodIngredientRepository,
    SqlAlchemyFoodNutritionProfileRepository,
)
from app.persistence.sqlalchemy_core.food_recipe_repositories import (
    SqlAlchemyRecipeRepository,
    SqlAlchemyRecipeVersionRepository,
)
from app.persistence.sqlalchemy_core.nutrient_vector_repository import (
    SqlAlchemyNutrientRegistryRepository,
    SqlAlchemyNutrientVectorRepository,
)
from app.persistence.sqlalchemy_core.nutrition_evidence_repositories import (
    SqlAlchemyNutritionEvidenceRepository,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2_tables import (
    recipe_ingredient_composition_bindings_table,
    recipe_prepared_nutrient_values_table,
    recipe_prepared_nutrition_authorities_table,
)
from app.persistence.sqlalchemy_core.uow import (
    SqlAlchemyReadOnlyScope,
    SqlAlchemyUnitOfWork,
)
from app.services.recipe_nutrition_v2_contracts import (
    RecipeNutritionV2PersistenceConflictError,
    RecipeNutritionV2PersistenceError,
)


class SqlAlchemyRecipeIngredientCompositionBindingRepository:
    def __init__(self, connection) -> None:
        self._connection = connection

    def get(
        self, recipe_ingredient_id: UUID
    ) -> RecipeIngredientCompositionBinding | None:
        row = (
            self._connection.execute(
                select(recipe_ingredient_composition_bindings_table).where(
                    recipe_ingredient_composition_bindings_table.c.recipe_ingredient_id
                    == recipe_ingredient_id
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return RecipeIngredientCompositionBinding(
            recipe_ingredient_id=row["recipe_ingredient_id"],
            composition_version_id=row["composition_version_id"],
            registry_version=row["registry_version"],
            nutrient_set_version=row["nutrient_set_version"],
            composition_calculation_version=row["composition_calculation_version"],
            recipe_calculation_version=row["recipe_calculation_version"],
            created_at=row["created_at"],
        )

    def add(self, binding: RecipeIngredientCompositionBinding) -> None:
        try:
            self._connection.execute(
                insert(recipe_ingredient_composition_bindings_table).values(
                    recipe_ingredient_id=binding.recipe_ingredient_id,
                    composition_version_id=binding.composition_version_id,
                    registry_version=binding.registry_version,
                    nutrient_set_version=binding.nutrient_set_version,
                    composition_calculation_version=binding.composition_calculation_version,
                    recipe_calculation_version=binding.recipe_calculation_version,
                    created_at=binding.created_at,
                )
            )
        except IntegrityError as exc:
            raise RecipeNutritionV2PersistenceConflictError(
                "Recipe Nutrition binding conflict."
            ) from exc
        except DBAPIError as exc:
            raise RecipeNutritionV2PersistenceError(
                "Recipe Nutrition binding persistence failed."
            ) from exc


class SqlAlchemyPreparedRecipeNutritionRepository:
    def __init__(self, connection) -> None:
        self._connection = connection

    def get_authority(
        self, recipe_version_id: UUID
    ) -> PreparedRecipeNutritionAuthority | None:
        row = (
            self._connection.execute(
                select(recipe_prepared_nutrition_authorities_table).where(
                    recipe_prepared_nutrition_authorities_table.c.recipe_version_id
                    == recipe_version_id
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return PreparedRecipeNutritionAuthority(
            recipe_version_id=row["recipe_version_id"],
            registry_version=row["registry_version"],
            nutrient_set_version=row["nutrient_set_version"],
            recipe_calculation_version=row["recipe_calculation_version"],
            output_mass_g=row["output_mass_g"],
            source_name=row["source_name"],
            source_id=row["source_id"],
            source_version=row["source_version"],
            source_locator=row["source_locator"],
            source_document_sha256=row["source_document_sha256"],
            source_data_type=row["source_data_type"],
            rights_review_status=row["rights_review_status"],
            rights_basis=row["rights_basis"],
            review_reference=row["review_reference"],
            value_count=row["value_count"],
            value_sha256=row["value_sha256"],
            created_at=row["created_at"],
        )

    def list_values(
        self, recipe_version_id: UUID
    ) -> tuple[PreparedRecipeNutrientValue, ...]:
        rows = self._connection.execute(
            select(recipe_prepared_nutrient_values_table)
            .where(
                recipe_prepared_nutrient_values_table.c.recipe_version_id
                == recipe_version_id
            )
            .order_by(recipe_prepared_nutrient_values_table.c.nutrient_code)
        ).mappings()
        return tuple(
            PreparedRecipeNutrientValue(
                recipe_version_id=row["recipe_version_id"],
                registry_version=row["registry_version"],
                nutrient_code=row["nutrient_code"],
                amount=row["amount"],
                provenance_json=row["provenance_json"],
            )
            for row in rows
        )

    def add_values(self, values: tuple[PreparedRecipeNutrientValue, ...]) -> None:
        try:
            for value in values:
                self._connection.execute(
                    insert(recipe_prepared_nutrient_values_table).values(
                        recipe_version_id=value.recipe_version_id,
                        registry_version=value.registry_version,
                        nutrient_code=value.nutrient_code,
                        amount=value.amount,
                        provenance_json=value.provenance_json,
                    )
                )
        except IntegrityError as exc:
            raise RecipeNutritionV2PersistenceConflictError(
                "Prepared Recipe Nutrition value conflict."
            ) from exc
        except DBAPIError as exc:
            raise RecipeNutritionV2PersistenceError(
                "Prepared Recipe Nutrition value persistence failed."
            ) from exc

    def add_authority(self, authority: PreparedRecipeNutritionAuthority) -> None:
        try:
            self._connection.execute(
                insert(recipe_prepared_nutrition_authorities_table).values(
                    recipe_version_id=authority.recipe_version_id,
                    registry_version=authority.registry_version,
                    nutrient_set_version=authority.nutrient_set_version,
                    recipe_calculation_version=authority.recipe_calculation_version,
                    output_mass_g=authority.output_mass_g,
                    source_name=authority.source_name,
                    source_id=authority.source_id,
                    source_version=authority.source_version,
                    source_locator=authority.source_locator,
                    source_document_sha256=authority.source_document_sha256,
                    source_data_type=authority.source_data_type,
                    rights_review_status=authority.rights_review_status,
                    rights_basis=authority.rights_basis,
                    review_reference=authority.review_reference,
                    value_count=authority.value_count,
                    value_sha256=authority.value_sha256,
                    created_at=authority.created_at,
                )
            )
        except IntegrityError as exc:
            raise RecipeNutritionV2PersistenceConflictError(
                "Prepared Recipe Nutrition authority conflict."
            ) from exc
        except DBAPIError as exc:
            raise RecipeNutritionV2PersistenceError(
                "Prepared Recipe Nutrition authority persistence failed."
            ) from exc


class _Repositories:
    @property
    def evidence(self):
        return SqlAlchemyNutritionEvidenceRepository(self.adapter_connection)

    @property
    def nutrition_profiles(self):
        return SqlAlchemyFoodNutritionProfileRepository(self.adapter_connection)

    @property
    def recipes(self):
        return SqlAlchemyRecipeRepository(self.adapter_connection)

    @property
    def versions(self):
        return SqlAlchemyRecipeVersionRepository(self.adapter_connection)

    @property
    def food_ingredients(self):
        return SqlAlchemyFoodIngredientRepository(self.adapter_connection)

    @property
    def compositions(self):
        return SqlAlchemyFoodCompositionRepository(self.adapter_connection)

    @property
    def nutrient_vectors(self):
        return SqlAlchemyNutrientVectorRepository(self.adapter_connection)

    @property
    def nutrient_registry(self):
        return SqlAlchemyNutrientRegistryRepository(self.adapter_connection)

    @property
    def bindings(self):
        return SqlAlchemyRecipeIngredientCompositionBindingRepository(
            self.adapter_connection
        )

    @property
    def prepared(self):
        return SqlAlchemyPreparedRecipeNutritionRepository(self.adapter_connection)


class SqlAlchemyRecipeNutritionV2ReadScope(_Repositories, SqlAlchemyReadOnlyScope):
    def __enter__(self) -> Self:
        super().__enter__()
        return self


class _StagedRecipes(SqlAlchemyRecipeRepository):
    def __init__(self, connection: Connection) -> None:
        super().__init__(connection)
        self.inserted_inactive: set[UUID] = set()
        self.activated_here: set[UUID] = set()

    def add(self, recipe) -> None:
        super().add(recipe)
        if not recipe.is_active:
            self.inserted_inactive.add(recipe.id)

    def set_active(self, recipe_id, *, active, updated_at) -> None:
        super().set_active(recipe_id, active=active, updated_at=updated_at)
        if active:
            self.activated_here.add(recipe_id)


class _StagedRecipeVersions(SqlAlchemyRecipeVersionRepository):
    def __init__(self, connection: Connection) -> None:
        super().__init__(connection)
        self._inserted_ids: set[UUID] = set()

    def add_detail(self, detail: RecipeVersionDetail) -> None:
        super().add_detail(detail)
        self._inserted_ids.add(detail.version.id)

    def inserted_here(self, version_id: UUID) -> bool:
        return version_id in self._inserted_ids


class SqlAlchemyRecipeNutritionV2UnitOfWork(_Repositories, SqlAlchemyUnitOfWork):
    @cached_property
    def recipes(self) -> _StagedRecipes:
        return _StagedRecipes(self.adapter_connection)

    @cached_property
    def _protected_roots(self) -> dict[UUID, UUID]:
        return {}

    @cached_property
    def versions(self) -> _StagedRecipeVersions:
        return _StagedRecipeVersions(self.adapter_connection)

    def is_fresh_recipe_head(self, recipe_id: UUID, version_id: UUID) -> bool:
        # A successful aggregate INSERT already holds the SQLite writer until
        # this single-use UoW commits. An independent append cannot interleave.
        if not self.versions.inserted_here(version_id):
            return False
        head = self.versions.list_for_recipe(recipe_id)
        return bool(head and head[-1].id == version_id)

    def _is_new_inactive_root(self, recipe_id: UUID, version_id: UUID) -> bool:
        recipe = self.recipes.get(recipe_id)
        versions = self.versions.list_for_recipe(recipe_id)
        return bool(
            recipe is not None
            and not recipe.is_active
            and recipe_id in self.recipes.inserted_inactive
            and recipe_id not in self.recipes.activated_here
            and self.versions.inserted_here(version_id)
            and len(versions) == 1
            and versions[0].id == version_id
            and versions[0].version_number == 1
            and versions[0].created_from_version_id is None
        )

    def protect_new_inactive_root(self, recipe_id: UUID, version_id: UUID) -> bool:
        if not self._is_new_inactive_root(recipe_id, version_id):
            return False
        self._protected_roots[recipe_id] = version_id
        return True

    def __enter__(self) -> Self:
        super().__enter__()
        return self

    def commit(self) -> None:
        try:
            if any(
                not self._is_new_inactive_root(recipe_id, version_id)
                for recipe_id, version_id in self._protected_roots.items()
            ):
                raise RecipeNutritionV2PersistenceConflictError(
                    "School2022 V2 root must remain inactive through commit."
                )
            super().commit()
        except IntegrityError as exc:
            raise RecipeNutritionV2PersistenceConflictError(
                "Recipe Nutrition binding commit conflict."
            ) from exc
        except DBAPIError as exc:
            raise RecipeNutritionV2PersistenceError(
                "Recipe Nutrition binding commit failed."
            ) from exc

    def rollback(self) -> None:
        try:
            super().rollback()
        except DBAPIError as exc:
            raise RecipeNutritionV2PersistenceError(
                "Recipe Nutrition binding rollback failed."
            ) from exc


def create_recipe_nutrition_v2_service(engine: Engine, *, clock=None):
    from app.persistence.sqlalchemy_core.nutrition_composition import (
        create_nutrition_service,
    )
    from app.services.recipe_nutrition_v2 import RecipeNutritionV2Service

    legacy = create_nutrition_service(engine)
    return RecipeNutritionV2Service(
        lambda: SqlAlchemyRecipeNutritionV2ReadScope(engine),
        lambda: SqlAlchemyRecipeNutritionV2UnitOfWork(engine),
        legacy_recipe_nutrition=legacy.recipe_version,
        clock=clock,
    )
