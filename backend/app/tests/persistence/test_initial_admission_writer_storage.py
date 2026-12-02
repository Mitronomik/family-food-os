"""Transactional storage tests using disposable SQLite databases and technical grants."""

import multiprocessing
import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyInitialMealPlanUnitOfWork,
    SqlAlchemyMealPlanReadScope,
    SqlAlchemyMealPlanUnitOfWork,
)
from app.services.initial_admission_history import InitialAdmissionHistoryInvalid
from app.services.meal_plan_contracts import MealPlanPersistenceConflictError
from app.tests.persistence.test_initial_admission_history import (
    TechnicalArchive,
    _evidence,
    _technical_graph,
)
from sqlalchemy import event

_TABLES = (
    "meal_plans",
    "meal_plan_member_selections",
    "meal_plan_member_reference_methodology_pins",
    "meal_plan_events",
    "servings",
    "meal_plan_event_compositions",
    "meal_plan_event_components",
    "meal_plan_component_servings",
    "meal_plan_initial_admission_receipts",
)


@pytest.fixture
def prepared(tmp_path):
    config, engine, detail = _technical_graph(tmp_path)
    path = tmp_path / "qualification.json"
    try:
        receipt = _evidence(path, detail, "1", config)
        yield config, engine, detail, path, receipt
    finally:
        engine.dispose()


def _counts(config):
    with closing(sqlite3.connect(config.path)) as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        return {
            name: db.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
            for name in _TABLES
        }


def test_only_reserved_initial_scope_persists_graph_and_verified_receipt(prepared):
    config, engine, detail, path, receipt = prepared
    archive = TechnicalArchive(path)
    household = detail.plan.household_id
    plan_id = detail.plan.id
    before = _counts(config)
    for enable_diagnostic in (False, True):
        with SqlAlchemyMealPlanUnitOfWork(
            engine, enable_internal_composition_writes=enable_diagnostic
        ) as ordinary:
            assert not hasattr(ordinary.plans, "_insert_validated_initial_detail")
            with pytest.raises(MealPlanPersistenceConflictError):
                ordinary.plans.add_detail(detail)
    with SqlAlchemyInitialMealPlanUnitOfWork(
        engine, initial_admission_archive=archive
    ) as scope:
        restored = scope.plans._insert_validated_initial_detail(detail, receipt)
        assert restored.plan == detail.plan
        assert scope.plans.get_initial_admission_receipt(household, plan_id) == receipt
        # The complete graph and receipt are still private to the transaction.
        assert _counts(config) == before
        with pytest.raises(MealPlanPersistenceConflictError):
            scope.plans._insert_validated_initial_detail(detail, receipt)
        scope.commit()
    with SqlAlchemyMealPlanReadScope(engine, initial_admission_archive=archive) as read:
        assert read.plans.get_initial_admission_receipt(household, plan_id) == receipt
        assert read.plans.get_initial_admission_receipt(uuid4(), plan_id) is None
        ordinary = read.plans.get_current(
            household, detail.plan.week_start - timedelta(days=7)
        )
        assert ordinary is not None
        assert (
            read.plans.get_initial_admission_receipt(household, ordinary.plan.id)
            is None
        )
    after = _counts(config)
    assert after["meal_plans"] == before["meal_plans"] + 1
    assert (
        after["meal_plan_initial_admission_receipts"]
        == before["meal_plan_initial_admission_receipts"] + 1
    )


@pytest.mark.parametrize("table", _TABLES)
def test_failure_at_each_graph_or_receipt_insert_preserves_old_rows_after_caught_error(
    prepared, table
):
    config, engine, detail, path, receipt = prepared
    before = _counts(config)

    def abort_after_insert(conn, cursor, statement, params, ctx, many):
        if statement.startswith(f"INSERT INTO {table} "):
            raise RuntimeError("injected partial write")

    with SqlAlchemyInitialMealPlanUnitOfWork(
        engine, initial_admission_archive=TechnicalArchive(path)
    ) as scope:
        event.listen(engine, "after_cursor_execute", abort_after_insert)
        try:
            with pytest.raises(RuntimeError, match="injected partial write"):
                scope.plans._insert_validated_initial_detail(detail, receipt)
        finally:
            event.remove(engine, "after_cursor_execute", abort_after_insert)
        assert (
            scope.plans.get_current(detail.plan.household_id, detail.plan.week_start)
            is None
        )
        scope.commit()
    assert _counts(config) == before


