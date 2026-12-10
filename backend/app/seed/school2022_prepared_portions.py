"""Publish source-declared School2022 nutrients on immutable RecipeVersion successors."""

from dataclasses import replace
from decimal import InvalidOperation

from app.db.config import DatabaseConfig
from app.domain.recipe_nutrition_v2 import NUTRIENT_CODES
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_recipe_composition import (
    create_food_recipe_catalogue_service,
)
from app.persistence.sqlalchemy_core.food_recipe_uow import (
    reserve_recipe_catalogue_write,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2UnitOfWork,
    create_recipe_nutrition_v2_service,
)
from app.seed.mr_prepared_minerals import Receipt, write_successor
from app.services.food_recipe_contracts import RecipeCataloguePersistenceConflictError
from app.services.food_recipes import (
    FoodIngredientResolutionError,
    RecipeCatalogueConflictError,
    TrustedRecipeSeed,
    _fixture_persisted_seed,
)
from app.services.recipe_nutrition_v2 import (
    RecipeNutritionV2ConflictError,
    RecipeNutritionV2UnavailableError,
    ReviewedPreparedRecipeNutritionSpec,
)
from app.services.recipe_nutrition_v2_contracts import (
    RecipeNutritionV2PersistenceConflictError,
)
from app.services.school2022_prepared_decisions import matches_school_parent
from app.services.school2022_prepared_source import RULE, school_cards


def _successor_spec(uow, detail, card):
    # matches_school_parent has already compared this entire seed and the source
    # authority to the frozen, UUID-independent predecessor pins in this UoW.
    version_seed = replace(
        _fixture_persisted_seed(uow, detail),
        change_note=f"{RULE} {card.review_reference}",
    )
    seed = TrustedRecipeSeed(
        canonical_code=card.recipe_code,
        canonical_name=detail.recipe.canonical_name,
        initial_is_active=False,
        version=version_seed,
    )
    parent = uow.prepared.get_authority(detail.version.id)
    amounts = {"ENERGY_KCAL": card.energy_kcal, **card.admitted_amounts}
    return ReviewedPreparedRecipeNutritionSpec(
        trusted_recipe_seed=seed,
        recipe_code=card.recipe_code,
        source_name=parent.source_name,
        source_recipe_id=parent.source_id,
        source_version=parent.source_version,
        source_document_sha256=parent.source_document_sha256,
        output_mass_g=card.output_g,
        source_locator=parent.source_locator,
        source_data_type=parent.source_data_type,
        rights_review_status=parent.rights_review_status,
        rights_basis=parent.rights_basis,
        review_reference=card.review_reference,
        expected_available_amounts=tuple(amounts.items()),
        expected_unknown_codes=tuple(
            code for code in NUTRIENT_CODES if code not in amounts
        ),
        recipe_version_number=card.parent_version_number + 1,
        require_recipe_inactive=False,
    )


def _publish_card(engine, card):
    with SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
        reserve_recipe_catalogue_write(uow)
        recipe = uow.recipes.get_by_code(card.recipe_code)
        if recipe is None or not recipe.is_active:
            raise RecipeNutritionV2ConflictError(
                "Отсутствует активный исходный рецепт."
            )
        versions = uow.versions.list_for_recipe(recipe.id)
        number = card.parent_version_number
        if not (number <= len(versions) <= number + 1) or tuple(
            v.version_number for v in versions
        ) != tuple(range(1, len(versions) + 1)):
            raise RecipeNutritionV2ConflictError(
                "Изменилась история версий карты School2022."
            )
        parent = uow.versions.get_detail(versions[number - 1].id)
        if parent is None or not matches_school_parent(uow, parent, card):
            raise RecipeNutritionV2ConflictError(
                "Предшественник расходится с закреплённой картой School2022."
            )
        if not card.admitted_amounts:
            if len(versions) != number:
                raise RecipeNutritionV2ConflictError(
                    "У удержанной карты появилась новая версия."
                )
            return Receipt(
                card.recipe_code, "HELD", parent.version.id, (), card.held_fields
            )
        return write_successor(
            uow,
            create_food_recipe_catalogue_service(engine),
            create_recipe_nutrition_v2_service(engine),
            recipe,
            versions,
            _successor_spec(uow, parent, card),
            card.admitted_amounts,
            card.held_fields,
        )


def publish_school2022_prepared_portions(config: DatabaseConfig) -> tuple[Receipt, ...]:
    """Process each reviewed card in its own transaction against the existing catalogue."""
    cards = school_cards()
    engine = create_sqlite_engine(config)
    try:
        results = []
        for card in cards:
            try:
                result = _publish_card(engine, card)
            except (
                # Persisted value objects validate UUIDs, Decimal text and seals on read.
                ValueError,
                InvalidOperation,
                FoodIngredientResolutionError,
                RecipeCatalogueConflictError,
                RecipeCataloguePersistenceConflictError,
                RecipeNutritionV2PersistenceConflictError,
                RecipeNutritionV2ConflictError,
                RecipeNutritionV2UnavailableError,
            ) as exc:
                result = Receipt(
                    card.recipe_code, "CONFLICT", None, (), (("RECIPE", str(exc)),)
                )
            results.append(result)
        return tuple(results)
    finally:
        engine.dispose()
