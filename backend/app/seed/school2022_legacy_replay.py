"""Resolve a School2022 publisher's receipt on an expanded recipe history."""

from dataclasses import replace

from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2UnitOfWork,
)
from app.seed.dc4_a3_correction_source import (
    CORRECTION_CODES,
    _assert_frozen_source_match,
    _load_corrections,
    _successor_seed,
)
from app.services.food_recipes import (
    RecipeCatalogueConflictError,
    TrustedRecipeSeedDisposition,
)
from app.services.recipe_nutrition_v2 import (
    PreparedPublicationDisposition,
    RecipeNutritionV2ConflictError,
)
from app.services.school2022_prepared_decisions import (
    sealed_school_successor_matches,
)
from app.services.school2022_prepared_source import RULE


def _receipt_detail(scope, recipe, original_spec, nutrition):
    versions = scope.versions.list_for_recipe(recipe.id)
    head = scope.versions.get_current_verified(recipe.id)
    if (
        head is None
        or versions[-1].id != head.version.id
        or versions[0].created_from_version_id is not None
        or tuple(v.version_number for v in versions)
        != tuple(range(1, len(versions) + 1))
    ):
        raise RecipeCatalogueConflictError("История школьной рецептуры нарушена.")
    if len(versions) == 1:
        return head

    if head.version.change_note.startswith(RULE):
        if sealed_school_successor_matches(scope, versions[-2].id, head.version.id):
            return scope.versions.get_detail(versions[-2].id)
    elif (
        len(versions) == 2
        and head.version.created_from_version_id == versions[0].id
        and recipe.canonical_code in CORRECTION_CODES
    ):
        # The existing R3-A receipt for these seven cards names the corrected v2.
        # Its proof belongs to DC4-A3 even if the later scientific package is absent.
        artifact = _load_corrections()
        correction = next(
            row
            for row in artifact["recipes"]
            if row["canonical_code"] == recipe.canonical_code
        )
        seed = original_spec.trusted_recipe_seed
        _assert_frozen_source_match(correction, seed, original_spec, artifact)
        corrected = replace(
            original_spec,
            trusted_recipe_seed=_successor_seed(seed, correction, artifact),
            recipe_version_number=2,
            require_recipe_inactive=False,
        )
        if scope.prepared.get_authority(head.version.id) is not None:
            replay = nutrition.publish_prepared_in_scope(scope, corrected)
            if (
                replay.disposition is PreparedPublicationDisposition.EXACT_REPLAY
                and replay.authority.recipe_version_id == head.version.id
            ):
                return head
    raise RecipeCatalogueConflictError(
        f"Неподтверждённая последующая версия школьной рецептуры {recipe.canonical_code}."
    )


def legacy_school_receipt_detail(engine, recipe, original_spec, nutrition):
    with SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as scope:
        return _receipt_detail(scope, recipe, original_spec, nutrition)


def preflight_school_replay(engine, catalogue, nutrition, seed, spec, *, publisher):
    if catalogue.preflight_trusted_seed(seed) is TrustedRecipeSeedDisposition.FRESH:
        return
    with SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
        recipe = uow.recipes.get_by_code(seed.canonical_code)
        _receipt_detail(uow, recipe, spec, nutrition)
        original = uow.versions.list_for_recipe(recipe.id)[0]
        if uow.prepared.get_authority(
            original.id
        ) is None or not uow.prepared.list_values(original.id):
            raise RecipeNutritionV2ConflictError(
                f"Partial persisted {publisher} state for {seed.canonical_code}."
            )
        replay = nutrition.publish_prepared_in_scope(uow, spec)
        if (
            replay.disposition is not PreparedPublicationDisposition.EXACT_REPLAY
            or replay.authority.recipe_version_id != original.id
        ):
            raise RecipeNutritionV2ConflictError(
                f"Expected exact {publisher} prepared replay for {seed.canonical_code}."
            )
