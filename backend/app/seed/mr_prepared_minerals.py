"""Publish the bounded #369 prepared-portion mineral decisions on immutable successors."""

import hashlib
import re
from dataclasses import dataclass, replace
from decimal import Decimal
from uuid import UUID

from app.db.config import DatabaseConfig
from app.domain import mr_prepared_mineral_policy as policy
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
from app.seed import r1f_prepared_output as r1f
from app.seed import r3d_final_dc3_batch as r3d
from app.services.food_recipes import (
    FoodIngredientResolutionError,
    trusted_recipe_seed_matches,
)
from app.services.mr_prepared_mineral_decisions import (
    decision_reference,
    seed_digest,
    source_manifest,
    source_metadata_digest,
)
from app.services.mr_prepared_portion_decisions import sealed_portion_successor_matches
from app.services.recipe_nutrition_v2 import (
    PreparedPublicationDisposition,
    RecipeNutritionV2ConflictError,
    RecipeNutritionV2UnavailableError,
    ReviewedPreparedRecipeNutritionSpec,
)

COLUMNS = {"CALCIUM": "Ca", "MAGNESIUM": "Mg", "PHOSPHORUS": "P", "IRON": "Fe"}
HEADINGS = (
    "Выход, г",
    "Пищевые вещества, г",
    "Энергетическая ценность, ккал",
    "Витамины, мг",
    "Минеральные вещества, мг",
    "Б",
    "Ж",
    "У",
    "B1",
    "C",
    "A",
    "E",
    *COLUMNS.values(),
)
PORTION_HEADINGS = {
    "Сведения о пищевой и энергетической ценности 1 порции",
    "Сведения о пищевой и энергетической ценности 1 порции блюда",
    "Сведения о пищевой и энергетической ценности порции блюда",
}


@dataclass(frozen=True)
class Decision:
    card: str
    original: ReviewedPreparedRecipeNutritionSpec
    admitted: tuple[tuple[str, Decimal], ...]
    held: tuple[tuple[str, str], ...]
    reference: str


@dataclass(frozen=True)
class Receipt:
    recipe_code: str
    status: str
    version_id: UUID | None
    admitted: tuple[str, ...]
    held: tuple[tuple[str, str], ...]


def _selected_row(card, record, original):
    lines = tuple(
        line.strip() for line in card["raw_card_text"].splitlines() if line.strip()
    )
    markers = [i for i, line in enumerate(lines) if line in PORTION_HEADINGS]
    if (
        len(markers) != 1
        or lines[markers[0] + 1 : markers[0] + 1 + len(HEADINGS)] != HEADINGS
    ):
        raise ValueError("Неподтверждённая таблица элементов готовой порции.")
    cells = lines[markers[0] + 1 + len(HEADINGS) :]
    if len(cells) % 13 or original.output_mass_g != Decimal(record["output_g"]):
        raise ValueError("Выход версии не совпадает с исходной таблицей.")
    outputs = cells[::13]
    original_outputs = lines.index("Выход готовой продукции")
    output_cells = lines[original_outputs + 1 : original_outputs + 4]
    if record["variant"] == "SINGLE_DECLARED_OUTPUT":
        if (
            outputs != ("40",)
            or output_cells != ("1 шт.",) * 3
            or card["source_card_code"] != "4.1"
        ):
            raise ValueError("Не подтверждён единственный яичный выход.")
    elif (
        record["variant"] != "12_PLUS"
        or "12 лет и старше" not in lines[:original_outputs]
        or outputs != tuple(dict.fromkeys(output_cells))
        or output_cells[-1] != record["output_g"]
    ):
        raise ValueError("Не совпадают вариант закладки и готовый выход.")
    if outputs.count(record["output_g"]) != 1:
        raise ValueError("У строки порции неоднозначный знаменатель.")
    i = outputs.index(record["output_g"]) * 13
    row = cells[i : i + 13]
    if (
        row[4] != record["energy_kcal"]
        or Decimal(row[4].replace(",", "."))
        != dict(original.expected_available_amounts)["ENERGY_KCAL"]
    ):
        raise ValueError("Энергия готовой порции расходится с прежним профилем.")
    return row


