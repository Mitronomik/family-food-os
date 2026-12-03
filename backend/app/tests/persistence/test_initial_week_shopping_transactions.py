"""Fresh Shopping V2 must hold both owners through the physical SQLite commit."""

import multiprocessing
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from app.db.config import DatabaseConfig
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.initial_week import (
    create_initial_week_shopping_service,
)
from app.persistence.sqlalchemy_core.pantry_composition import create_pantry_service
from app.services.household_contracts import HouseholdPersistenceConflictError
from app.services.shopping_contracts import ShoppingPersistenceError
from app.tests.initial_week_qualification import TechnicalWeekSource
from app.tests.persistence.test_initial_week_generation import _fresh_db, _generate
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414 -- expose the shared pytest fixture
)
from app.tests.persistence.test_initial_week_transactions import (
    _LeasedTestSource,
    _outcome,
    _withdraw,
)
from app.tests.test_initial_admission_receipt_migration import _data_rows
from sqlalchemy import event


def _clock():
    return datetime(2027, 1, 4, 8, tzinfo=UTC)


def _try_concurrent_changes(path, owner_db, seed, result):
    engine = create_sqlite_engine(DatabaseConfig(path=path))
    try:
        # The coordinator is waiting immediately before the SQL COMMIT. Neither
        # operation may succeed, and no new list may be visible on a cold reader.
        with closing(sqlite3.connect(path)) as cold:
            list_count = cold.execute("SELECT COUNT(*) FROM shopping_lists").fetchone()[
                0
            ]
        try:
            _withdraw(owner_db)
        except sqlite3.OperationalError as exc:
            owner_error = exc.sqlite_errorcode
        else:
            owner_error = None
        homes = create_household_service(engine)
        try:
            homes.replace_member_excluded_food_ids(
                seed.household,
                seed.members[1],
                expected=frozenset(),
                selected=frozenset({seed.beef}),
            )
        except HouseholdPersistenceConflictError:
            member_conflict = True
        else:
            member_conflict = False
        stored = homes.list_member_excluded_food_ids(seed.household, seed.members[1])
        result.send((list_count, owner_error, member_conflict, stored))
    finally:
        engine.dispose()
        result.close()


def test_shopping_current_lease_and_preferences_are_locked_until_sql_commit(
    tmp_path, seed
):
    path = tmp_path / "week.sqlite"
    owner_db = tmp_path / "editions.sqlite"
    with closing(sqlite3.connect(owner_db)) as owner:
        owner.execute("CREATE TABLE current_grant (edition TEXT)")
        owner.execute("INSERT INTO current_grant VALUES ('1')")
        owner.commit()

    stages = []

    class OrderedSource(_LeasedTestSource):
        @contextmanager
        def hold_current(self, household_id, week_start):
            # A second database connection detects the physical reservation at
            # entry to the independent authority, before it acquires its own lock.
            with closing(sqlite3.connect(path, timeout=0)) as competitor:
                with pytest.raises(sqlite3.OperationalError) as busy:
                    competitor.execute("BEGIN IMMEDIATE")
                assert busy.value.sqlite_errorcode == sqlite3.SQLITE_BUSY
            with super().hold_current(household_id, week_start) as epoch:
                stages.append("current")
                yield epoch

    with _fresh_db(path, seed) as engine:
        plan = _generate(engine, TechnicalWeekSource(seed.archive), seed)
        source = OrderedSource(seed.archive, owner_db)
        shopping = create_initial_week_shopping_service(engine, source, clock=_clock)

        def compete_at_commit(conn, cursor, statement, params, context, many):
            if statement != "COMMIT":
                return
            assert stages == ["current"]
            ctx = multiprocessing.get_context("spawn")
            reader, writer = ctx.Pipe(duplex=False)
            child = ctx.Process(
                target=_try_concurrent_changes, args=(path, owner_db, seed, writer)
            )
            child.start()
            writer.close()
            try:
                assert _outcome(child, reader) == (
                    0,
                    sqlite3.SQLITE_BUSY,
                    True,
                    frozenset(),
                )
            finally:
                if child.is_alive():
                    child.terminate()
                    child.join(timeout=5)
                reader.close()
            stages.append("before physical commit")

        event.listen(engine, "before_cursor_execute", compete_at_commit)
        try:
            accepted = shopping.generate_diagnostic(seed.household, plan.plan.id)
        finally:
            event.remove(engine, "before_cursor_execute", compete_at_commit)
        assert stages == ["current", "before physical commit"]
        assert accepted.items
        _withdraw(owner_db)
        homes = create_household_service(engine)
        assert homes.replace_member_excluded_food_ids(
            seed.household,
            seed.members[1],
            expected=frozenset(),
            selected=frozenset({seed.beef}),
        )
        assert (
            shopping.get_diagnostic_detail(seed.household, accepted.shopping_list.id)
            == accepted
        )


def test_actual_commit_failure_preserves_previous_list_plan_and_inventory(
    tmp_path, seed
):
    path = tmp_path / "rollback.sqlite"
    source = TechnicalWeekSource(seed.archive)
    with _fresh_db(path, seed) as engine:
        plan = _generate(engine, source, seed)
        shopping = create_initial_week_shopping_service(engine, source, clock=_clock)
        previous = shopping.generate_diagnostic(seed.household, plan.plan.id)
        # A new pantry snapshot must create a successor to the existing list.
        create_pantry_service(engine).add_stock(
            seed.household, food_ingredient_id=seed.beef, quantity=Decimal(25), unit="g"
        )
        before = _data_rows(path)
        denied = []

        def deny_at_commit(conn, cursor, statement, params, context, many):
            if statement != "COMMIT":
                return
            raw = conn.connection.driver_connection
            assert raw.in_transaction
            assert raw.execute("SELECT COUNT(*) FROM shopping_lists").fetchone() == (2,)
            assert (
                raw.execute(
                    "SELECT COUNT(*) FROM shopping_list_items WHERE shopping_list_id<>?",
                    (previous.shopping_list.id.hex,),
                ).fetchone()[0]
                > 0
            )

            def authorize(action, operation, second, database, trigger):
                if action == sqlite3.SQLITE_TRANSACTION and operation == "COMMIT":
                    denied.append(operation)
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK

            raw.set_authorizer(authorize)

        event.listen(engine, "before_cursor_execute", deny_at_commit)
        try:
            with pytest.raises(ShoppingPersistenceError) as failure:
                shopping.generate_diagnostic(seed.household, plan.plan.id)
            assert failure.value.__cause__.orig.sqlite_errorcode == sqlite3.SQLITE_AUTH
        finally:
            event.remove(engine, "before_cursor_execute", deny_at_commit)
        assert denied == ["COMMIT"]
        assert _data_rows(path) == before

    cold = create_sqlite_engine(DatabaseConfig(path=path))
    try:
        shopping = create_initial_week_shopping_service(cold, source, clock=_clock)
        assert (
            shopping.get_diagnostic_detail(seed.household, previous.shopping_list.id)
            == previous
        )
        after = shopping.generate_diagnostic(seed.household, plan.plan.id)
        assert after.shopping_list.supersedes_list_id == previous.shopping_list.id
        assert shopping.generate_diagnostic(seed.household, plan.plan.id) == after
    finally:
        cold.dispose()
