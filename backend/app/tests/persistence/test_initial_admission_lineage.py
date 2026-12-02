"""Cold MealPlan replay against damaged and pre-0047 synthetic histories."""

import sqlite3
from dataclasses import replace
from uuid import uuid4

import pytest
from app.db import migrations
from app.persistence.sqlalchemy_core.meal_plan_repositories import (
    SqlAlchemyMealPlanRepository,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.services.initial_admission_history import (
    InitialAdmissionHistoryInvalid,
    InitialAdmissionHistoryUnavailable,
)
from app.services.meal_plan_contracts import (
    MealPlanPersistenceConflictError,
    MealPlanPersistenceError,
)
from app.tests.persistence.test_initial_admission_history import (
    TechnicalArchive,
    _evidence,
    _technical_graph,
)
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _compose,
    _setup,
    _write,
)
from app.tests.persistence.test_meal_plan_repository import _plan
from sqlalchemy import event


def test_pre_0047_legacy_composed_successor_reads_without_creating_receipt_table(
    tmp_path, monkeypatch
):
    with monkeypatch.context() as patch:
        assert migrations.MIGRATION_MODULES[-1].endswith(
            "0047_meal_plan_initial_admission_receipts"
        )
        patch.setattr(
            migrations, "MIGRATION_MODULES", migrations.MIGRATION_MODULES[:-1]
        )
        config, engine, home, people, prior, recipes, selections = _setup(tmp_path)
    try:
        composed = _compose(prior, people, recipes, selections)
        _write(engine, composed, people)
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            assert scope.plans.get_detail(home.id, prior.plan.id) == prior
            assert scope.plans.get_current(home.id, prior.plan.week_start) == composed
            assert scope.plans.get_detail(uuid4(), composed.plan.id) is None
        with sqlite3.connect(config.path) as db:
            assert (
                db.execute(
                    "SELECT 1 FROM sqlite_master WHERE name='meal_plan_initial_admission_receipts'"
                ).fetchone()
                is None
            )
    finally:
        engine.dispose()


@pytest.mark.parametrize("damage", ["table", "trigger", "marker"])
def test_damaged_receipt_schema_cannot_be_read_as_ordinary_history(tmp_path, damage):
    config, engine, home, _, prior, _, _ = _setup(tmp_path)
    try:
        with sqlite3.connect(config.path) as db:
            if damage == "table":
                db.execute("DROP TABLE meal_plan_initial_admission_receipts")
            elif damage == "trigger":
                db.execute(
                    "DROP TRIGGER trg_meal_plan_initial_admission_receipts_no_update"
                )
                db.execute(
                    "CREATE TRIGGER trg_meal_plan_initial_admission_receipts_no_update "
                    "BEFORE UPDATE ON meal_plan_initial_admission_receipts BEGIN SELECT 1; END"
                )
            else:
                db.execute(
                    "DELETE FROM schema_migrations WHERE migration_id=?",
                    (migrations.admission_receipts_migration.MIGRATION_ID,),
                )
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(MealPlanPersistenceError, match="known schema"),
        ):
            scope.plans.get_detail(home.id, prior.plan.id)
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "damage",
    ["self", "missing", "skipped", "another_week", "another_household", "cycle"],
)
def test_legacy_replay_validates_same_week_and_strict_predecessor(tmp_path, damage):
    config, engine, home, people, prior, recipes, selections = _setup(tmp_path)
    try:
        successor = _compose(prior, people, recipes, selections)
        _write(engine, successor, people)
        with sqlite3.connect(config.path) as db:
            db.execute("DROP TRIGGER trg_meal_plans_no_update")
            if damage == "another_week":
                db.execute(
                    "UPDATE meal_plans SET week_start=date(week_start,'+7 days') WHERE id=?",
                    (prior.plan.id.hex,),
                )
            elif damage == "another_household":
                db.execute(
                    "UPDATE meal_plans SET household_id=? WHERE id=?",
                    (uuid4().hex, prior.plan.id.hex),
                )
            elif damage == "skipped":
                db.execute(
                    "UPDATE meal_plans SET revision_number=3 WHERE id=?",
                    (successor.plan.id.hex,),
                )
            elif damage == "cycle":
                db.execute(
                    "UPDATE meal_plans SET supersedes_plan_id=? WHERE id=?",
                    (successor.plan.id.hex, prior.plan.id.hex),
                )
            else:
                db.execute(
                    "UPDATE meal_plans SET supersedes_plan_id=? WHERE id=?",
                    (
                        successor.plan.id.hex if damage == "self" else uuid4().hex,
                        successor.plan.id.hex,
                    ),
                )
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(MealPlanPersistenceError, match="previous revision"),
        ):
            scope.plans.get_detail(home.id, successor.plan.id)
    finally:
        engine.dispose()