def _decision(card, record, original):
    card_id = card["source_card_code"]
    digest = hashlib.sha256(card["raw_card_text"].encode()).hexdigest()
    if (
        card["source_section_code"] != "APPENDIX_5"
        or digest != card["raw_card_sha256"]
        or digest != record["source_card_sha256"]
        or original.source_locator != card["source_page_url"]
        or original.recipe_code != record["recipe_code"]
        or seed_digest(original.trusted_recipe_seed.version)
        != record["predecessor_seed_sha256"]
        or original.review_reference != record["predecessor_review_reference"]
        or source_metadata_digest(original) != record["predecessor_metadata_sha256"]
        or original.rights_review_status != "REVIEWED"
        or original.source_document_sha256 != policy.EDITION_SHA256
        or original.trusted_recipe_seed.version.base_servings != 1
    ):
        raise ValueError("Исходная карта, право или версия не совпадают с решением.")
    row = _selected_row(card, record, original)
    admitted = []
    held = []
    for index, (code, symbol) in enumerate(COLUMNS.items(), start=9):
        cell = record["cells"][code]
        if cell["column"] != symbol:
            raise ValueError("Смещение столбца элемента изменилось.")
        if "unknown" in cell:
            held.append((code, cell["unknown"]))
            continue
        if row[index] != cell["lexeme"] or not re.fullmatch(
            r"[0-9]+(?:,[0-9]+)?", row[index]
        ):
            raise ValueError("Изменилась транскрипция минерального значения.")
        value = Decimal(row[index].replace(",", "."))
        if value <= 0:
            raise ValueError("Неподтверждённое нулевое значение.")
        admitted.append((code, value))
    return Decision(
        card_id,
        original,
        tuple(admitted),
        tuple(held),
        decision_reference(card_id, record),
    )


def _source_records():
    pack = source_manifest()
    if (
        pack["policy"] != policy.RULE
        or pack["document_sha256"] != policy.EDITION_SHA256
    ):
        raise ValueError("Исходное издание или версия решения не совпадают.")
    frozen, _, bundle = r3d._load_contract()
    # Pin the egg receipt without requiring unrelated chicken OCR for this edition.
    egg = r3d._checked_json(
        r1f.EVIDENCE_PATH, "75b03a1151ebff768e01e5944226c84223e314cd"
    )
    evidence = egg["source_receipts"]["hard_boiled_egg"]
    if (
        evidence["raw_card_sha256"] != pack["cards"]["4.1"]["source_card_sha256"]
        or evidence["source_section_code"] != pack["section"]
        or evidence["source_document_raw_bytes_sha256"] != pack["document_sha256"]
        or "bounded factual recipe/process/nutrient fields"
        not in evidence["allowed_scope"]
        or "bounded factual recipe/process/nutrient fields"
        not in frozen["source"]["rights_basis"]
    ):
        raise ValueError("Права на минеральные поля не подтверждены.")
    _, specs = r3d._recipe_seeds_and_specs(frozen, bundle)
    initial = {
        r["source_card_code"]: s for r, s in zip(frozen["selected"], specs, strict=True)
    }
    initial["4.1"] = r1f._prepared_specs(egg, r1f._recipe_seeds(egg))[0]
    if initial.keys() != pack["cards"].keys():
        raise ValueError("Изменился набор версий МР.")
    cards = {
        c["source_card_code"]: c
        for c in bundle["cards"]
        if c["source_section_code"] == "APPENDIX_5"
    }
    return tuple((cards[k], pack["cards"][k], s) for k, s in initial.items())


def decisions():
    if policy.EDITION_SHA256 not in policy.ACTIVE_EDITIONS:
        raise ValueError("Действующее разрешение на это издание отсутствует.")
    return tuple(_decision(*record) for record in _source_records())


def successor_spec(parent, version, rule, reference, admitted):
    version_seed = replace(
        parent.trusted_recipe_seed.version,
        change_note=f"{rule} {reference}",
    )
    amounts = parent.expected_available_amounts + tuple(admitted)
    available = dict(amounts)
    return replace(
        parent,
        trusted_recipe_seed=replace(parent.trusted_recipe_seed, version=version_seed),
        expected_available_amounts=amounts,
        expected_unknown_codes=tuple(k for k in NUTRIENT_CODES if k not in available),
        recipe_version_number=version,
        require_recipe_inactive=False,
        review_reference=reference,
    )


def mineral_spec(decision):
    return successor_spec(
        decision.original, 2, policy.RULE, decision.reference, decision.admitted
    )


def current_history(uow, original, allowed_histories):
    reserve_recipe_catalogue_write(uow)
    recipe = uow.recipes.get_by_code(original.recipe_code)
    if recipe is None or not recipe.is_active:
        raise RecipeNutritionV2ConflictError("Исходный активный рецепт отсутствует.")
    versions = uow.versions.list_for_recipe(recipe.id)
    if tuple(v.version_number for v in versions) not in allowed_histories:
        raise RecipeNutritionV2ConflictError("Неожиданная голова рецепта.")
    old = versions[0]
    if old.created_from_version_id is not None or not trusted_recipe_seed_matches(
        uow, uow.versions.get_detail(old.id), original.trusted_recipe_seed
    ):
        raise RecipeNutritionV2ConflictError("Исходная версия рецепта изменилась.")
    return recipe, versions


