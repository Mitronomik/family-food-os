"""Non-medical admission checks for the internal complete-week revision writer."""

import re
from collections.abc import Mapping
from decimal import Decimal
from uuid import UUID

from app.domain.errors import DomainValidationError
from app.domain.food_ingredients import normalize_allergen_code, normalize_food_unit
from app.domain.meal_compositions import COMPOSITION_ADMISSION, rule_snapshot_digest
from app.domain.meal_plans import MealPlanDetail
from app.services.meal_plan_contracts import (
    DiagnosticRecipeFacts,
    MealPlanFoodExclusionConflictError,
    MealPlanIngredientResolutionError,
    MealPlanPersistenceConflictError,
    MealPlanRepository,
    MealPlanUnitOfWork,
)


def _food_id(value: object) -> bool:
    return isinstance(value, UUID) and value.version == 4


def _food_id_set(value: object) -> bool:
    return isinstance(value, frozenset) and all(_food_id(item) for item in value)


def guard_diagnostic_member_exclusions(
    uow: MealPlanUnitOfWork,
    detail: MealPlanDetail,
    expected: Mapping[UUID, frozenset[UUID]] | None,
) -> dict[UUID, frozenset[UUID]]:
    household = detail.plan.household_id
    members = frozenset(pin.member_id for pin in detail.member_selections)
    if not members or len(members) != len(detail.member_selections):
        raise MealPlanPersistenceConflictError("Missing or repeated pinned member.")
    stored = uow.read_member_exclusions(household_id=household, member_ids=members)
    if (
        not isinstance(stored, Mapping)
        or stored.keys() != members
        or not all(_food_id_set(ids) for ids in stored.values())
    ):
        raise MealPlanIngredientResolutionError(
            "Incomplete or invalid stored exclusions."
        )
    if expected is not None and (
        not isinstance(expected, Mapping)
        or expected.keys() != members
        or not all(_food_id_set(ids) for ids in expected.values())
        or stored != expected
    ):
        raise MealPlanPersistenceConflictError(
            "Stored exclusion snapshot is stale or invalid."
        )

    # Reserve the writer before reading the predecessor, source facts or rule digests.
    # A preference write between the initial read and reservation must lose this CAS.
    try:
        uow.guard_member_exclusions(household_id=household, expected=stored)
    except (ValueError, TypeError) as exc:
        raise MealPlanIngredientResolutionError(
            "Cannot decode guarded member or food exclusion identity."
        ) from exc
    return stored


def _effective_foods(
    plans: MealPlanRepository,
    stored: Mapping[UUID, frozenset[UUID]],
    ids: Mapping[UUID, frozenset[UUID]] | None,
    codes: Mapping[UUID, frozenset[str]] | None,
) -> dict[UUID, frozenset[UUID]]:
    if ids is not None and codes is not None:
        raise MealPlanIngredientResolutionError(
            "Choose one additional food exclusion representation."
        )
    if ids is None:
        ids = {}
    if codes is None:
        codes = {}
    if (
        not isinstance(ids, Mapping)
        or not ids.keys() <= stored.keys()
        or not all(_food_id_set(value) for value in ids.values())
    ):
        raise MealPlanIngredientResolutionError(
            "Invalid additional food exclusion IDs."
        )
    if (
        not isinstance(codes, Mapping)
        or not codes.keys() <= stored.keys()
        or any(
            not isinstance(values, frozenset)
            or any(not isinstance(code, str) or not code for code in values)
            for values in codes.values()
        )
    ):
        raise MealPlanIngredientResolutionError(
            "Invalid additional food exclusion codes."
        )
    requested_codes = frozenset().union(*codes.values())
    requested_ids = frozenset().union(*ids.values())
    persisted_ids = frozenset().union(*stored.values())
    resolved = plans.resolve_diagnostic_food_inputs(
        codes=requested_codes,
        ids=requested_ids,
        persisted_ids=persisted_ids,
    )
    if not all(_food_id(food_id) for food_id in resolved.values()):
        raise MealPlanIngredientResolutionError(
            "Additional food restriction resolved to a noncanonical UUID."
        )
    if not requested_codes.issubset(resolved) or not requested_ids.issubset(
        resolved.values()
    ):
        raise MealPlanIngredientResolutionError(
            "Unresolved additional food exclusions."
        )
    return {
        member: foods
        | ids.get(member, frozenset())
        | frozenset(resolved[code] for code in codes.get(member, ()))
        for member, foods in stored.items()
    }


def _is_normalized_allergen(code: object) -> bool:
    if not isinstance(code, str):
        return False
    try:
        return normalize_allergen_code(code) == code
    except DomainValidationError:
        return False


def _validate_recipe(facts: DiagnosticRecipeFacts | None) -> DiagnosticRecipeFacts:
    _validate_source(facts)
    if facts.is_active is not True:
        raise MealPlanPersistenceConflictError("Component source Recipe is not active.")
    return _validate_ingredients(facts)


