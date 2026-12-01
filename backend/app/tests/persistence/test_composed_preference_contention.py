"""SQLite rollback-journal contention at two distinct composition write phases."""

import sqlite3
from contextlib import closing

import pytest
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanUnitOfWork
from app.services.meal_plan_composition_revisions import (
    persist_diagnostic_composition_revision,
)
from app.services.meal_plan_contracts import MealPlanPersistenceConflictError
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _compose,
    _setup,
)
from sqlalchemy import event
from sqlalchemy.exc import OperationalError


@pytest.fixture
def database(tmp_path):
    cfg, engine, _, people, prior, recipes, selections = _setup(tmp_path)
    try:
        draft = _compose(prior, people, recipes, selections)
        with closing(sqlite3.connect(cfg.path)) as db:
            assert db.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",)
            before = tuple(db.iterdump())

        @event.listens_for(engine, "checkout")
        def fail_immediately(connection, _record, _proxy):
            connection.execute("PRAGMA busy_timeout=0")

        yield cfg, engine, draft

        # A fresh connection must see the original history and every child row.
        with closing(sqlite3.connect(cfg.path)) as fresh:
            assert tuple(fresh.iterdump()) == before
    finally:
        engine.dispose()


def test_exclusive_writer_blocks_first_member_snapshot_read(database):
    cfg, engine, draft = database
    with (
        SqlAlchemyMealPlanUnitOfWork(
            engine, enable_internal_composition_writes=True
        ) as scope,
        closing(sqlite3.connect(cfg.path)) as blocker,
    ):
        blocker.execute("BEGIN EXCLUSIVE")
        with pytest.raises(MealPlanPersistenceConflictError) as failure:
            persist_diagnostic_composition_revision(scope, draft)
        cause = failure.value.__cause__
        assert isinstance(cause, OperationalError)
        assert cause.orig.sqlite_errorcode == sqlite3.SQLITE_BUSY
        assert cause.statement.lstrip().startswith("SELECT")
        assert "FROM household_members" in cause.statement


def test_shared_reader_blocks_commit_after_complete_draft_insert(database):
    cfg, engine, draft = database
    with closing(sqlite3.connect(cfg.path)) as reader:
        reader.execute("BEGIN")
        assert reader.execute("SELECT id FROM meal_plans").fetchall() == [
            (draft.plan.supersedes_plan_id.hex,)
        ]
        with SqlAlchemyMealPlanUnitOfWork(
            engine, enable_internal_composition_writes=True
        ) as scope:
            persist_diagnostic_composition_revision(scope, draft)
            assert (
                scope.plans.get_detail(draft.plan.household_id, draft.plan.id) == draft
            )
            with pytest.raises(MealPlanPersistenceConflictError) as failure:
                scope.commit()
            cause = failure.value.__cause__
            assert isinstance(cause, OperationalError)
            assert cause.orig.sqlite_errorcode == sqlite3.SQLITE_BUSY
