"""Member-day totals from stored component assignments, including the #327 week."""

import json
from collections import defaultdict
from dataclasses import replace
from datetime import UTC, datetime, time
from decimal import ROUND_HALF_UP, Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.db.config import DatabaseConfig
from app.domain.errors import DomainValidationError
from app.domain.meal_plans import MealSourceKind, calculate_meal_plan_nutrition
from app.domain.nutrition import NutritionStatus, NutritionValues
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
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
from app.services.meal_plans import MealPlanNotFoundError
from app.services.pantry import PantryService
from app.services.shopping_diagnostic import DiagnosticCompositionShoppingService
from app.tests.persistence.test_meal_plan_composition_persistence import _compose
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _setup as synthetic_week,
)

from scripts.audit_dc4_corpus_readiness_rerun import _meal_plan_service
from scripts.core_integration_recovery import _setup, commit_draft, database_snapshot


def test_reopened_dc4_week_preserves_legacy_history_and_counts_each_pin_once(tmp_path):
    cfg = DatabaseConfig(path=tmp_path / "week.sqlite")
    seed_dc4_a3_russian_step_corrections(cfg)
    engine = create_sqlite_engine(cfg)
    try:
        setup = _setup(engine)
        home = setup.home.id
        plans = _meal_plan_service(engine)
        old_id = setup.anchored.plan.id
        plan_id = setup.draft.plan.id
        ids = {e.recipe_version_id for e in setup.anchored.events}
        ids.update(source.version.id for source, _ in setup.sources)
        pins = {v: setup.nutrition.neutral_consumption_projection(v) for v in ids}
        old = plans.calculate_plan_nutrition(home, old_id, pins)
        commit_draft(engine, setup.draft, {m.id: frozenset() for m in setup.members})
        onion = create_food_catalogue_service(engine).get_by_code("ONION_BULB_FRESH")
        first_day = setup.draft.plan.week_start
        now = datetime.combine(first_day, time(9), tzinfo=UTC)
        pantry = PantryService(
            lambda: SqlAlchemyPantryUnitOfWork(engine),
            lambda: SqlAlchemyPantryReadScope(engine),
            clock=lambda: now,
        )
        lot = pantry.add_stock(
            home,
            food_ingredient_id=onion.id,
            quantity="15",
            unit="g",
            purchased_on=first_day,
            expires_on=first_day,
        )
        shopping = DiagnosticCompositionShoppingService(
            lambda: SqlAlchemyShoppingUnitOfWork(engine),
            lambda: SqlAlchemyShoppingReadScope(engine),
            clock=lambda: now,
        )
        saved = shopping.generate_diagnostic(home, plan_id)
        allocations = json.loads(saved.shopping_list.provenance_json)["allocations"]
        assert saved.items and any(
            row["pantry_item_id"] == str(lot.id) for row in allocations
        )
        engine.dispose()
        before = database_snapshot(cfg.path)
        result = plans.calculate_plan_nutrition(home, plan_id, pins)
        assert not old.component_servings
        assert plans.calculate_plan_nutrition(home, old_id, pins) == old
        assert len(result.servings) == 12
        assert len(result.component_servings) == 4
        (meal,) = setup.draft.compositions
        assert {
            (r.serving, r.component, r.event.id) for r in result.component_servings
        } == {
            (assignment, component, meal.event_id)
            for component in meal.components
            for assignment in meal.servings
            if assignment.component_id == component.id
        }
        assert [r.values.kcal for r in result.component_servings] == [
            Decimal(112),
            Decimal(112),
            Decimal("185.6"),
            Decimal("185.6"),
        ]
        assert len(result.member_days) == 14 and len(result.member_weeks) == 2

        # The first day was replaced in full. Other slots retain their original
        # exact factors. This oracle never uses the new component calculation.
        expected = {(m.id, first_day): Decimal("297.600000") for m in setup.members}
        dates = {e.id: e.local_date for e in setup.anchored.events}
        versions = {e.id: e.recipe_version_id for e in setup.anchored.events}
        for s in setup.anchored.servings:
            day = dates[s.event_id]
            if day != first_day:
                kcal = pins[versions[s.event_id]].per_base_serving.kcal
                expected[s.member_id, day] = (kcal * s.portion_servings).quantize(
                    Decimal("0.000001"), rounding=ROUND_HALF_UP
                )
        assert {
            (r.member_id, r.local_date): r.values.kcal for r in result.member_days
        } == expected
        weekly = defaultdict(Decimal)
        for (person, _), amount in expected.items():
            weekly[person] += amount
        assert {r.member_id: r.values.kcal for r in result.member_weeks} == weekly
        for row in (
            *result.component_servings,
            *result.member_days,
            *result.member_weeks,
        ):
            assert row.values == NutritionValues(kcal=row.values.kcal)
            assert row.status is NutritionStatus.INCOMPLETE
        assert plans.calculate_plan_nutrition(home, plan_id, pins) == result
        assert database_snapshot(cfg.path) == before
        with pytest.raises(MealPlanNotFoundError):
            plans.calculate_plan_nutrition(uuid4(), plan_id, pins)
        assert database_snapshot(cfg.path) == before
        first, second = (source.version.id for source, _ in setup.sources)
        with pytest.raises(DomainValidationError, match="RecipeVersion"):
            plans.calculate_plan_nutrition(home, plan_id, {**pins, second: pins[first]})
        assert database_snapshot(cfg.path) == before
        assert engine.pool.checkedout() == 0
    finally:
        engine.dispose()


