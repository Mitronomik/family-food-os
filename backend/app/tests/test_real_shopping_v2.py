"""Internal Shopping V2 from the real seven-day #320 MealPlan and catalogue."""

import json
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from uuid import UUID

from app.db.config import DatabaseConfig
from app.domain.shopping_calculation import ShoppingPriceStatus, ShoppingStatus
from app.domain.shopping_composition_calculation import ENGINE_VERSION, SCHEMA_V2
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.persistence.sqlalchemy_core.pantry_uow import (
    SqlAlchemyPantryReadScope,
    SqlAlchemyPantryUnitOfWork,
)
from app.persistence.sqlalchemy_core.shopping_uow import (
    SqlAlchemyShoppingReadScope,
    SqlAlchemyShoppingUnitOfWork,
)
from app.seed.dc4_a3_russian_step_corrections import (
    seed_dc4_a3_russian_step_corrections,
)
from app.services.pantry import PantryService
from app.services.shopping_diagnostic import DiagnosticCompositionShoppingService

from scripts.core_integration_recovery import (
    CODES,
    _setup,
    commit_draft,
    database_snapshot,
)


def _dated_needs(config, plan_id):
    """Expand each persisted member's Serving separately from the V2 calculation."""
    query = """
        WITH portions(event_id, recipe_id, portion) AS (
            SELECT e.id, e.recipe_version_id, s.portion_servings
            FROM meal_plan_events e JOIN servings s ON s.event_id = e.id
            WHERE e.plan_id = :plan AND e.source_kind = 'COOK_RECIPE'
            UNION ALL
            SELECT c.event_id, c.recipe_version_id, s.portion_servings
            FROM meal_plan_event_components c
            JOIN meal_plan_component_servings s ON s.component_id = c.id
            JOIN meal_plan_events e ON e.id = c.event_id
            WHERE e.plan_id = :plan AND e.source_kind = 'COOK_COMPOSITION'
        )
        SELECT p.event_id, i.food_ingredient_id, i.unit, p.portion, i.quantity, v.base_servings
        FROM portions p JOIN food_recipe_versions v ON v.id = p.recipe_id
        JOIN food_recipe_ingredients i ON i.recipe_version_id = v.id
    """
    totals = defaultdict(Decimal)
    with sqlite3.connect(config.path.as_uri() + "?mode=ro", uri=True) as db:
        for event, food, unit, portion, qty, base in db.execute(
            query, {"plan": plan_id.hex}
        ):
            totals[(UUID(event), UUID(food), unit)] += (
                Decimal(qty) * Decimal(portion) / Decimal(base)
            )
    return totals


def _check_composed_source(setup, plan, source):
    (composition,) = plan.compositions
    (record,) = source["compositions"]
    assert record["meal_event_id"] == str(composition.event_id)
    memberships = {str(m.id): Decimal(1) for m in setup.members}
    assert [s.recipe.canonical_code for s, _ in setup.sources] == list(CODES)
    expected = {}
    captured = {s["recipe_version_id"]: s for s in source["recipe_inputs"]}
    for (recipe, course), part, saved in zip(
        setup.sources, composition.components, record["components"], strict=True
    ):
        version = recipe.version
        assert saved["component_id"] == str(part.id)
        assert saved["course_kind"] == course.value
        assert (
            saved["recipe_version_id"] == str(version.id) == str(part.recipe_version_id)
        )
        assert (
            captured[str(version.id)]["source_document_sha256"]
            == version.source_document_sha256
        )
        assert captured[str(version.id)]["source_version"] == version.source_version
        assert (
            captured[str(version.id)]["recipe_version_number"] == version.version_number
        )
        assert len(saved["member_servings"]) == 2
        assert {
            r["member_id"]: Decimal(r["portion_servings"])
            for r in saved["member_servings"]
        } == memberships
        for ingredient in recipe.ingredients:
            expected[(str(part.id), str(ingredient.id))] = (
                str(version.id),
                str(ingredient.food_ingredient_id),
                str(ingredient.unit),
                ingredient.quantity,
                ingredient.quantity * 2 / version.base_servings,
            )
    ledger = source["component_contributions"]
    assert len(ledger) == len(expected) == 14
    assert {r["meal_event_id"] for r in ledger} == {record["meal_event_id"]}
    assert {
        (r["component_id"], r["recipe_ingredient_id"]): (
            r["recipe_version_id"],
            r["food_ingredient_id"],
            r["unit"],
            Decimal(r["input_quantity"]),
            Decimal(r["unrounded_contribution"]),
        )
        for r in ledger
    } == expected
    assert len({r["food_ingredient_id"] for r in ledger}) == 12
    return composition.event_id


