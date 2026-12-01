"""Transaction and data-integrity regressions for composed diagnostic DRAFTs."""

import sqlite3
from dataclasses import replace
from uuid import uuid4

import pytest
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyMealPlanReadScope,
    SqlAlchemyMealPlanUnitOfWork,
)
from app.services.household_contracts import HouseholdPersistenceConflictError
from app.services.meal_plan_composition_revisions import (
    persist_diagnostic_composition_revision,
)
from app.services.meal_plan_contracts import (
    MealPlanFoodExclusionConflictError,
    MealPlanIngredientResolutionError,
    MealPlanPersistenceConflictError,
)
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _compose,
    _setup,
)
from sqlalchemy import event


@pytest.fixture
def scenario(tmp_path):
    cfg, engine, home, people, prior, recipes, selections = _setup(tmp_path)
    try:
        draft = _compose(prior, people, recipes, selections)
        food = create_food_catalogue_service(engine).get_by_code("TEST_POTATO")
        assert food is not None
        yield cfg, engine, home.id, people[0].id, food.id, prior, draft
    finally:
        engine.dispose()


def write(engine, draft, **inputs):
    with SqlAlchemyMealPlanUnitOfWork(
        engine, enable_internal_composition_writes=True
    ) as scope:
        persist_diagnostic_composition_revision(scope, draft, **inputs)
        scope.commit()


def assert_rejected(engine, household_id, prior, draft):
    with SqlAlchemyMealPlanReadScope(engine) as scope:
        assert scope.plans.get_detail(household_id, draft.plan.id) is None
        assert scope.plans.get_current(household_id, prior.plan.week_start) == prior
        assert scope.plans.list_history(household_id, prior.plan.week_start) == [
            prior.plan
        ]


def test_stale_stored_state_is_not_masked_by_same_effective_union(scenario):
    _, engine, home, member, food, prior, draft = scenario
    homes = create_household_service(engine)
    captured = {member: homes.list_member_excluded_food_ids(home, member)}
    selected = frozenset({food})
    assert homes.replace_member_excluded_food_ids(
        home, member, expected=captured[member], selected=selected
    )
    with pytest.raises(MealPlanPersistenceConflictError) as failure:
        write(
            engine,
            draft,
            expected_member_exclusions=captured,
            excluded_food_ingredient_ids_by_member={member: selected},
        )
    assert not isinstance(
        failure.value,
        (MealPlanFoodExclusionConflictError, MealPlanIngredientResolutionError),
    )
    assert homes.list_member_excluded_food_ids(home, member) == selected
    assert_rejected(engine, home, prior, draft)


def test_additional_uuid_and_legacy_code_cannot_remove_a_stored_restriction(scenario):
    _, engine, home, member, food, prior, draft = scenario
    with pytest.raises(MealPlanFoodExclusionConflictError):
        write(
            engine,
            draft,
            excluded_food_ingredient_ids_by_member={member: frozenset({food})},
        )
    with pytest.raises(MealPlanFoodExclusionConflictError):
        write(
            engine,
            draft,
            excluded_food_codes_by_member={member: frozenset({"TEST_POTATO"})},
        )
    assert create_household_service(engine).replace_member_excluded_food_ids(
        home, member, expected=frozenset(), selected=frozenset({food})
    )
    with pytest.raises(MealPlanFoodExclusionConflictError):
        write(engine, draft, excluded_food_ingredient_ids_by_member={})
    assert_rejected(engine, home, prior, draft)


def test_missing_foreign_or_unresolvable_inputs_cannot_establish_an_empty_set(scenario):
    _, engine, home, member, _, prior, draft = scenario
    for inputs in (
        {"expected_member_exclusions": {}},
        {"excluded_food_ingredient_ids_by_member": {uuid4(): frozenset()}},
        {"excluded_food_ingredient_ids_by_member": {member: frozenset({uuid4()})}},
        {"excluded_food_codes_by_member": {member: frozenset({"MISSING_FOOD"})}},
        {
            "excluded_food_codes_by_member": {},
            "excluded_food_ingredient_ids_by_member": {},
        },
    ):
        with pytest.raises(MealPlanPersistenceConflictError):
            write(engine, draft, **inputs)
        assert_rejected(engine, home, prior, draft)


def test_update_between_read_and_writer_reservation_aborts_draft(scenario, monkeypatch):
    cfg, engine, home, member, food, prior, draft = scenario
    with sqlite3.connect(cfg.path) as db:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
    other = create_sqlite_engine(cfg)
    homes = create_household_service(other)
    guard = SqlAlchemyMealPlanUnitOfWork.guard_member_exclusions

    def change_then_guard(scope, *, household_id, expected):
        assert expected == {member: frozenset()}
        assert homes.replace_member_excluded_food_ids(
            home, member, expected=frozenset(), selected=frozenset({food})
        )
        guard(scope, household_id=household_id, expected=expected)

    try:
        monkeypatch.setattr(
            SqlAlchemyMealPlanUnitOfWork, "guard_member_exclusions", change_then_guard
        )
        with pytest.raises(MealPlanPersistenceConflictError):
            write(engine, draft)
        assert homes.list_member_excluded_food_ids(home, member) == frozenset({food})
        assert_rejected(engine, home, prior, draft)
    finally:
        other.dispose()


