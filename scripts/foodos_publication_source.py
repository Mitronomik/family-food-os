"""Resolve the reviewed raw-food profile selected by the pinned public receipt."""

import hashlib
import json
import sqlite3
from decimal import Decimal
from pathlib import Path

from backend.app.domain.nutrition_methodology import ObservationMethod
from scripts.foodos_v7_catalog import food_records
from scripts.foodos_v7_observations import observation_records
from scripts.import_foodos_v7 import FOODOS_V7, _snapshot

RELEASE_ID = "fdc_foundation_c3158a5d1b758f56ef20"
FOUNDATION_SHA256 = "c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a"
SOURCE_RECEIPT_SHA256 = (
    "8b1da33551b307e0f4694f49d44676312f90c19bdbcfc708384478f86b4d405a"
)
_ROOT = Path(__file__).resolve().parents[1]
_RECEIPT = _ROOT / "data/curation/foodos-v7/cucumber-usda-foundation-2026-10-29.json"
# The accepted energy method is Atwater specific factors (2048). 2047 is
# independently preserved in staging. Only the five selected fields are published.
_COMPONENTS = {
    1003: "PROTEIN",
    1004: "FAT_TOTAL",
    1005: "CARBOHYDRATE_BY_DIFFERENCE",
    2048: "ENERGY_KCAL",
    1092: "POTASSIUM",
}
_QUALIFIERS = ("data_points", "min", "max", "median", "footnote", "min_year_acquired")