def test_real_shopping_v2(tmp_path):
    cfg = DatabaseConfig(path=tmp_path / "week.sqlite")
    seed_dc4_a3_russian_step_corrections(cfg)
    engine = create_sqlite_engine(cfg)
    try:
        setup = _setup(engine)
        home = setup.home.id
        commit_draft(engine, setup.draft, {m.id: frozenset() for m in setup.members})
        engine.dispose()
        with SqlAlchemyMealPlanReadScope(engine) as read:
            plan = read.plans.get_current(home, setup.draft.plan.week_start)
        assert plan == setup.draft
        assert len(plan.events) == 7 and len(plan.servings) == 12
        first_day = plan.plan.week_start
        now = datetime.combine(first_day, time(9), tzinfo=UTC)
        pantry = PantryService(
            lambda: SqlAlchemyPantryUnitOfWork(engine),
            lambda: SqlAlchemyPantryReadScope(engine),
            clock=lambda: now,
        )
        catalogue = create_food_catalogue_service(engine)
        onion = catalogue.get_by_code("ONION_BULB_FRESH").id
        water = catalogue.get_by_code("WATER").id
        lots = [
            pantry.add_stock(
                home,
                food_ingredient_id=onion,
                unit="g",
                quantity=quantity,
                purchased_on=first_day - timedelta(days=2),
                expires_on=first_day + timedelta(days=offset),
            )
            for quantity, offset in (("30", 6), ("15", 0), ("99", -1))
        ]
        late, early, expired = lots
        before = Counter(database_snapshot(cfg.path)[1])
        diagnostic = DiagnosticCompositionShoppingService(
            lambda: SqlAlchemyShoppingUnitOfWork(engine),
            lambda: SqlAlchemyShoppingReadScope(engine),
            clock=lambda: now,
        )
        snapshot = diagnostic.generate_diagnostic(home, plan.plan.id)
        header = snapshot.shopping_list
        assert (
            header.engine_version == ENGINE_VERSION and header.as_of_date == first_day
        )
        assert header.status is ShoppingStatus.COMPLETE and not snapshot.unresolved
        assert header.price_status is ShoppingPriceStatus.UNKNOWN
        source = json.loads(header.provenance_json)
        assert source["schema"] == SCHEMA_V2
        comp_event = _check_composed_source(setup, plan, source)
        ledger = source["component_contributions"]
        for food, inputs in (
            (onion, [Decimal(7), Decimal("9.3")]),
            (water, [Decimal(309), Decimal(107)]),
        ):
            rows = [r for r in ledger if r["food_ingredient_id"] == str(food)]
            assert [Decimal(r["input_quantity"]) for r in rows] == inputs
            assert [Decimal(r["unrounded_contribution"]) for r in rows] == [
                amount * 2 for amount in inputs
            ]

        demands = _dated_needs(cfg, plan.plan.id)
        assert len(source["event_demands"]) == len(demands)
        assert {
            (
                UUID(r["meal_event_id"]),
                UUID(r["food_ingredient_id"]),
                r["unit"],
            ): Decimal(r["unrounded_required"])
            for r in source["event_demands"]
        } == demands
        assert demands[(comp_event, onion, "g")] == Decimal("32.6")
        assert demands[(comp_event, water, "g")] == Decimal(832)

        # First use the 15 g lot on its last eligible day. Only the longer-lived
        # lot carries stock across meals; the expired lot never enters the ledger.
        expected_allocations = {
            (comp_event, early.id, onion): Decimal(15),
            (comp_event, late.id, onion): Decimal("17.6"),
        }
        remaining = Decimal("12.4")
        for event in sorted(plan.events, key=lambda e: (e.local_date, e.position)):
            if event.id != comp_event:
                take = min(remaining, demands.get((event.id, onion, "g"), Decimal(0)))
                if take:
                    expected_allocations[(event.id, late.id, onion)] = take
                    remaining -= take
        assert len(source["allocations"]) == len(expected_allocations)
        assert {
            (
                UUID(r["meal_event_id"]),
                UUID(r["pantry_item_id"]),
                UUID(r["food_ingredient_id"]),
            ): Decimal(r["quantity"])
            for r in source["allocations"]
        } == expected_allocations
        assert {(r["pantry_item_id"], r["code"]) for r in source["warnings"]} == {
            (str(expired.id), "EXPIRED_STOCK")
        }
        totals = defaultdict(Decimal)
        for (_, food, unit), quantity in demands.items():
            totals[(food, unit)] += quantity
        expected = {}
        for (food, unit), quantity in totals.items():
            required = quantity.quantize(Decimal("0.001"), rounding=ROUND_CEILING)
            used = sum(expected_allocations.values()) if food == onion else Decimal(0)
            available = used.quantize(Decimal("0.001"), rounding=ROUND_FLOOR)
            purchase = required - available
            if unit == "pcs":
                purchase = purchase.to_integral_value(rounding=ROUND_CEILING)
            expected[(food, unit)] = (required, available, purchase)
        assert len(snapshot.items) == len(expected)
        assert {
            (i.food_ingredient_id, str(i.unit)): (
                i.required_quantity,
                i.pantry_available_quantity,
                i.purchase_quantity,
            )
            for i in snapshot.items
        } == expected
        assert all(i.form_basis == "CANONICAL_FOOD_ID" for i in snapshot.items)

        engine.dispose()
        assert diagnostic.get_diagnostic_detail(home, header.id) == snapshot
        # Re-open the immutable snapshot in a clean interpreter with no warm catalogue.
        cold_read = subprocess.run(
            [
                sys.executable,
                "-c",
                """from pathlib import Path
import sys
from uuid import UUID
from app.db.config import DatabaseConfig
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.tests.persistence.test_shopping_composition_v1b import _internal
engine = create_sqlite_engine(DatabaseConfig(path=Path(sys.argv[1])))
try:
    header = _internal(engine).get_diagnostic_detail(UUID(sys.argv[2]), UUID(sys.argv[3])).shopping_list
    print(header.source_fingerprint, header.content_fingerprint)
finally:
    engine.dispose()
""",
                str(cfg.path),
                str(home),
                str(header.id),
            ],
            check=True,
            text=True,
            capture_output=True,
        )
        assert cold_read.stdout.split() == [
            header.source_fingerprint,
            header.content_fingerprint,
        ]
        after = database_snapshot(cfg.path)
        additions = Counter(after[1]) - before
        assert additions and not before - Counter(after[1])
        assert all(row.startswith('INSERT INTO "shopping_') for row in additions)
        assert diagnostic.generate_diagnostic(home, plan.plan.id) == snapshot
        assert database_snapshot(cfg.path) == after

        codes = {f["food_ingredient_id"]: f["canonical_code"] for f in source["foods"]}
        report = {
            "engine": header.engine_version,
            "schema": source["schema"],
            "status": header.status,
            "price_status": header.price_status,
            "week_start": first_day.isoformat(),
            "meal_plan_id": str(plan.plan.id),
            "shopping_list_id": str(header.id),
            "source_fingerprint": header.source_fingerprint,
            "content_fingerprint": header.content_fingerprint,
            "event_count": len(plan.events),
            "dated_demands": len(source["event_demands"]),
            "composed_recipe_versions": [
                p["recipe_version_id"] for p in source["compositions"][0]["components"]
            ],
            "component_servings": sum(
                len(p["member_servings"])
                for p in source["compositions"][0]["components"]
            ),
            "component_contributions": len(ledger),
            "composed_foods": len({r["food_ingredient_id"] for r in ledger}),
            "composed_onion_g": str(demands[(comp_event, onion, "g")]),
            "composed_water_g": str(demands[(comp_event, water, "g")]),
            "pantry_lots": source["pantry_items"],
            "fefo_allocations": source["allocations"],
            "warnings": source["warnings"],
            "cold_read_fingerprints": cold_read.stdout.split(),
            "weekly_items": [
                {
                    "food": codes[str(i.food_ingredient_id)],
                    "unit": str(i.unit),
                    "required": str(i.required_quantity),
                    "available": str(i.pantry_available_quantity),
                    "purchase": str(i.purchase_quantity),
                }
                for i in snapshot.items
            ],
        }
        (tmp_path / "shopping-v2.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    finally:
        engine.dispose()
