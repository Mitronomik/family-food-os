"""Source-declared food input of R1-F card 303, variant III, main product only."""

from collections.abc import Sequence
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.engine import Connection, Row

from app.persistence.sqlalchemy_core.food_ingredient_tables import (
    food_ingredients_table,
)
from app.persistence.sqlalchemy_core.food_recipe_tables import food_recipe_steps_table
from app.services.meal_plan_contracts import MealPlanIngredientResolutionError

# Public factual excerpt pinned by the Composition Admission Contract addendum.
_EXCERPT_SHA256 = "1c7ee5c0d09e8dd5872bcee7bd6a7fa2c7d414fa96738a22971cb71c28efd72d"


def r1f_declared_chicken_input(
    connection: Connection, version: Row, rows: Sequence[Row]
) -> UUID | None:
    """Return the exact ingredient row covered by the excerpt, before binding checks."""
    if (
        version.canonical_code != "BOILED_CHICKEN_MAIN_PRODUCT"
        or version.version_number != 1
        or version.source_name != "DIETETIC_RECIPES_1988"
        or version.source_recipe_id != "303_VARIANT_III"
        or version.source_version != f"sha256:{_EXCERPT_SHA256}"
        or version.source_document_sha256 != _EXCERPT_SHA256
    ):
        return None

    steps = food_recipe_steps_table.c
    published_steps = connection.execute(
        select(steps.position, steps.instruction)
        .where(steps.recipe_version_id == version.id)
        .order_by(steps.position)
    ).all()
    if (
        version.base_servings != Decimal(1)
        or version.source_original_servings != Decimal(1)
        or version.source_output_g != Decimal(75)
        or version.source_output_text
        != "выход 75 г; основной продукт без гарнира/соуса"
        or published_steps != [(1, "Курицу отварить целиком.")]
    ):
        raise MealPlanIngredientResolutionError(
            "Pinned R1-F servings, output or steps contradict the source."
        )
    if len(rows) != 1:
        raise MealPlanIngredientResolutionError(
            "Pinned R1-F publication requires exactly one declared food input."
        )
    row = rows[0]
    foods = food_ingredients_table.c
    raw_food_id = connection.scalar(
        select(foods.id).where(
            foods.canonical_code == "CHICKEN_CATEGORY_2_RAW",
            foods.category_code == "poultry",
            foods.default_unit == "g",
            foods.is_active.is_(True),
        )
    )
    if (
        raw_food_id is None
        or row.food_ingredient_id != raw_food_id
        or row.position != 1
        or row.optional is not False
        or row.quantity != Decimal(107)
        or row.unit != "g"
        or row.source_amount_text != "Курица 155 г брутто / 107 г нетто"
        or row.normalization_note != "exact source Variant III net amount; category II"
        or row.prep_note is not None
    ):
        raise MealPlanIngredientResolutionError(
            "Pinned R1-F ingredient row contradicts the declared raw food or net amount."
        )
    if (
        version.is_active is not True
        or version.verification_status != "SOURCE_VERIFIED"
        or version.rights_review_status != "REVIEWED"
    ):
        return None
    return row.id
