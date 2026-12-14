"""One real diagnostic successor, with no synthetic admission grants or adult portion claim."""

import json
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from uuid import UUID

import pytest
from app.domain.shopping_calculation import ShoppingStatus
from app.domain.shopping_composition_calculation import SCHEMA_V2
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.persistence.sqlalchemy_core.pantry_uow import (
    SqlAlchemyPantryReadScope,
    SqlAlchemyPantryUnitOfWork,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    create_recipe_nutrition_v2_service,
)
from app.persistence.sqlalchemy_core.shopping_uow import (
    SqlAlchemyShoppingReadScope,
    SqlAlchemyShoppingUnitOfWork,
)
from app.services.meal_plan_contracts import MealPlanFoodExclusionConflictError
from app.services.pantry import PantryService
from app.services.shopping_diagnostic import DiagnosticCompositionShoppingService
from app.tests.persistence import test_composed_source_assignments as assignments
from app.tests.persistence.test_composed_preference_guard import write
from app.tests.test_real_shopping_v2 import _dated_needs

from scripts.core_integration_recovery import database_snapshot

anchored_week = assignments.anchored_week
week = assignments.week


def test_lunch_exclusion_through_pantry_replay(week):
    cfg, engine, setup, chicken, (draft, shared) = week
    home = setup.home.id
    a, b = (member.id for member in setup.members)
    day = draft.plan.week_start
    now = datetime.combine(day, time(9), tzinfo=UTC)
    first, second = chicken.version.id, setup.sources[1][0].version.id
    raw = chicken.ingredients[0].food_ingredient_id
    beef = setup.beef.id
    homes = create_household_service(engine)
    assert homes.list_member_excluded_food_ids(home, a) == {beef}
    assert not homes.list_member_excluded_food_ids(home, b)

    # The caller supplies no restrictions. The very same DB must reject beef
    # for A before accepting the predecessor's goulash for B alone.
    before = database_snapshot(cfg.path)
    with pytest.raises(MealPlanFoodExclusionConflictError):
        write(engine, shared)
    assert database_snapshot(cfg.path) == before
    write(engine, draft)
    engine.dispose()
    with SqlAlchemyMealPlanReadScope(engine) as read:
        saved = read.plans.get_current(home, day)
        assert saved == draft
        assert read.plans.get_detail(home, setup.anchored.plan.id) == setup.anchored
    (meal,) = saved.compositions
    assert meal.admission_status == "DIAGNOSTIC_ONLY"
    versions = {c.id: c.recipe_version_id for c in meal.components}
    portions = {
        (s.member_id, versions[s.component_id]): s.portion_servings
        for s in meal.servings
    }
    assert len(meal.servings) == 3
    assert portions == {(a, first): 1, (b, first): 1, (b, second): 1}
    nutrition = create_recipe_nutrition_v2_service(engine)
    profiles = {
        vid: nutrition.prepared_canonical_nutrition(vid) for vid in (first, second)
    }
    assert all(p.per_serving_amount("PROTEIN") is None for p in profiles.values())
    assert {
        m: sum(
            profiles[vid].per_serving_amount("ENERGY_KCAL") * factor
            for (recipient, vid), factor in portions.items()
            if recipient == m
        )
        for m in (a, b)
    } == {a: Decimal("167.7"), b: Decimal("353.3")}

    pantry = PantryService(
        lambda: SqlAlchemyPantryUnitOfWork(engine),
        lambda: SqlAlchemyPantryReadScope(engine),
        clock=lambda: now,
    )
    shopping = DiagnosticCompositionShoppingService(
        lambda: SqlAlchemyShoppingUnitOfWork(engine),
        lambda: SqlAlchemyShoppingReadScope(engine),
        clock=lambda: now,
    )
    pid = saved.plan.id
    empty = shopping.generate_diagnostic(home, pid)
    late, early, expired = [
        pantry.add_stock(
            home,
            food_ingredient_id=raw,
            unit="g",
            quantity=qty,
            purchased_on=day - timedelta(days=2),
            expires_on=day + timedelta(days=offset),
        )
        for qty, offset in (("100", 1), ("40", 0), ("250", -1))
    ]
    stock = pantry.list_items(home, include_empty=True)
    result = shopping.generate_diagnostic(home, pid)
    header = result.shopping_list
    assert header.id != empty.shopping_list.id
    assert header.status is ShoppingStatus.COMPLETE and not result.unresolved
    source = json.loads(header.provenance_json)
    assert source["schema"] == SCHEMA_V2
    (record,) = source["compositions"]
    assert UUID(record["meal_event_id"]) == meal.event_id
    assert {
        (UUID(s["member_id"]), UUID(c["recipe_version_id"])): Decimal(
            s["portion_servings"]
        )
        for c in record["components"]
        for s in c["member_servings"]
    } == portions

    demands = _dated_needs(cfg, pid)
    assert len(source["event_demands"]) == len(demands)
    assert {
        (UUID(r["meal_event_id"]), UUID(r["food_ingredient_id"]), r["unit"]): Decimal(
            r["unrounded_required"]
        )
        for r in source["event_demands"]
    } == demands
    assert demands[meal.event_id, raw, "g"] == 214
    assert demands[meal.event_id, beef, "g"] == 74
    # The receipt is sorted by UUID, independently from allocation order.
    assert len(source["allocations"]) == 2
    assert {
        (UUID(r["meal_event_id"]), UUID(r["pantry_item_id"])): Decimal(r["quantity"])
        for r in source["allocations"]
    } == {
        (meal.event_id, early.id): Decimal(40),
        (meal.event_id, late.id): Decimal(100),
    }
    assert [(r["pantry_item_id"], r["code"]) for r in source["warnings"]] == [
        (str(expired.id), "EXPIRED_STOCK")
    ]
    original = {i.food_ingredient_id: i for i in empty.items}
    assert set(original) == {i.food_ingredient_id for i in result.items}
    for item in result.items:
        prior = original[item.food_ingredient_id]
        assert item.required_quantity == prior.required_quantity
        used = Decimal(140) if item.food_ingredient_id == raw else Decimal(0)
        assert item.pantry_available_quantity == used
        assert item.purchase_quantity == prior.purchase_quantity - used
    engine.dispose()
    after = database_snapshot(cfg.path)
    assert shopping.get_diagnostic_detail(home, empty.shopping_list.id) == empty
    assert shopping.get_diagnostic_detail(home, header.id) == result
    assert shopping.generate_diagnostic(home, pid) == result
    assert pantry.list_items(home, include_empty=True) == stock
    assert database_snapshot(cfg.path) == after