def require_exact_receipt(uow, nut, version_id, spec):
    if uow.prepared.get_authority(version_id) is None:
        raise RecipeNutritionV2ConflictError("Отсутствует исходный профиль питания.")
    result = nut.publish_prepared_in_scope(uow, spec)
    if (
        result.disposition is not PreparedPublicationDisposition.EXACT_REPLAY
        or result.authority.recipe_version_id != version_id
    ):
        raise RecipeNutritionV2ConflictError("Исходная квитанция не воспроизводится.")


def write_successor(uow, cat, nut, recipe, versions, spec, admitted, held):
    number = spec.recipe_version_number
    fresh = len(versions) == number - 1
    if fresh:
        detail = cat.append_trusted_version_in_scope(
            uow, recipe.id, spec.trusted_recipe_seed.version
        )
    else:
        detail = uow.versions.get_detail(versions[number - 1].id)
    if (
        detail.version.version_number != number
        or detail.version.created_from_version_id != versions[number - 2].id
        or not trusted_recipe_seed_matches(uow, detail, spec.trusted_recipe_seed)
        or (not fresh and uow.prepared.get_authority(detail.version.id) is None)
    ):
        raise RecipeNutritionV2ConflictError("Голова расходится с расширенной версией.")
    result = nut.publish_prepared_in_scope(uow, spec)
    expected = (
        PreparedPublicationDisposition.FRESH
        if fresh
        else PreparedPublicationDisposition.EXACT_REPLAY
    )
    if (
        result.authority.recipe_version_id != detail.version.id
        or result.disposition is not expected
    ):
        raise RecipeNutritionV2ConflictError("Неожиданный результат публикации.")
    projection = nut.prepared_canonical_nutrition_in_scope(
        uow, detail.version.id, historical=not fresh
    )
    amounts = dict(spec.expected_available_amounts)
    if any(projection.per_serving_amount(k) != amounts.get(k) for k in NUTRIENT_CODES):
        raise RecipeNutritionV2ConflictError(
            "Проекция перед фиксацией не совпала с исходными значениями."
        )
    uow.commit()
    return Receipt(
        spec.recipe_code,
        expected.value,
        detail.version.id,
        tuple(admitted),
        tuple(held),
    )


def held_receipt(decision, versions):
    if len(versions) != 1:
        raise RecipeNutritionV2ConflictError(
            "У удержанной карты изменена голова рецепта."
        )
    return Receipt(
        decision.original.recipe_code, "HELD", versions[0].id, (), decision.held
    )


def _publish(engine, decision):
    original = decision.original
    nut = create_recipe_nutrition_v2_service(engine)
    cat = create_food_recipe_catalogue_service(engine)
    with SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
        recipe, versions = current_history(uow, original, ((1,), (1, 2), (1, 2, 3)))
        require_exact_receipt(
            uow, nut, versions[0].id, replace(original, recipe_version_number=1)
        )
        if not decision.admitted:
            return held_receipt(decision, versions)
        if len(versions) == 1 and policy.EDITION_SHA256 not in policy.ACTIVE_EDITIONS:
            raise RecipeNutritionV2ConflictError(
                "Действующее разрешение на это издание отсутствует."
            )
        if len(versions) == 3 and not sealed_portion_successor_matches(
            uow, versions[1].id, versions[2].id
        ):
            raise RecipeNutritionV2ConflictError(
                "Более новая версия МР не подтверждена."
            )
        return write_successor(
            uow,
            cat,
            nut,
            recipe,
            versions,
            mineral_spec(decision),
            (k for k, _ in decision.admitted),
            decision.held,
        )


def run_batch(config, source_records, publish):
    engine = create_sqlite_engine(config)
    try:
        results = []
        for card, record, original in source_records:
            try:
                try:
                    decision = _decision(card, record, original)
                except ValueError as exc:
                    raise RecipeNutritionV2ConflictError(str(exc)) from exc
                results.append(publish(engine, decision))
            except (
                RecipeNutritionV2ConflictError,
                RecipeNutritionV2UnavailableError,
                FoodIngredientResolutionError,
            ) as exc:
                results.append(
                    Receipt(
                        original.recipe_code,
                        "CONFLICT",
                        None,
                        (),
                        (("RECIPE", str(exc)),),
                    )
                )
        return tuple(results)
    finally:
        engine.dispose()


def publish_mr_prepared_minerals(config: DatabaseConfig):
    return run_batch(config, _source_records(), _publish)
