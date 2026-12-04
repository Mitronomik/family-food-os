"""The FNS line diagnostic rejects wrong source rows even on a real local catalogue."""

from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

import pytest
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_recipe_composition import (
    create_food_recipe_catalogue_service,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
)
from app.seed.food_recipes import load_seed_entries
from app.tests import test_foodos_v7_publication as pilot

from scripts.verify_foodos_recipe_lines import (
    RECIPE_CODE,
    _measure,
    verify_recipe_lines,
)

seed = pilot.seed
catalogue = pilot.catalogue


@pytest.mark.parametrize(
    ("case", "reason"),
    [
        ("recipe", "другая версия"),
        ("fdc", "однозначной квитанции"),
        ("owner", "другому FoodIngredient"),
        ("mass", "Масса или позиция"),
    ],
)
def test_cold_diagnostic_rejects_wrong_pins(catalogue, case, reason):
    seeds = {s.canonical_code: s for s in load_seed_entries()}
    target = seeds["CACFP6_TABBOULEH" if case == "recipe" else RECIPE_CODE]
    if case == "mass":
        rows = list(target.version.ingredients)
        rows[6] = replace(rows[6], quantity=rows[6].quantity + Decimal("0.000001"))
        target = replace(
            target, version=replace(target.version, ingredients=tuple(rows))
        )
    engine = create_sqlite_engine(catalogue)
    try:
        service = create_food_recipe_catalogue_service(engine)
        service.reconcile_seed((target,))
        recipe = service.get_by_code(target.canonical_code)
        version = service.get_current_verified(recipe.id).version
        with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
            food = scope.food_ingredients.get_by_code(
                "CABBAGE_RED" if case == "owner" else "CABBAGE_GREEN"
            )
        receipt = {
            "canonical_code": "CABBAGE_GREEN",
            "fdc_id": 2346408 if case == "fdc" else 2346407,
            "ingredient_id": str(food.id),
            "profile_id": str(uuid4()),
            "composition_version_id": str(uuid4()),
        }
        engine.dispose()
        before = pilot._dump(catalogue)
        with pytest.raises(ValueError, match=reason):
            _measure(engine, version.id, [receipt])
        assert pilot._dump(catalogue) == before
    finally:
        engine.dispose()


def test_changed_card_rejected_before_reading_catalogue(tmp_path):
    pdf = tmp_path / "changed.pdf"
    pdf.write_bytes(b"%PDF-edited")
    missing = tmp_path / "missing"
    with pytest.raises(ValueError, match="Контрольная сумма"):
        verify_recipe_lines(missing, missing, pdf)
    assert not missing.exists()
