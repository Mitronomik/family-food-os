"""Cross-check qualified options against catalogue facts within the writer reservation."""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from app.domain.composite_lunch_selection import (
    LunchComponentFacts,
    QualifiedLunchStructure,
)
from app.domain.food_composition import CompositionUnavailableError
from app.domain.initial_admission_projection import assignment_rows
from app.domain.nutrient_vector import NutrientVectorUnavailableError
from app.domain.recipe_nutrition_v2 import CanonicalNutrientAmount
from app.services.composite_lunch_selection import _nutrient_units
from app.services.initial_week_nutrition import nutrition_fingerprint
from app.services.initial_week_qualification import (
    CurrentAdmissionUnavailable,
)
from app.services.meal_plan_composition_admission import _validate_recipe
from app.services.meal_plan_contracts import (
    MealPlanFoodExclusionConflictError,
    MealPlanIngredientResolutionError,
)
from app.services.recipe_nutrition_v2 import RecipeNutritionV2UnavailableError


@dataclass(frozen=True)
class _RecipeFacts:
    source_pin: str
    known_foods: frozenset[UUID]
    locally_complete: bool
    nutrition_pin: str
    nutrients: tuple[CanonicalNutrientAmount, ...]
    kcal: Decimal | None


def _membership(facts):
    known = set()
    for ingredient in facts.ingredients:
        known.add(ingredient.food_ingredient_id)
        known.update(ingredient.nested_food_ingredient_ids)
    return frozenset(known), all(
        ingredient.membership_complete for ingredient in facts.ingredients
    )


def _read_facts(plans, catalogue, nutrition, version_id):
    detail = catalogue.versions.get_detail(version_id)
    if detail is None:
        raise CurrentAdmissionUnavailable("Закреплённая версия рецепта недоступна.")
    version = detail.version
    current = catalogue.versions.get_current_verified(version.recipe_id)
    if current is None or current.version.id != version_id:
        raise CurrentAdmissionUnavailable("Версия рецепта утратила актуальность.")

    facts = _validate_recipe(
        plans.get_diagnostic_recipe_facts({version_id}).get(version_id)
    )
    return _profile_facts(catalogue, nutrition, detail, facts)


def _profile_facts(catalogue, nutrition, detail, facts):
    version = detail.version
    version_id = version.id
    if facts.source_document_sha256 != version.source_document_sha256:
        raise CurrentAdmissionUnavailable(
            "Источник текущей рецептуры расходится со снимком состава."
        )
    # Source output describes the published recipe. Each actual edible mass and
    # supported batch scale have their own qualification. No linear extrapolation.
    if any(
        not isinstance(value, Decimal) or not value.is_finite() or value <= 0
        for value in (
            version.source_output_g,
            version.base_servings,
            version.source_original_servings,
        )
    ):
        raise CurrentAdmissionUnavailable(
            "Не подтверждён выход или число исходных порций."
        )

    try:
        if catalogue.prepared.get_authority(version_id) is not None:
            profile = nutrition.prepared_canonical_nutrition_in_scope(
                catalogue, version_id
            )
        else:
            profile = nutrition.calculate_in_scope(catalogue, version_id)
        units = dict(
            _nutrient_units(catalogue.nutrient_registry, profile.registry_version)
        )
        nutrition_pin = nutrition_fingerprint(
            profile,
            recipe=detail,
            catalogue=catalogue,
            ingredient_facts=facts.ingredients,
            units=units,
        )
    except (
        CompositionUnavailableError,
        RecipeNutritionV2UnavailableError,
        NutrientVectorUnavailableError,
    ) as exc:
        raise CurrentAdmissionUnavailable(
            "Недоступен закреплённый нутриентный профиль."
        ) from exc
    if (
        profile.recipe_version_id != version_id
        or units.keys() != {r.code for r in profile.per_base_serving}
        or units.get("ENERGY_KCAL") != "kcal"
    ):
        raise CurrentAdmissionUnavailable(
            "Не совпадают версия или единицы нутриентного профиля."
        )
    known, complete = _membership(facts)
    return _RecipeFacts(
        version.source_document_sha256,
        known,
        complete,
        nutrition_pin,
        profile.per_base_serving,
        profile.per_serving_amount("ENERGY_KCAL"),
    )