def test_writer_reservation_extends_through_commit(scenario, monkeypatch):
    cfg, engine, home, member, food, prior, draft = scenario
    other = create_sqlite_engine(cfg)

    @event.listens_for(other, "connect")
    def short_timeout(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA busy_timeout=100")

    homes = create_household_service(other)
    guard = SqlAlchemyMealPlanUnitOfWork.guard_member_exclusions
    attempts = []

    def guard_then_contend(scope, *, household_id, expected):
        guard(scope, household_id=household_id, expected=expected)
        with pytest.raises(HouseholdPersistenceConflictError):
            homes.replace_member_excluded_food_ids(
                home, member, expected=frozenset(), selected=frozenset({food})
            )
        attempts.append(member)

    try:
        monkeypatch.setattr(
            SqlAlchemyMealPlanUnitOfWork, "guard_member_exclusions", guard_then_contend
        )
        write(engine, draft)
        assert attempts == [member]
        assert homes.replace_member_excluded_food_ids(
            home, member, expected=frozenset(), selected=frozenset({food})
        )
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            assert scope.plans.get_detail(home, draft.plan.id) == draft
            assert scope.plans.get_detail(home, prior.plan.id) == prior
    finally:
        other.dispose()


@pytest.mark.parametrize("source_failure", ["optional", "unresolved_food"])
def test_bad_row_cannot_disappear_beside_a_valid_row(scenario, source_failure):
    cfg, engine, home, _, food, prior, draft = scenario
    part = draft.compositions[0].components[0]
    # Simulate externally corrupted FK in one disposable case. The real reader
    # must account for both source rows, including the one with no catalogue match.
    with sqlite3.connect(cfg.path) as db:
        db.execute(
            "INSERT INTO food_recipe_ingredients (id,recipe_version_id,food_ingredient_id,position,quantity,"
            "unit,source_amount_text,optional,created_at) VALUES (?,?,?,2,'3','g','3 g',?,CURRENT_TIMESTAMP)",
            (
                uuid4().hex,
                part.recipe_version_id.hex,
                food.hex if source_failure == "optional" else uuid4().hex,
                source_failure == "optional",
            ),
        )
    with pytest.raises(MealPlanIngredientResolutionError):
        write(engine, draft)
    assert_rejected(engine, home, prior, draft)


def test_failure_after_first_component_serving_rolls_back_whole_revision(scenario):
    cfg, engine, home, _, _, prior, draft = scenario
    with sqlite3.connect(cfg.path) as db:
        db.execute(
            "CREATE TRIGGER test_fail_late_serving BEFORE INSERT ON meal_plan_component_servings "
            "WHEN EXISTS (SELECT 1 FROM meal_plan_component_servings) "
            "BEGIN SELECT RAISE(ABORT, 'after first component Serving'); END"
        )
        before = tuple(db.iterdump())
    with pytest.raises(MealPlanPersistenceConflictError):
        write(engine, draft)
    with sqlite3.connect(cfg.path) as db:
        assert tuple(db.iterdump()) == before
    assert_rejected(engine, home, prior, draft)


def test_retry_against_superseded_anchor_cannot_append_again(scenario):
    _, engine, home, _, _, prior, draft = scenario
    write(engine, draft)
    with pytest.raises(MealPlanPersistenceConflictError):
        write(engine, draft)
    with SqlAlchemyMealPlanReadScope(engine) as scope:
        assert scope.plans.get_detail(home, prior.plan.id) == prior
        assert scope.plans.get_current(home, prior.plan.week_start) == draft
        assert {
            plan.id for plan in scope.plans.list_history(home, prior.plan.week_start)
        } == {
            prior.plan.id,
            draft.plan.id,
        }


@pytest.mark.parametrize("source_index, replacement_index", [(1, 0), (0, 1)])
def test_persist_revalidates_exactly_one_predecessor_recipe(
    scenario, source_index, replacement_index
):
    _, engine, home, _, _, prior, draft = scenario
    (composition,) = draft.compositions
    parts = list(composition.components)
    parts[source_index] = replace(
        parts[source_index],
        recipe_version_id=parts[replacement_index].recipe_version_id,
    )
    changed = replace(
        draft, compositions=(replace(composition, components=tuple(parts)),)
    )
    with pytest.raises(MealPlanPersistenceConflictError):
        write(engine, changed)
    assert_rejected(engine, home, prior, changed)
