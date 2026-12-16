"""New COOK_RECIPE pins vs. immutable history on disposable SQLite databases."""

import sqlite3
from contextlib import closing
from dataclasses import fields, replace
from decimal import Decimal
from enum import StrEnum
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from app.domain.meal_compositions import (
    MealComponentDraft,
    MealCourseKind,
    MealEventCompositionDraft,
    MemberComponentServingDraft,
)
from app.domain.meal_plans import MealPlanStatus, MealSourceKind
from app.persistence.sqlalchemy_core.food_recipe_uow import (
    SqlAlchemyRecipeCatalogueUnitOfWork,
)
from app.persistence.sqlalchemy_core.meal_plan_repositories import (
    SqlAlchemyMealPlanRepository,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyMealPlanReadScope,
    SqlAlchemyMealPlanUnitOfWork,
)
from app.services.meal_plan_composition_revisions import (
    make_complete_diagnostic_revision,
)
from app.services.meal_plan_contracts import MealPlanPersistenceConflictError
from app.services.meal_plans import MealEventDraft, MealPlanValidationError
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _rule,
    _setup,
    _write,
)
from app.tests.persistence.test_meal_plan_repository import _plan
from app.tests.test_initial_admission_receipt_migration import _data_rows
from sqlalchemy import event

from scripts.audit_dc4_corpus_readiness_rerun import _meal_plan_service


@pytest.fixture
def week(tmp_path):
    cfg, engine, _, people, prior, versions, selections = _setup(tmp_path)
    try:
        yield cfg.path, engine, prior, versions, people, selections
        assert engine.pool.checkedout() == 0
    finally:
        engine.dispose()


def _deactivate(path, code="SECOND_TEST"):
    with closing(sqlite3.connect(path, timeout=0)) as db, db:
        assert (
            db.execute(
                "UPDATE food_recipes SET is_active=0 WHERE canonical_code=? AND is_active=1",
                (code,),
            ).rowcount
            == 1
        )


def _manual(engine, prior, last, status=MealPlanStatus.CONFIRMED):
    (pin,) = prior.member_selections
    return _meal_plan_service(engine).create_plan_revision(
        household_id=prior.plan.household_id,
        week_start=prior.plan.week_start,
        member_selection_ids={pin.member_id: pin.selection_id},
        status=status,
        events=[
            MealEventDraft(
                e.local_date,
                e.position,
                e.role,
                e.source_kind,
                {pin.member_id: Decimal(1)},
                last if e == prior.events[-1] else e.recipe_version_id,
            )
            for e in prior.events
        ],
    )


def test_uuid_comparison_and_storage_cannot_identify_different_recipes(week):
    path, engine, prior, versions, _, _ = week
    active = versions["SECOND_TEST"]
    inactive = versions["FIRST_TEST"]
    _deactivate(path, "FIRST_TEST")

    class OtherPin(UUID):
        @property
        def hex(self):
            return inactive.hex

    # A set would merge this with the earlier active pin, but SQLAlchemy
    # would bind the inactive version for the last event.
    last = OtherPin(int=active.int)
    assert last == prior.events[0].recipe_version_id and last.hex == inactive.hex
    before = _data_rows(path)
    with pytest.raises(MealPlanValidationError, match="Invalid COOK_RECIPE pin") as err:
        _manual(engine, prior, last)
    assert type(err.value.__cause__) is MealPlanPersistenceConflictError
    assert _data_rows(path) == before


def test_old_pin_of_active_owner_is_not_replaced_by_latest(week):
    _, engine, prior, versions, _, _ = week
    original = versions["SECOND_TEST"]
    newer = uuid4()
    with SqlAlchemyRecipeCatalogueUnitOfWork(engine) as scope:
        old = scope.versions.get_detail(original)
        revised = replace(
            old,
            version=replace(
                old.version,
                id=newer,
                version_number=2,
                created_from_version_id=original,
                source_version="v2",
                source_document_sha256="b" * 64,
            ),
            ingredients=tuple(
                replace(i, id=uuid4(), recipe_version_id=newer) for i in old.ingredients
            ),
            steps=tuple(
                replace(i, id=uuid4(), recipe_version_id=newer) for i in old.steps
            ),
        )
        scope.versions.add_detail(revised)
        assert scope.versions.get_current_verified(old.recipe.id).version.id == newer
        scope.commit()
    saved = _manual(engine, prior, original)
    with SqlAlchemyMealPlanReadScope(engine) as read:
        restored = read.plans.get_detail(saved.plan.household_id, saved.plan.id)
        assert {e.recipe_version_id for e in restored.events} == {original}


@pytest.mark.parametrize("status", list(MealPlanStatus))
def test_late_inactive_pin_without_optional_guards_and_history(week, status):
    path, engine, prior, versions, _, _ = week
    saved = _manual(engine, prior, versions["FIRST_TEST"], status)
    _deactivate(path, "FIRST_TEST")
    before = _data_rows(path)
    with pytest.raises(MealPlanValidationError, match="COOK_RECIPE.*not active") as err:
        _manual(engine, saved, versions["FIRST_TEST"], status)
    assert type(err.value.__cause__) is MealPlanPersistenceConflictError
    engine.dispose()
    home = saved.plan.household_id
    with SqlAlchemyMealPlanReadScope(engine) as read:
        assert read.plans.get_detail(home, saved.plan.id) == saved
        assert read.plans.get_current(home, saved.plan.week_start) == saved
        assert read.plans.list_history(home, saved.plan.week_start) == [
            prior.plan,
            saved.plan,
        ]
    assert _data_rows(path) == before


