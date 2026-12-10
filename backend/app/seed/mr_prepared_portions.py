"""Publish the bounded #372 fat and thiamin decisions on six immutable MR successors."""

import re
from dataclasses import replace
from decimal import Decimal

from app.db.config import DatabaseConfig
from app.domain import mr_prepared_mineral_policy as mineral_policy
from app.domain import mr_prepared_portion_policy as policy
from app.seed import mr_prepared_minerals as minerals
from app.services import mr_prepared_portion_source as source
from app.services.recipe_nutrition_v2 import (
    RecipeNutritionV2ConflictError,
    RecipeNutritionV2UnavailableError,
)

_COLUMNS = {"FAT_TOTAL": ("Ж", "g", 2), "THIAMIN": ("B1", "mg", 5)}


def portion_spec(decision):
    """Build the exact v3 spec for the checked card and its v2 source decision."""
    parent = minerals.mineral_spec(decision)
    return minerals.successor_spec(
        parent,
        3,
        policy.RULE,
        source.decision_reference(decision.card),
        source.admitted_amounts(decision.card).items(),
    )


def _verified_source(decision, source_record, pack):
    card, parent, original = source_record
    if decision != minerals._decision(card, parent, original):
        raise RecipeNutritionV2ConflictError("Решение по карте МР изменилось.")
    rec = pack["cards"].get(decision.card)
    if not decision.admitted:
        if rec is not None:
            raise RecipeNutritionV2ConflictError("У удержанной карты нет допуска v3.")
        return decision.held + tuple((code, "BRANCH_UNRESOLVED") for code in _COLUMNS)
    if (
        rec is None
        or rec["recipe_code"] != original.recipe_code
        or rec["source_card_sha256"] != card["raw_card_sha256"]
        or rec["variant"] != parent["variant"]
        or rec["output_g"] != parent["output_g"]
        or rec["predecessor_review_reference"] != decision.reference
        or set(rec["cells"]) != policy.CODES
    ):
        raise RecipeNutritionV2ConflictError(
            "Не совпадают карта, вариант или основание v2."
        )
    row = minerals._selected_row(card, parent, original)
    held = list(decision.held)
    for code, (column, unit, position) in _COLUMNS.items():
        cell = rec["cells"][code]
        if cell["column"] != column or cell["unit"] != unit:
            raise RecipeNutritionV2ConflictError(
                "Столбец или единица расходится с таблицей МР."
            )
        lexeme = row[position]
        if "hold" in cell:
            if "lexeme" in cell or cell["source_lexeme"] != lexeme:
                raise RecipeNutritionV2ConflictError(
                    "Не подтверждена удержанная ячейка МР."
                )
            held.append((code, cell["hold"]))
        elif (
            cell["lexeme"] != lexeme
            or not re.fullmatch(r"[0-9]+(?:,[0-9]+)?", lexeme)
            or Decimal(lexeme.replace(",", ".")) <= 0
        ):
            raise RecipeNutritionV2ConflictError(
                "Не подтверждено значение готовой порции МР."
            )
    return tuple(held)


def _records():
    records = minerals._source_records()
    pack = source.source_manifest()
    if (
        pack["policy"] != policy.RULE
        or pack["document_sha256"] != policy.EDITION_SHA256
        or pack["predecessor_manifest_sha256"] != mineral_policy.MANIFEST_SHA256
        or pack["section"] != "APPENDIX_5"
        or pack["basis"] != "one declared prepared portion"
        or pack["method"] != "NOT_STATED"
        or set(pack["inherited_fields"]) != {"ENERGY_KCAL", *mineral_policy.CODES}
    ):
        raise ValueError("Исходное основание решения МР v3 не совпадает.")
    return {row[0]["source_card_code"]: row for row in records}, pack


def _publish(engine, decision, *, records=None):
    cards, pack = _records() if records is None else records
    held = _verified_source(decision, cards[decision.card], pack)
    nut = minerals.create_recipe_nutrition_v2_service(engine)
    cat = minerals.create_food_recipe_catalogue_service(engine)
    with minerals.SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
        recipe, versions = minerals.current_history(
            uow, decision.original, ((1,), (1, 2), (1, 2, 3))
        )
        minerals.require_exact_receipt(
            uow,
            nut,
            versions[0].id,
            replace(decision.original, recipe_version_number=1),
        )
        if not decision.admitted:
            return replace(minerals.held_receipt(decision, versions), held=held)
        if len(versions) == 1:
            raise RecipeNutritionV2ConflictError(
                "Для публикации МР v3 отсутствует принятая v2."
            )
        parent = minerals.mineral_spec(decision)
        if len(versions) == 2:
            if policy.EDITION_SHA256 not in policy.ACTIVE_EDITIONS:
                raise RecipeNutritionV2ConflictError(
                    "Отсутствует действующий допуск жиров и тиамина."
                )
            predecessor = uow.versions.get_detail(versions[1].id)
            if predecessor.version.created_from_version_id != versions[
                0
            ].id or not minerals.trusted_recipe_seed_matches(
                uow, predecessor, parent.trusted_recipe_seed
            ):
                raise RecipeNutritionV2ConflictError(
                    "Предшественник расходится с принятой v2."
                )
            try:
                current = nut.prepared_canonical_nutrition_in_scope(uow, versions[1].id)
            except RecipeNutritionV2UnavailableError as exc:
                raise RecipeNutritionV2ConflictError(
                    "Предшественник v2 не имеет действующего допуска."
                ) from exc
            amounts = dict(parent.expected_available_amounts)
            if any(
                current.per_serving_amount(k) != amounts.get(k)
                for k in minerals.NUTRIENT_CODES
            ):
                raise RecipeNutritionV2ConflictError(
                    "Значения предшественника расходятся с принятой v2."
                )
        else:
            minerals.require_exact_receipt(uow, nut, versions[1].id, parent)
        return minerals.write_successor(
            uow,
            cat,
            nut,
            recipe,
            versions,
            portion_spec(decision),
            source.admitted_amounts(decision.card),
            held,
        )


def publish_mr_prepared_portions(config: DatabaseConfig):
    records = _records()
    cards, _ = records
    return minerals.run_batch(
        config,
        cards.values(),
        lambda engine, decision: _publish(engine, decision, records=records),
    )