def _verified_json(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Изменилась закреплённая научная выписка: {path.name}.")
    return json.loads(raw)


def _mapping(receipt, nutrient, code, mappings):
    verified = [
        row
        for row in mappings
        if row["source_name"] == "USDA_FDC"
        and row["source_data_type"] == "Foundation"
        and row["source_release"] == receipt["mapping_release"]
        and row["source_nutrient_id"] == nutrient["id"]
        and row["source_nutrient_nbr"] == nutrient["nutrient_nbr"]
        and row["source_nutrient_name"] == nutrient["name"]
        and row["source_unit"] == nutrient["unit_name"]
        and row["canonical_code"] == code
        and row["mapping_status"] in {"EXACT", "METHOD_SPECIFIC"}
        and row["unit_conversion_required"] is False
    ]
    if len(verified) != 1:
        raise ValueError(f"Нет однозначной карты определения и единицы для {code}.")
    return verified[0]


def _resolve_field(receipt, raw, nutrient, observed, mappings):
    nutrient_id = int(nutrient["id"])
    code = _COMPONENTS[nutrient_id]
    mapping = _mapping(receipt, nutrient, code, mappings)
    # The receipt retains exact USDA text even where the FoodOS value is REAL.
    # min/max/median describe observations; they are not limits of quantitation.
    if (
        observed["kind"] != "observation"
        or observed["value_state"] != "REPORTED_POSITIVE"
        or observed["release_id"] != RELEASE_ID
        or observed["release_sha256"] != FOUNDATION_SHA256
        or observed["source_row_id"] != raw["id"]
        or observed["source_nutrient_id"] != nutrient_id
        or observed["nutrient_code"] != nutrient["nutrient_nbr"]
        or observed["nutrient_name"] != nutrient["name"]
        or observed["unit"] != nutrient["unit_name"]
        or observed["basis_grams"] != "100"
        or observed["composition_basis"] != "reported_edible_food"
        or observed["loq"] is not None
        or Decimal(observed["amount_per_100g"]) != Decimal(raw["amount"])
    ):
        raise ValueError(
            f"Наблюдение источника расходится с закреплённой строкой для {code}."
        )
    method = (
        ObservationMethod.TOTAL_BY_DIFFERENCE.value
        if code == "CARBOHYDRATE_BY_DIFFERENCE"
        else ObservationMethod.PUBLISHED.value
    )
    qualifiers = {k: raw[k] for k in _QUALIFIERS}
    normalized = observed["normalized"]
    if code == "POTASSIUM":
        # The old five-field crosswalk has no potassium. Corroborate this one
        # new observation against its October release row and vocabulary entry.
        if (
            observed["reason"] != "OBSERVATION_OUTSIDE_REVIEWED_EXTRACT"
            or normalized is not None
        ):
            raise ValueError("Недопустимый статус исходной строки калия.")
    elif (
        normalized is None
        or not normalized["food_code"]
        or normalized["nutrient_code"] != code
        or normalized["method_code"] != method
        or normalized["amount"] != raw["amount"]
        or normalized["unit"] != mapping["canonical_unit"]
        or normalized["historical_mapping_release"] != receipt["mapping_release"]
        or observed["primary_lexeme"] != raw["amount"]
        or observed["derivation_id"] != raw["derivation_id"]
        or observed["qualifiers"] != qualifiers
    ):
        raise ValueError(f"Прежняя проверенная привязка для {code} не воспроизведена.")
    member = receipt["members"]["food_nutrient.csv"]["member"]
    return {
        "amount": raw["amount"],
        "unit": mapping["canonical_unit"],
        "source_unit": nutrient["unit_name"],
        "source_row_id": raw["id"],
        "source_nutrient_id": nutrient_id,
        "nutrient_name": nutrient["name"],
        "primary_lexeme": raw["amount"],
        "derivation_id": raw["derivation_id"],
        "method_code": method,
        "mapping_status": mapping["mapping_status"],
        "qualifiers": qualifiers,
        "definition_reference": (
            f"{receipt['mapping_file']}@sha256:{receipt['mapping_sha256']}"
            f"#Foundation/{receipt['mapping_release']}/{nutrient_id}/{code}"
        ),
        "source_locator": f"{receipt['archive_url']}#{member}/id={raw['id']}",
    }


def resolve_profile_source(connection: sqlite3.Connection) -> dict:
    """Compare staged facts with their primary receipt. Never write or certify an input DB."""
    receipt = _verified_json(_RECEIPT, SOURCE_RECEIPT_SHA256)
    food = receipt["food"]
    fdc_id = int(food["fdc_id"])
    cards = [
        r
        for r in food_records(connection)
        if r["kind"] == "food" and r["fdc_id"] == fdc_id
    ]
    if len(cards) != 1:
        raise ValueError("Не установлена уникальная карточка исходного продукта.")
    card = cards[0]
    if (
        card["release_id"] != RELEASE_ID
        or card["data_type"] != food["data_type"]
        or card["publication_date"] != food["publication_date"]
        or card["description_en"] != food["description"]
        or card["state_code"] != "raw"
        or card["composition_basis"] != "reported_edible_food"
        or receipt["basis"] != "per 100 g edible portion"
        or card["source_url"] != receipt["source_url"]
    ):
        raise ValueError(
            "Не подтверждены редакция, форма или основа исходного продукта."
        )
    primary = {row["id"]: row for row in receipt["food_nutrient"]}
    vocabulary = {int(row["id"]): row for row in receipt["nutrient"]}
    mappings = _verified_json(
        _ROOT / receipt["mapping_file"], receipt["mapping_sha256"]
    )["mappings"]
    fields = {}
    food_codes = set()
    for observed in observation_records(connection):
        if observed["fdc_id"] != fdc_id:
            continue
        row_id = observed.get("source_row_id")
        if (
            row_id not in primary
            and observed.get("source_nutrient_id") not in _COMPONENTS
        ):
            continue
        raw = primary.get(row_id)
        if raw is None or raw["fdc_id"] != food["fdc_id"]:
            raise ValueError(
                "Обнаружена дополнительная или изменённая строка выбранного нутриента."
            )
        nutrient_id = int(raw["nutrient_id"])
        code = _COMPONENTS[nutrient_id]
        if code in fields:
            raise ValueError(f"Повторная строка для {code}.")
        fields[code] = _resolve_field(
            receipt, raw, vocabulary[nutrient_id], observed, mappings
        )
        if observed["normalized"] is not None:
            food_codes.add(observed["normalized"]["food_code"])
    if fields.keys() != set(_COMPONENTS.values()):
        raise ValueError("Отсутствует обязательное наблюдение профиля.")
    if len(food_codes) != 1:
        raise ValueError(
            "Проверенные нутриенты не определяют единый канонический продукт."
        )
    return {
        "food_code": food_codes.pop(),
        "fdc_id": fdc_id,
        "release_id": RELEASE_ID,
        "release_sha256": receipt["archive_sha256"],
        "item_id": card["item_id"],
        "composition_basis": card["composition_basis"],
        "source_url": receipt["source_url"],
        "source_receipt_sha256": SOURCE_RECEIPT_SHA256,
        "archive_url": receipt["archive_url"],
        "fields": fields,
    }


def load_profile_source(archive: Path) -> dict:
    """Read the production source only after verification of the full FoodOS v7 archive."""
    with _snapshot(archive, FOODOS_V7) as connection:
        source = resolve_profile_source(connection)
    return {
        **source,
        "foodos_zip_sha256": FOODOS_V7.zip_sha256,
        "foodos_sqlite_sha256": FOODOS_V7.sqlite_sha256,
    }