def _known(version, kcal):
    return SimpleNamespace(
        recipe_version_id=version,
        per_base_serving=NutritionValues(
            Decimal(kcal), *(Decimal(1) for _ in range(4))
        ),
        legacy_status=NutritionStatus.COMPLETE,
    )


@pytest.fixture
def assigned_week(tmp_path):
    _, engine, _, people, prior, versions, selected = synthetic_week(
        tmp_path, members=2
    )
    try:
        week = _compose(prior, people, versions, selected)
    finally:
        engine.dispose()
    return week, people


def test_optional_serving_affects_only_recipient_and_only_unknown_fields(assigned_week):
    week, people = assigned_week
    (meal,) = week.compositions
    a, b = [m.id for m in people]
    first, second, dessert = [c.recipe_version_id for c in meal.components]
    pins = {first: _known(first, "10"), second: _known(second, "20")}
    without = calculate_meal_plan_nutrition(week, pins)
    totals = {w.member_id: w for w in without.member_weeks}
    assert totals[a].values == NutritionValues()
    assert totals[b].values.kcal == Decimal(180)
    assert totals[b].status is NutritionStatus.COMPLETE
    extra = _known(dessert, "0.000001")
    extra.per_base_serving = replace(extra.per_base_serving, fiber_g=None)
    pins[dessert] = extra
    result = calculate_meal_plan_nutrition(week, pins)
    days = {(d.member_id, d.local_date): d for d in result.member_days}
    date = next(e.local_date for e in week.events if e.id == meal.event_id)
    assert days[a, date].values.kcal == Decimal("30.000001")
    assert days[a, date].values.protein_g == Decimal("2.5")
    assert days[a, date].values.fiber_g is None
    assert days[a, date].status is NutritionStatus.INCOMPLETE
    assert days[b, date].values.fiber_g == Decimal(2)
    assert days[b, date].values.kcal == Decimal(30)
    assert {w.member_id: w for w in result.member_weeks}[b] == totals[b]
    assert len(result.component_servings) == 5
    assert [r.component.position for r in result.component_servings] == [1, 1, 2, 2, 3]
    assert result.component_servings[-1].serving.member_id == a
    shuffled = replace(
        week,
        compositions=(
            replace(
                meal, servings=meal.servings[::-1], components=meal.components[::-1]
            ),
        ),
    )
    assert (
        calculate_meal_plan_nutrition(shuffled, dict(reversed(pins.items()))) == result
    )

    with pytest.raises(DomainValidationError, match="RecipeVersion"):
        calculate_meal_plan_nutrition(week, {**pins, dessert: pins[first]})


def test_repeated_version_and_multiple_events_count_actual_assignments(assigned_week):
    week, people = assigned_week
    (meal,) = week.compositions
    a, b = [m.id for m in people]
    first, second, _ = [c.recipe_version_id for c in meal.components]
    pins = {first: _known(first, "10"), second: _known(second, "20")}
    date = next(e.local_date for e in week.events if e.id == meal.event_id)
    # A second position with the same version is a separate allocation.
    duplicate = replace(meal.components[2], recipe_version_id=first)
    changed = replace(meal, components=(*meal.components[:2], duplicate))
    changed = replace(
        changed,
        servings=tuple(
            replace(s, portion_servings=Decimal("1.5"))
            if s.member_id == b and s.component_id == meal.components[1].id
            else s
            for s in meal.servings
        ),
    )
    detail = replace(week, compositions=(changed,))
    result = calculate_meal_plan_nutrition(detail, pins)
    assert {
        d.member_id: d.values.kcal for d in result.member_days if d.local_date == date
    } == {a: Decimal(35), b: Decimal(40)}

    # Another event on the same day contributes separately. An unknown
    # non-recipe source cannot disappear from the total.
    other = week.events[0]
    extra_event = replace(other, id=uuid4(), local_date=date, position=2)
    s = next(s for s in week.servings if s.event_id == other.id and s.member_id == a)
    mixed = replace(
        detail,
        events=(*detail.events, extra_event),
        servings=(
            *detail.servings,
            replace(
                s, id=uuid4(), event_id=extra_event.id, portion_servings=Decimal(1)
            ),
        ),
    )
    result = calculate_meal_plan_nutrition(mixed, pins)
    assert {
        d.member_id: d.values.kcal for d in result.member_days if d.local_date == date
    } == {a: Decimal(55), b: Decimal(40)}
    outside = replace(
        extra_event, source_kind=MealSourceKind.EAT_OUT, recipe_version_id=None
    )
    result = calculate_meal_plan_nutrition(
        replace(mixed, events=(*detail.events, outside)), pins
    )
    assert {
        d.member_id: d.values.kcal for d in result.member_days if d.local_date == date
    } == {a: None, b: Decimal(40)}