def validate_initial_options(plans, catalogue, nutrition, options, *, cache) -> None:
    """Compare every claimed option. The caller opens the read scope after obtaining the writer lock.

    Reuse these facts only within this reservation. Neither a source hash nor a
    cached profile grants permission to apply a recipe to a household or member.
    """
    if not isinstance(options, tuple):
        raise CurrentAdmissionUnavailable(
            "Источник не предоставил набор квалифицированных вариантов."
        )
    for option in options:
        if not isinstance(option, QualifiedLunchStructure) or not isinstance(
            option.components, tuple
        ):
            raise CurrentAdmissionUnavailable(
                "Некорректная структура предложенного обеда."
            )
        for row in option.components:
            if not isinstance(row, LunchComponentFacts) or not isinstance(
                row.recipe_version_id, UUID
            ):
                raise CurrentAdmissionUnavailable(
                    "Некорректная идентичность предложенного компонента."
                )
            version_id = row.recipe_version_id
            # A cache accidentally retained across generations cannot reuse an
            # old recipe status or profile against a different transaction.
            key = (plans, catalogue, version_id)
            if key not in cache:
                cache[key] = _read_facts(plans, catalogue, nutrition, version_id)
            facts = cache[key]
            _validate_option_facts(catalogue, row, facts)


def _validate_option_facts(catalogue, row, facts):
    if (
        row.source_pin != facts.source_pin
        or row.nutrition_pin != facts.nutrition_pin
        or row.nutrients_per_serving != facts.nutrients
        or row.kcal_per_serving != facts.kcal
    ):
        raise CurrentAdmissionUnavailable(
            "Основания источника или нутриентные значения расходятся с каталогом."
        )
    declared = row.present_food_ids
    if (
        not isinstance(declared, frozenset)
        or not all(
            isinstance(food_id, UUID) and food_id.version == 4 for food_id in declared
        )
        or not facts.known_foods.issubset(declared)
        or (facts.locally_complete and facts.known_foods != declared)
    ):
        raise CurrentAdmissionUnavailable(
            "Заявленный состав расходится с каноническими ингредиентами."
        )
    # A qualified source can identify additional nested ingredients. It
    # cannot create new canonical foods or override a locally closed recipe.
    for food_id in declared - facts.known_foods:
        food = catalogue.food_ingredients.get(food_id)
        if food is None or food.id != food_id or not food.is_active:
            raise CurrentAdmissionUnavailable(
                "Дополнительный ингредиент отсутствует в действующем каталоге."
            )


def validate_initial_assignments(plans, detail, *, effective) -> None:
    """Check all actual standalone and composed recipients against the original UUID admission."""
    members = {pin.member_id for pin in detail.member_selections}
    assignments = tuple(
        (UUID(row["recipe_version_id"]), UUID(row["member_id"]))
        for row in assignment_rows(detail)
    )
    validate_active_assignments(
        plans, assignments, members=members, effective=effective
    )


def validate_active_assignments(plans, assignments, *, members, effective) -> None:
    version_ids = {version for version, _ in assignments}
    facts = plans.get_diagnostic_recipe_facts(version_ids)
    membership = {
        version: _membership(_validate_recipe(facts.get(version)))
        for version in version_ids
    }
    validate_assignment_membership(
        membership, assignments, members=members, effective=effective
    )


def validate_assignment_membership(
    membership, assignments, *, members, effective
) -> None:
    """Check selected version/member pairs using local facts, independent of a plan."""
    if (
        not isinstance(effective, Mapping)
        or effective.keys() != members
        or not all(
            isinstance(values, frozenset)
            and all(isinstance(v, UUID) and v.version == 4 for v in values)
            for values in effective.values()
        )
    ):
        raise MealPlanIngredientResolutionError(
            "Отсутствует полный снимок исключений участников."
        )
    if any(member not in members for _, member in assignments):
        raise MealPlanIngredientResolutionError(
            "Назначение относится к другому участнику."
        )
    unresolved = False
    for version, member in assignments:
        known, complete = membership[version]
        excluded = effective[member]
        if not known.isdisjoint(excluded):
            raise MealPlanFoodExclusionConflictError(
                "Назначенный рецепт содержит исключённый ингредиент."
            )
        if excluded and not complete:
            unresolved = True
    if unresolved:
        raise MealPlanIngredientResolutionError(
            "Заявленный состав назначения не подтверждён для исключений участника."
        )