def test_first_composed_graph_requires_a_receipt_and_rejects_successors(tmp_path):
    config, engine, first = _technical_graph(tmp_path)
    try:
        with engine.begin() as connection:
            SqlAlchemyMealPlanRepository(connection)._insert_detail(first)
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid, match="Missing"),
        ):
            scope.plans.get_current(first.plan.household_id, first.plan.week_start)
        with sqlite3.connect(config.path) as db:
            # Even an ordinary revision between a fresh first graph and the
            # requested revision must not conceal that first graph's lineage.
            db.execute(
                "INSERT INTO meal_plan_initial_admission_receipts VALUES (?, '{}', ?)",
                (first.plan.id.hex, "0" * 64),
            )
            previous = first.plan.id
            for number in (2, 3):
                child = uuid4()
                db.execute(
                    "INSERT INTO meal_plans "
                    "(id, household_id, week_start, revision_number, status, config_version, "
                    " supersedes_plan_id, created_at) "
                    "SELECT ?, household_id, week_start, ?, status, config_version, ?, created_at "
                    "FROM meal_plans WHERE id=?",
                    (child.hex, number, previous.hex, first.plan.id.hex),
                )
                previous = child
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid, match="successor"),
        ):
            scope.plans.get_detail(first.plan.household_id, previous)
    finally:
        engine.dispose()


def test_receipt_lookup_is_independent_of_compositions_and_shares_plan_snapshot(
    tmp_path,
):
    config, engine, home, _, prior, _, _ = _setup(tmp_path)
    try:
        with sqlite3.connect(config.path) as db:
            assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        fired = False

        def attach_receipt_after_header(
            connection, cursor, statement, params, context, many
        ):
            nonlocal fired
            if fired or "FROM meal_plans" not in statement:
                return
            fired = True
            with sqlite3.connect(config.path) as writer:
                writer.execute(
                    "INSERT INTO meal_plan_initial_admission_receipts VALUES (?, '{}', ?)",
                    (prior.plan.id.hex, "0" * 64),
                )

        event.listen(engine, "after_cursor_execute", attach_receipt_after_header)
        try:
            with SqlAlchemyMealPlanReadScope(engine) as scope:
                assert scope.plans.get_detail(home.id, prior.plan.id) == prior
        finally:
            event.remove(engine, "after_cursor_execute", attach_receipt_after_header)
        assert fired
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid),
        ):
            scope.plans.get_detail(home.id, prior.plan.id)
    finally:
        engine.dispose()


def _store_admitted_graph(tmp_path):
    config, engine, first = _technical_graph(tmp_path)
    archive_path = tmp_path / "qualification.json"
    receipt = _evidence(archive_path, first, "1")
    with engine.begin() as connection:
        SqlAlchemyMealPlanRepository(connection)._insert_detail(first)
        connection.exec_driver_sql(
            "INSERT INTO meal_plan_initial_admission_receipts VALUES (?, ?, ?)",
            (first.plan.id.hex, receipt.payload_json, receipt.payload_sha256),
        )
    return config, engine, first, TechnicalArchive(archive_path)


def test_generic_ordinary_successor_cannot_inherit_initial_admission(tmp_path):
    config, engine, first, archive = _store_admitted_graph(tmp_path)
    member = first.member_selections[0]
    child = _plan(
        first.plan.household_id,
        member.member_id,
        member.selection_id,
        revision=2,
        supersedes=first.plan.id,
    )
    shift = first.plan.week_start - child.plan.week_start
    child = replace(
        child,
        plan=replace(child.plan, week_start=first.plan.week_start),
        events=tuple(replace(e, local_date=e.local_date + shift) for e in child.events),
    )
    try:
        for available_archive, reason in (
            (None, InitialAdmissionHistoryUnavailable),
            (archive, MealPlanPersistenceConflictError),
        ):
            with engine.begin() as connection:
                plans = SqlAlchemyMealPlanRepository(
                    connection, initial_admission_archive=available_archive
                )
                with pytest.raises(reason):
                    plans.add_detail(child)
        with sqlite3.connect(config.path) as db:
            assert db.execute(
                "SELECT id FROM meal_plans WHERE household_id=? AND week_start=?",
                (first.plan.household_id.hex, first.plan.week_start.isoformat()),
            ).fetchall() == [(first.plan.id.hex,)]
            assert db.execute(
                "SELECT count(*) FROM meal_plan_events WHERE plan_id=?",
                (child.plan.id.hex,),
            ).fetchone() == (0,)
    finally:
        engine.dispose()


def test_receipt_cannot_replay_after_last_composition_header_disappears(tmp_path):
    config, engine, first, archive = _store_admitted_graph(tmp_path)
    try:
        assert len(first.compositions) == 1
        with sqlite3.connect(config.path) as db:
            db.execute("DROP TRIGGER trg_meal_plan_event_compositions_no_delete")
            db.execute(
                "DELETE FROM meal_plan_event_compositions WHERE event_id=?",
                (first.compositions[0].event_id.hex,),
            )
        with (
            SqlAlchemyMealPlanReadScope(
                engine, initial_admission_archive=archive
            ) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid),
        ):
            scope.plans.get_detail(first.plan.household_id, first.plan.id)
    finally:
        engine.dispose()
