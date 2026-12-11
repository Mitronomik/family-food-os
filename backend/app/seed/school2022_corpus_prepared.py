"""School2022 V2 package operator: one independently approved unit per UoW."""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import InvalidOperation
from uuid import UUID

from app.db.config import DatabaseConfig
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
from app.services import school2022_corpus_prepared as policy
from app.services.food_recipe_contracts import RecipeCataloguePersistenceConflictError
from app.services.food_recipes import (
    FoodIngredientResolutionError,
    RecipeCatalogueConflictError,
)
from app.services.planner import PlannerAdmissionBlocker
from app.services.recipe_nutrition_v2 import (
    PreparedPublicationDisposition,
    RecipeNutritionV2ConflictError,
    RecipeNutritionV2UnavailableError,
)
from app.services.recipe_nutrition_v2_contracts import (
    RecipeNutritionV2PersistenceConflictError,
)


@dataclass(frozen=True)
class Receipt:
    recipe_code: str
    version_number: int
    status: str
    version_id: UUID | None
    available_fields: tuple[str, ...]
    reason: str | None = None


def _entry(code, version_number):
    matches = [
        (pin, row)
        for pin, row in policy.approved_entries()
        if row["canonical_code"] == code and row["version_number"] == version_number
    ]
    if len(matches) != 1:
        raise RecipeNutritionV2ConflictError(
            "Нет независимо утверждённой карты School2022 V2."
        )
    return matches[0]


def publish_one(engine, code, version_number):
    # The caller selects an identity, not a seed, manifest hash or nutrient values.
    with SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
        reserve_recipe_catalogue_write(uow)
        pin, row = _entry(code, version_number)
        spec = policy.spec_for(row)
        catalogue = create_food_recipe_catalogue_service(engine)
        nutrition = create_recipe_nutrition_v2_service(engine)
        recipe = uow.recipes.get_by_code(code)
        versions = [] if recipe is None else uow.versions.list_for_recipe(recipe.id)
        target = next((v for v in versions if v.version_number == version_number), None)
        if target is not None:
            # A pre-existing incomplete root/successor cannot be repaired by replay.
            if uow.prepared.get_authority(target.id) is None:
                raise RecipeNutritionV2ConflictError(
                    "Неполная прежняя публикация School2022 V2."
                )
        else:
            if pin.key not in policy.ACTIVE_PINS:
                raise RecipeNutritionV2ConflictError(
                    "Текущий допуск School2022 V2 отозван."
                )
            if row["kind"] == "NEW_INACTIVE_ROOT":
                if recipe is not None or versions:
                    raise RecipeNutritionV2ConflictError(
                        "Осиротевшая идентичность School2022 V2."
                    )
                summary = catalogue.reconcile_seed_in_scope(
                    uow, (spec.trusted_recipe_seed,), strict_history=True
                )
                if summary.recipes_inserted != 1 or summary.versions_inserted != 1:
                    raise RecipeNutritionV2ConflictError(
                        "Не создан точный корень School2022 V2."
                    )
            else:
                if (
                    recipe is None
                    or not recipe.is_active
                    or not versions
                    or versions[-1].version_number != version_number - 1
                ):
                    raise RecipeNutritionV2ConflictError(
                        "Нет точного активного предшественника School2022 V2."
                    )
                catalogue.append_trusted_version_in_scope(
                    uow, recipe.id, spec.trusted_recipe_seed.version
                )
        result = nutrition.publish_prepared_in_scope(uow, spec)
        if (
            target is not None
            and result.disposition is not PreparedPublicationDisposition.EXACT_REPLAY
        ):
            raise RecipeNutritionV2ConflictError(
                "Исторический вызов не является exact replay."
            )
        if (
            target is None
            and result.disposition is not PreparedPublicationDisposition.FRESH
        ):
            raise RecipeNutritionV2ConflictError("Свежий вызов не создал authority.")
        if result.disposition is PreparedPublicationDisposition.FRESH:
            uow.commit()
        return Receipt(
            code,
            version_number,
            result.disposition.value,
            result.authority.recipe_version_id,
            tuple(sorted(v.nutrient_code for v in result.values)),
        )


def publish_corpus(config: DatabaseConfig):
    # Empty policy is explicitly not a completed publication.
    entries = policy.approved_entries()
    if not entries:
        return ()
    engine = create_sqlite_engine(config)
    try:
        receipts = []
        for _pin, row in sorted(
            entries, key=lambda x: (x[1]["canonical_code"], x[1]["version_number"])
        ):
            code, number = row["canonical_code"], row["version_number"]
            try:
                receipts.append(publish_one(engine, code, number))
            except (
                ValueError,
                InvalidOperation,
                FoodIngredientResolutionError,
                RecipeCatalogueConflictError,
                RecipeCataloguePersistenceConflictError,
                RecipeNutritionV2PersistenceConflictError,
                RecipeNutritionV2ConflictError,
                RecipeNutritionV2UnavailableError,
            ) as exc:
                receipts.append(Receipt(code, number, "CONFLICT", None, (), str(exc)))
        return tuple(receipts)
    finally:
        engine.dispose()


def activate_one(engine, planner, code, version_number):
    """Separate, guarded activation; the current candidates deliberately HOLD.

    Planner preflight reads committed state while the catalogue writer is reserved.
    Current head and prepared authority are revalidated in the actual write UoW.
    """
    with SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
        reserve_recipe_catalogue_write(uow)
        pin, row = _entry(code, version_number)
        if (
            pin.key not in policy.ACTIVE_PINS
            or row["activation_status"] != "REVIEWED_PASS"
        ):
            raise RecipeNutritionV2ConflictError("Активация School2022 V2 не допущена.")
        recipe = uow.recipes.get_by_code(code)
        if recipe is None:
            raise RecipeNutritionV2ConflictError("Нет Recipe для активации.")
        versions = uow.versions.list_for_recipe(recipe.id)
        if not versions or versions[-1].version_number != version_number:
            raise RecipeNutritionV2ConflictError(
                "Изменилась текущая версия School2022 V2."
            )
        version = versions[-1]
        nutrition = create_recipe_nutrition_v2_service(engine)
        canonical = nutrition.prepared_canonical_nutrition_in_scope(uow, version.id)
        if canonical.per_serving_amount("ENERGY_KCAL") is None:
            raise RecipeNutritionV2ConflictError("Нет точной энергии для активации.")
        admission = next(
            (
                x
                for x in planner.compose_candidate_admission()
                if x.recipe_id == recipe.id
            ),
            None,
        )
        expected = () if recipe.is_active else (PlannerAdmissionBlocker.INACTIVE,)
        if (
            admission is None
            or admission.recipe_version_id != version.id
            or admission.is_active != recipe.is_active
            or admission.eligible != recipe.is_active
            or admission.blockers != expected
            or not admission.exact_energy_ready
        ):
            raise RecipeNutritionV2ConflictError(
                "Planner не подтвердил точную текущую версию."
            )
        if recipe.is_active:
            return False
        # Revalidate under the same writer reservation immediately before mutation.
        nutrition.prepared_canonical_nutrition_in_scope(uow, version.id)
        catalogue = create_food_recipe_catalogue_service(engine)
        catalogue._activate_after_policy_check_in_scope(
            uow, recipe.id, now=datetime.now(timezone.utc)
        )
        uow.commit()
        return True
