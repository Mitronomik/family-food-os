"""Reproduce the three raw potassium contributions for the accepted six-serving FNS card."""

import argparse
import json
import sqlite3
from contextlib import closing
from decimal import Decimal
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from app.db.config import DatabaseConfig
from app.domain.food_composition import CompositionKind, MassState
from app.domain.nutrient_method_adapters import REGISTRY_V2
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_recipe_composition import (
    create_food_recipe_catalogue_service,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
    create_recipe_nutrition_v2_service,
)
from app.seed.food_recipes import load_seed_entries
from app.services.food_composition import ApplicabilityAwareCompositionCalculator
from app.services.recipe_nutrition_v2 import RecipeNutritionV2UnavailableError

from scripts.foodos_publication_source import FOUNDATION_SHA256

RECIPE_CODE = "CACFP6_CREAMY_COLESLAW"
PDF_SHA256 = "8b8caa1c689cfe967701dcab271c6f1febc2bb3c4f78338183408efd54da43e6"
SOURCE_RECIPE = "CACFP6-CREAMY-COLESLAW"
# Green and purple cabbage and carrots, fresh and shredded. FNS card page 1
# gives the chilled cabbage and fresh carrots in both volume and weight. Use
# only the weight, as in the accepted PR4 six-place gram projection.
# (position, ounces, FDC id, USDA food_nutrient row id, mg K/100 edible grams)
SOURCE_ROWS = {
    "CABBAGE_GREEN": (7, "6", 2346407, "28912089", "207.1"),
    "CABBAGE_RED": (8, "1.25", 2346408, "28912236", "269.1"),
    "CARROT": (9, "2", 2258586, "27791381", "279.6"),
}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _contribution(scope, calculator, ingredient, food, receipts):
    code = food.canonical_code
    position, ounces, fdc, usda_row, concentration = SOURCE_ROWS[code]
    grams = (Decimal(ounces) * Decimal("28.349523125")).quantize(Decimal(".000001"))
    _require(
        ingredient.position == position
        and ingredient.quantity == grams
        and ingredient.unit.value == "g"
        and not ingredient.optional,
        "Масса или позиция ингредиента расходится с картой FNS.",
    )
    found = [
        r
        for r in receipts
        if r["canonical_code"] == code or str(r["fdc_id"]) == str(fdc)
    ]
    _require(
        len(found) == 1
        and found[0]["canonical_code"] == code
        and str(found[0]["fdc_id"]) == str(fdc),
        "Нет однозначной квитанции для строки FNS и FDC.",
    )
    receipt = found[0]
    _require(
        UUID(receipt["ingredient_id"]) == food.id,
        "Квитанция относится к другому FoodIngredient.",
    )
    atomic = scope.compositions.get(UUID(receipt["composition_version_id"]))
    _require(
        atomic.profile_id == UUID(receipt["profile_id"])
        and atomic.food_ingredient_id == food.id
        and atomic.kind == CompositionKind.ATOMIC
        and atomic.input_state == MassState.RAW
        and not atomic.steps,
        "Ссылка квитанции на ATOMIC или физическая форма расходится.",
    )
    vector = scope.nutrient_vectors.get(atomic.profile_id)
    profile = vector.profile
    _require(
        profile.food_ingredient_id == food.id
        and not profile.is_current
        and profile.basis_grams == 100
        and profile.source_name == "USDA_FDC"
        and profile.source_data_type == "Foundation"
        and profile.source_id == str(fdc)
        and profile.source_version == f"2026-10-29@sha256:{FOUNDATION_SHA256}"
        and vector.registry_version == REGISTRY_V2,
        "Историческая версия профиля расходится с выпуском Foundation.",
    )
    values = [
        o
        for o in json.loads(vector.observations_json)
        if o.get("nutrient_code") == "POTASSIUM"
    ]
    expected = {
        "source_row_id": usda_row,
        "source_nutrient_id": 1092,
        "primary_lexeme": concentration,
        "source_unit": "MG",
        "release_sha256": FOUNDATION_SHA256,
        "fdc_id": fdc,
        "food_code": code,
    }
    _require(
        len(values) == 1 and all(values[0].get(k) == v for k, v in expected.items()),
        "Происхождение калия расходится с первичной строкой USDA.",
    )
    calculated = calculator.calculate(
        atomic.id, registry_version=REGISTRY_V2, nutrient_codes=("POTASSIUM",)
    )
    (value,) = calculated.nutrients
    _require(
        calculated.output_mass_state == MassState.RAW
        and calculated.output_mass_g == calculated.input_mass_g == 100
        and value.definition.unit == "mg"
        and value.per_100_g == Decimal(concentration),
        "Расчёт ATOMIC расходится с исходными массой или концентрацией.",
    )
    return {
        "food_code": code,
        "position": position,
        "source_oz": ounces,
        "mass_g": str(grams),
        "fdc_id": fdc,
        "ingredient_row_id": str(ingredient.id),
        "food_ingredient_id": str(food.id),
        "profile_id": str(profile.id),
        "composition_version_id": str(atomic.id),
        "k_mg_100g": str(value.per_100_g),
        "input_k_mg": str(value.per_100_g * grams / 100),
    }