def _validate_source(facts):
    if (
        facts is None
        or facts.verification_status != "SOURCE_VERIFIED"
        or facts.rights_review_status != "REVIEWED"
        or not isinstance(facts.source_document_sha256, str)
        or not re.fullmatch(r"[a-f0-9]{64}", facts.source_document_sha256)
    ):
        raise MealPlanPersistenceConflictError(
            "Component RecipeVersion is not source/right verified."
        )


def _validate_ingredients(facts):
    if not facts.ingredients:
        raise MealPlanIngredientResolutionError(
            "Component recipe has no ingredient rows."
        )
    row_ids = set()
    for ingredient in facts.ingredients:
        if (
            not _food_id(ingredient.recipe_ingredient_id)
            or ingredient.recipe_ingredient_id in row_ids
            or not _food_id(ingredient.food_ingredient_id)
            or not _food_id_set(ingredient.nested_food_ingredient_ids)
            or type(ingredient.membership_complete) is not bool
        ):
            raise MealPlanIngredientResolutionError(
                "Invalid pinned ingredient identities."
            )
        row_ids.add(ingredient.recipe_ingredient_id)
        if ingredient.optional is not False:
            raise MealPlanIngredientResolutionError(
                "Optional ingredient selection is unresolved."
            )
        try:
            unit = normalize_food_unit(ingredient.unit)
        except DomainValidationError as exc:
            raise MealPlanIngredientResolutionError(
                "Invalid component ingredient unit."
            ) from exc
        if (
            ingredient.is_active is not True
            or unit != ingredient.default_unit
            or not isinstance(ingredient.quantity, Decimal)
            or not ingredient.quantity.is_finite()
            or ingredient.quantity <= 0
        ):
            raise MealPlanIngredientResolutionError(
                "Component FoodIngredient source/unit is not verified."
            )
    return facts


def validate_diagnostic_components(
    plans: MealPlanRepository,
    detail: MealPlanDetail,
    *,
    stored: Mapping[UUID, frozenset[UUID]],
    additional_ids: Mapping[UUID, frozenset[UUID]] | None,
    additional_codes: Mapping[UUID, frozenset[str]] | None,
    allergen_codes: Mapping[UUID, frozenset[str]] | None,
) -> None:
    effective = _effective_foods(plans, stored, additional_ids, additional_codes)
    if allergen_codes is not None and (
        not isinstance(allergen_codes, Mapping)
        or allergen_codes.keys() != stored.keys()
        or any(
            not isinstance(codes, frozenset)
            or not all(_is_normalized_allergen(code) for code in codes)
            for codes in allergen_codes.values()
        )
    ):
        raise MealPlanIngredientResolutionError(
            "Explicit normalized allergen exclusions are required for every participant."
        )

    identities = {(comp.rule.code, comp.rule.version) for comp in detail.compositions}
    rule_hashes = plans.get_diagnostic_rule_digests(identities)
    source_ids = {
        part.recipe_version_id
        for comp in detail.compositions
        for part in comp.components
    }
    recipes = plans.get_diagnostic_recipe_facts(source_ids)
    unresolved = False
    for comp in detail.compositions:
        if comp.admission_status != COMPOSITION_ADMISSION:
            raise MealPlanPersistenceConflictError("No published composition rule.")
        digest = rule_snapshot_digest(comp.rule)
        if any(
            saved != digest
            for saved in rule_hashes.get((comp.rule.code, comp.rule.version), ())
        ):
            raise MealPlanPersistenceConflictError(
                "Changed rule requirements under the same code/version."
            )
        for part in comp.components:
            facts = _validate_recipe(recipes.get(part.recipe_version_id))
            present = {row.food_ingredient_id for row in facts.ingredients}
            for row in facts.ingredients:
                present.update(row.nested_food_ingredient_ids)
            complete = all(row.membership_complete for row in facts.ingredients)
            for serving in comp.servings:
                if serving.component_id != part.id:
                    continue
                excluded = effective[serving.member_id]
                if not excluded.isdisjoint(present):
                    raise MealPlanFoodExclusionConflictError(
                        "Member hard food exclusion violated by a component."
                    )
                if excluded and not complete:
                    # Other components may provide a definite hit for this or another member.
                    unresolved = True
                if allergen_codes is not None and allergen_codes[serving.member_id]:
                    excluded_allergens = allergen_codes[serving.member_id]
                    if any(not row.allergens_reviewed for row in facts.ingredients):
                        raise MealPlanIngredientResolutionError(
                            "Component ingredient allergen review is incomplete."
                        )
                    present_allergens = {
                        code for row in facts.ingredients for code in row.allergen_codes
                    }
                    if not all(
                        _is_normalized_allergen(code) for code in present_allergens
                    ):
                        raise MealPlanIngredientResolutionError(
                            "Component ingredient allergen catalogue contains invalid codes."
                        )
                    if not excluded_allergens.isdisjoint(present_allergens):
                        raise MealPlanPersistenceConflictError(
                            "Member hard allergen exclusion violated by a component."
                        )
    if unresolved:
        raise MealPlanIngredientResolutionError(
            "Component ingredient membership is unresolved."
        )