def test_conflicting_input_or_unverifiable_archive_never_commits_partial_graph(
    prepared, tmp_path
):
    config, engine, detail, _, receipt = prepared
    second_path = tmp_path / "second-qualification.json"
    _evidence(second_path, detail, "2", config)
    before = _counts(config)
    with SqlAlchemyInitialMealPlanUnitOfWork(
        engine, initial_admission_archive=TechnicalArchive(second_path)
    ) as scope:
        with pytest.raises(MealPlanPersistenceConflictError):
            scope.plans._insert_validated_initial_detail(
                detail, replace(receipt, input_digest="0" * 64)
            )
        with pytest.raises(InitialAdmissionHistoryInvalid):
            scope.plans._insert_validated_initial_detail(detail, receipt)
        scope.commit()
    assert _counts(config) == before


def test_writer_reservation_precedes_data_reads_and_contention_is_typed(prepared):
    config, engine, _, path, _ = prepared
    other = create_sqlite_engine(config)

    @event.listens_for(other, "connect")
    def short_timeout(db, record):
        db.execute("PRAGMA busy_timeout=1")

    try:
        with (
            SqlAlchemyInitialMealPlanUnitOfWork(
                engine, initial_admission_archive=TechnicalArchive(path)
            ),
            pytest.raises(MealPlanPersistenceConflictError),
            SqlAlchemyInitialMealPlanUnitOfWork(
                other, initial_admission_archive=TechnicalArchive(path)
            ),
        ):
            pytest.fail("A concurrent initial writer entered the scope")
        # A failed reservation returns a clean connection to the independent pool.
        with SqlAlchemyInitialMealPlanUnitOfWork(
            other, initial_admission_archive=TechnicalArchive(path)
        ) as retry:
            retry.commit()
    finally:
        other.dispose()


def _read_or_insert_in_another_process(
    config, path, detail, receipt, attempting, results
):
    engine = create_sqlite_engine(config)

    @event.listens_for(engine, "before_cursor_execute")
    def ready(conn, cursor, sql, params, ctx, many):
        if sql == "BEGIN IMMEDIATE":
            attempting.set()

    try:
        with SqlAlchemyInitialMealPlanUnitOfWork(
            engine, initial_admission_archive=TechnicalArchive(path)
        ) as scope:
            current = scope.plans.get_current(
                detail.plan.household_id, detail.plan.week_start
            )
            if current is None:
                scope.plans._insert_validated_initial_detail(detail, receipt)
                scope.commit()
                results.put("insert")
            else:
                stored = scope.plans.get_initial_admission_receipt(
                    detail.plan.household_id, current.plan.id
                )
                results.put(("replay", current.plan.id, stored == receipt))
    finally:
        engine.dispose()


def test_second_process_recovers_complete_committed_winner(prepared):
    config, engine, detail, path, receipt = prepared
    ctx = multiprocessing.get_context("spawn")
    attempting, results = ctx.Event(), ctx.Queue()
    worker = ctx.Process(
        target=_read_or_insert_in_another_process,
        args=(config, path, detail, receipt, attempting, results),
    )
    try:
        with SqlAlchemyInitialMealPlanUnitOfWork(
            engine, initial_admission_archive=TechnicalArchive(path)
        ) as scope:
            worker.start()
            assert attempting.wait(30)
            scope.plans._insert_validated_initial_detail(detail, receipt)
            scope.commit()
        worker.join(timeout=30)
        assert worker.exitcode == 0
        assert results.get(timeout=5) == ("replay", detail.plan.id, True)
        assert _counts(config)["meal_plan_initial_admission_receipts"] == 1
    finally:
        if worker.is_alive():
            worker.terminate()
            worker.join(timeout=10)
        results.close()


def test_foreign_key_failure_after_graph_rows_is_atomic(prepared):
    config, engine, detail, path, receipt = prepared
    before = _counts(config)

    def try_orphan(connection, cursor, statement, params, ctx, many):
        if statement.startswith("INSERT INTO meal_plan_event_components "):
            connection.exec_driver_sql(
                "INSERT INTO meal_plan_member_selections (plan_id, member_id, selection_id) VALUES (?, ?, ?)",
                (uuid4().hex, uuid4().hex, uuid4().hex),
            )

    with SqlAlchemyInitialMealPlanUnitOfWork(
        engine, initial_admission_archive=TechnicalArchive(path)
    ) as scope:
        event.listen(engine, "before_cursor_execute", try_orphan)
        try:
            with pytest.raises(MealPlanPersistenceConflictError) as failure:
                scope.plans._insert_validated_initial_detail(detail, receipt)
            assert (
                failure.value.__cause__.orig.sqlite_errorcode
                == sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY
            )
        finally:
            event.remove(engine, "before_cursor_execute", try_orphan)
        scope.commit()
    assert _counts(config) == before