@pytest.mark.parametrize("case", ["missing", "not active", "untyped event"])
def test_repository_conflict_caught_and_committed_has_no_partial_rows(week, case):
    path, engine, prior, versions, _, _ = week
    (pin,) = prior.member_selections
    detail = _plan(
        prior.plan.household_id,
        pin.member_id,
        pin.selection_id,
        revision=2,
        supersedes=prior.plan.id,
    )
    last = uuid4() if case == "missing" else versions["FIRST_TEST"]
    _deactivate(path, "FIRST_TEST")
    detail = replace(
        detail,
        events=tuple(
            replace(
                e,
                role=prior.events[0].role,
                source_kind=MealSourceKind.COOK_RECIPE,
                recipe_version_id=last
                if e == detail.events[-1]
                else versions["SECOND_TEST"],
                source_reference=None,
            )
            for e in detail.events
        ),
    )
    if case == "untyped event":

        class OtherKind(StrEnum):
            COOK_RECIPE = "COOK_RECIPE"

        original = detail.events[-1]
        foreign = SimpleNamespace(
            **{f.name: getattr(original, f.name) for f in fields(original)}
        )
        foreign.source_kind = OtherKind.COOK_RECIPE
        detail = replace(detail, events=(*detail.events[:-1], foreign))
    before = _data_rows(path)
    with SqlAlchemyMealPlanUnitOfWork(engine) as scope:
        with pytest.raises(MealPlanPersistenceConflictError, match=case):
            scope.plans.add_detail(detail)
        scope.commit()
    assert _data_rows(path) == before


def test_copied_standalone_is_checked_even_when_all_components_are_active(week):
    path, engine, prior, versions, people, selections = week
    # The dessert is a standalone event only, not a component of this proposal.
    saved = _manual(engine, prior, versions["DESSERT_TEST"])
    anchor = saved.events[1]
    proposal = MealEventCompositionDraft(
        saved.plan.id,
        anchor.id,
        (
            MealComponentDraft(
                anchor.id, 1, MealCourseKind.FIRST, versions["FIRST_TEST"]
            ),
            MealComponentDraft(
                anchor.id, 2, MealCourseKind.SECOND, versions["SECOND_TEST"]
            ),
        ),
        tuple(
            MemberComponentServingDraft(anchor.id, pos, people[0].id, Decimal(1))
            for pos in (1, 2)
        ),
    )
    draft = make_complete_diagnostic_revision(
        prior=saved,
        proposal=proposal,
        rule=_rule(),
        selection_details=selections,
        created_at=saved.plan.created_at,
    )
    _deactivate(path, "DESSERT_TEST")
    before = _data_rows(path)
    with pytest.raises(
        MealPlanPersistenceConflictError, match="COOK_RECIPE.*not active"
    ):
        _write(engine, draft, people)
    assert _data_rows(path) == before


def test_writer_reservation_precedes_activity_read_and_survives_to_commit(week):
    path, engine, prior, versions, _, _ = week
    attempts = []

    def contend(phase):
        with pytest.raises(sqlite3.OperationalError) as err:
            _deactivate(path)
        assert err.value.sqlite_errorcode == sqlite3.SQLITE_BUSY
        attempts.append(phase)

    @event.listens_for(engine, "before_cursor_execute")
    def on_read(conn, cursor, statement, params, context, many):
        if "JOIN food_recipes" in statement and "food_recipe_versions" in statement:
            contend("read")

    @event.listens_for(engine, "commit")
    def on_commit(conn):
        contend("commit")

    saved = _manual(engine, prior, versions["SECOND_TEST"])
    assert attempts == ["read", "commit"]
    _deactivate(path)
    assert (
        _meal_plan_service(engine).get_plan(saved.plan.household_id, saved.plan.id)
        == saved
    )


def test_deactivation_between_successor_read_and_reservation_rejects_stale_snapshot(
    week, monkeypatch
):
    path, engine, prior, versions, _, _ = week
    engine.dispose()
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
    guard = SqlAlchemyMealPlanRepository._guard_cook_recipes
    snapshots = []

    def deactivate_first(repo, events):
        _deactivate(path)
        snapshots.append(_data_rows(path))
        guard(repo, events)

    monkeypatch.setattr(
        SqlAlchemyMealPlanRepository, "_guard_cook_recipes", deactivate_first
    )
    with pytest.raises(MealPlanValidationError, match="Concurrent COOK_RECIPE") as err:
        _manual(engine, prior, versions["SECOND_TEST"])
    assert isinstance(err.value.__cause__, MealPlanPersistenceConflictError)
    assert snapshots == [_data_rows(path)]
    assert (
        _meal_plan_service(engine).get_current_plan(
            prior.plan.household_id, prior.plan.week_start
        )
        == prior
    )


def test_failure_after_header_and_events_rolls_back_whole_revision(week):
    path, engine, prior, versions, _, _ = week
    with closing(sqlite3.connect(path)) as db:
        db.execute(
            "CREATE TRIGGER test_fail_serving BEFORE INSERT ON servings "
            "WHEN (SELECT count(*) FROM meal_plan_events) = 14 "
            "BEGIN SELECT RAISE(ABORT, 'after seven more events'); END"
        )
    before = _data_rows(path)
    with pytest.raises(MealPlanValidationError) as err:
        _manual(engine, prior, versions["SECOND_TEST"])
    assert "after seven more events" in str(err.value.__cause__.__cause__)
    assert _data_rows(path) == before