def _measure(engine, version_id, receipts):
    with SqlAlchemyRecipeNutritionV2ReadScope(engine) as scope:
        detail = scope.versions.get_detail(version_id)
        _require(
            detail is not None
            and detail.recipe.canonical_code == RECIPE_CODE
            and detail.version.source_document_sha256 == PDF_SHA256
            and detail.version.version_number == 1
            and detail.version.source_name == "USDA_FNS"
            and detail.version.source_recipe_id == SOURCE_RECIPE
            and detail.version.base_servings == 6,
            "Выбрана другая версия рецепта FNS.",
        )
        calculator = ApplicabilityAwareCompositionCalculator(
            scope.compositions, scope.nutrient_vectors, scope.nutrient_registry
        )
        measured = []
        other = []
        for row in sorted(detail.ingredients, key=lambda i: i.position):
            _require(
                scope.bindings.get(row.id) is None,
                "Для этой версии уже действует иная привязка состава.",
            )
            food = scope.food_ingredients.get(row.food_ingredient_id)
            if food.canonical_code in SOURCE_ROWS:
                measured.append(_contribution(scope, calculator, row, food, receipts))
            else:
                other.append(
                    {
                        "food_code": food.canonical_code,
                        "position": row.position,
                        "quantity": str(row.quantity),
                        "unit": row.unit.value,
                        "reason": "OUTSIDE_THREE_RAW_SOURCE_ROWS"
                        if row.unit.value == "g"
                        else "NO_VERIFIED_VOLUME_TO_EDIBLE_MASS",
                    }
                )
        subtotal = sum(Decimal(row["input_k_mg"]) for row in measured)
        _require(
            len(measured) == 3
            and len(other) == 8
            and subtotal == Decimal("606.162416149000"),
            "Не воспроизведены три строки и исходный вклад калия.",
        )
    service = create_recipe_nutrition_v2_service(engine)
    neutral = service.neutral_consumption_projection(version_id)
    _require(
        neutral.authority_kind.value == "LEGACY_V1"
        and neutral.legacy_status.value == "INCOMPLETE",
        "Изменилось основание нейтрального расчёта.",
    )
    try:
        service.calculate(version_id)
    except RecipeNutritionV2UnavailableError as exc:
        _require(
            str(exc)
            == "Для обязательного RecipeIngredient отсутствует Composition binding.",
            f"Иная причина недоступности V2: {exc}",
        )
    else:
        raise ValueError("Полный расчёт V2 неожиданно доступен.")
    return {
        "recipe_code": RECIPE_CODE,
        "recipe_version_id": str(version_id),
        "source_sha256": PDF_SHA256,
        "source_url": detail.version.source_url,
        "base_servings": 6,
        "raw_rows": measured,
        "other_rows": other,
        "input_potassium_subtotal_mg": str(subtotal),
        "output_mass_g": None,
        "neutral_authority": neutral.authority_kind.value,
        "neutral_status": neutral.legacy_status.value,
        "whole_recipe_v2": "UNAVAILABLE_MISSING_REQUIRED_BINDING",
    }


def verify_recipe_lines(database: Path, report: Path, pdf: Path) -> dict:
    with pdf.open("rb") as card:
        _require(
            file_digest(card, "sha256").hexdigest() == PDF_SHA256,
            "Контрольная сумма карты FNS не совпадает.",
        )
    receipts = json.loads(report.read_bytes())["receipts"]
    seed = next(s for s in load_seed_entries() if s.canonical_code == RECIPE_CODE)
    with TemporaryDirectory() as directory:
        scratch = Path(directory) / "catalogue.sqlite"
        with (
            closing(
                sqlite3.connect(
                    database.resolve(strict=True).as_uri() + "?mode=ro", uri=True
                )
            ) as src,
            closing(sqlite3.connect(scratch)) as dst,
        ):
            src.backup(dst)
        config = DatabaseConfig(path=scratch)
        engine = create_sqlite_engine(config)
        try:
            catalogue = create_food_recipe_catalogue_service(engine)
            catalogue.reconcile_seed((seed,), strict_history=True)
            recipe = catalogue.get_by_code(RECIPE_CODE)
            version = catalogue.get_current_verified(recipe.id).version
        finally:
            engine.dispose()
        engine = create_sqlite_engine(config)
        try:
            return _measure(engine, version.id, receipts)
        finally:
            engine.dispose()


def main():
    parser = argparse.ArgumentParser(
        description="Проверить вклад трёх сырых овощей в принятую карту FNS на отдельной копии каталога."
    )
    for flag in ("database", "report", "pdf"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    args = parser.parse_args()
    print(
        json.dumps(
            verify_recipe_lines(args.database, args.report, args.pdf),
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
