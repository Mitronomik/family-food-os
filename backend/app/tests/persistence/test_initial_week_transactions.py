"""Public initial-week generation under real competing transactions and uncertain delivery."""

import json
import multiprocessing
import sqlite3
from contextlib import closing, contextmanager
from datetime import timedelta
from decimal import Decimal
from time import monotonic
from uuid import UUID

import pytest
from app.db.config import DatabaseConfig
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MealSourceKind
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.pantry_composition import create_pantry_service
from app.persistence.sqlalchemy_core.shopping_composition import create_shopping_service
from app.services.household_contracts import HouseholdPersistenceConflictError
from app.services.initial_week_qualification import CurrentAdmissionUnavailable
from app.services.meal_plan_contracts import (
    MealPlanPersistenceConflictError,
    MealPlanPersistenceError,
)
from app.services.meal_plans import MealEventDraft
from app.tests.initial_week_qualification import CHICKEN, TechnicalWeekSource
from app.tests.persistence.test_initial_week_generation import (
    WEEK,
    _assert_fresh_graph,
    _fresh_db,
    _generate,
    _receipt,
)
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414 -- expose the shared pytest fixture
)
from app.tests.test_initial_admission_receipt_migration import _data_rows
from sqlalchemy import event

from scripts.audit_dc4_corpus_readiness_rerun import _meal_plan_service


class _LeasedTestSource(TechnicalWeekSource):
    """The test owner serializes its current-edition change with issue-to-commit use."""

    def __init__(self, path, owner_db):
        super().__init__(path)
        self.owner_db = owner_db

    @contextmanager
    def hold_current(self, household_id, week_start):
        with closing(sqlite3.connect(self.owner_db, isolation_level=None)) as owner:
            owner.execute("BEGIN IMMEDIATE")
            edition = owner.execute("SELECT edition FROM current_grant").fetchone()[0]
            if edition is None:
                raise CurrentAdmissionUnavailable(
                    "Test owner revoked current qualification."
                )
            with TechnicalWeekSource(self.path, edition).hold_current(
                household_id, week_start
            ) as epoch:
                yield epoch
            # Closing the connection releases the lock, including on failure.


def _withdraw(owner_db):
    with closing(sqlite3.connect(owner_db, timeout=0, isolation_level=None)) as owner:
        owner.execute("BEGIN IMMEDIATE")
        changed = owner.execute(
            "UPDATE current_grant SET edition=NULL WHERE edition='1'"
        )
        assert changed.rowcount == 1
        owner.execute("COMMIT")


def _generate_child(
    db, fixture, edition, owner_db, attempted, committing, release, result
):
    engine = create_sqlite_engine(DatabaseConfig(path=db))
    if attempted is not None:

        @event.listens_for(engine, "before_cursor_execute")
        def observe_attempt(conn, cursor, statement, params, context, many):
            if statement == "BEGIN IMMEDIATE":
                attempted.set()

    if committing is not None:

        @event.listens_for(engine, "commit")
        def pause_at_real_commit(connection):
            committing.set()
            assert release.wait(50), "Coordinator never released the real SQLite commit"

    source = (
        TechnicalWeekSource(fixture.archive, edition)
        if owner_db is None
        else _LeasedTestSource(fixture.archive, owner_db)
    )
    try:
        try:
            plan = _generate(engine, source, fixture)
        except MealPlanPersistenceConflictError as exc:
            result.send(("conflict", type(exc).__name__, exc.__cause__ is None))
        else:
            result.send(("plan", plan.plan.id))
    finally:
        result.close()
        engine.dispose()


@contextmanager
def _running(
    ctx,
    db,
    fixture,
    *,
    edition="1",
    owner_db=None,
    attempted=None,
    committing=None,
    release=None,
):
    reader, writer = ctx.Pipe(duplex=False)
    process = ctx.Process(
        target=_generate_child,
        args=(
            db,
            fixture,
            edition,
            owner_db,
            attempted,
            committing,
            release,
            writer,
        ),
    )
    process.start()
    writer.close()
    try:
        yield process, reader
    finally:
        if release is not None:
            release.set()
        process.join(timeout=5)
        if process.is_alive():
            process.terminate()
            process.join(timeout=5)
        reader.close()


def _wait_for(signal, child):
    deadline = monotonic() + 40
    while not signal.wait(0.1):
        assert child.exitcode is None, (
            f"Generator exited before the expected transaction step ({child.exitcode})"
        )
        assert monotonic() < deadline, "Timed out waiting for the real transaction step"


def _outcome(child, reader):
    assert reader.poll(40), "Generator failed to return"
    response = reader.recv()
    child.join(timeout=10)
    assert child.exitcode == 0
    return response


def _plan_ids_and_receipts(db, fixture):
    with closing(sqlite3.connect(db)) as conn:
        return conn.execute(
            "SELECT p.id, r.payload_sha256 FROM meal_plans p "
            "LEFT JOIN meal_plan_initial_admission_receipts r ON r.plan_id=p.id "
            "WHERE p.household_id=? AND p.week_start=?",
            (fixture.household.hex, WEEK.isoformat()),
        ).fetchall()


@pytest.mark.parametrize("later_edition", ["1", "2"])
def test_two_processes_generate_one_week_for_matching_or_conflicting_editions(
    tmp_path, seed, later_edition
):
    db = tmp_path / "competing.sqlite"
    ctx = multiprocessing.get_context("spawn")
    committing, release, second_attempt = ctx.Event(), ctx.Event(), ctx.Event()
    with (
        _fresh_db(db, seed) as engine,
        _running(
            ctx,
            db,
            seed,
            committing=committing,
            release=release,
        ) as (first, answer),
    ):
        _wait_for(committing, first)
        assert _plan_ids_and_receipts(db, seed) == []
        with _running(
            ctx, db, seed, edition=later_edition, attempted=second_attempt
        ) as (second, other_answer):
            _wait_for(second_attempt, second)
            release.set()
            kind, plan = _outcome(first, answer)
            assert kind == "plan"
            other = _outcome(second, other_answer)
        if later_edition == "1":
            assert other == ("plan", plan)
        else:
            # A different intent reaches the service-level conflict. SQLite
            # lock contention would carry a driver cause instead.
            assert other == (
                "conflict",
                MealPlanPersistenceConflictError.__name__,
                True,
            )
        receipt = _receipt(
            engine, TechnicalWeekSource(seed.archive), seed.household, plan
        )
        assert json.loads(receipt.payload_json)["inputs"]["policy"]["revision"] == "1"
        assert _plan_ids_and_receipts(db, seed) == [(plan.hex, receipt.payload_sha256)]


def test_generation_holds_current_qualification_and_member_exclusions_through_commit(
    tmp_path, seed
):
    db, owner_db = tmp_path / "week.sqlite", tmp_path / "test-owner.sqlite"
    with closing(sqlite3.connect(owner_db)) as owner:
        owner.execute("CREATE TABLE current_grant (edition TEXT)")
        owner.execute("INSERT INTO current_grant VALUES ('1')")
        owner.commit()
    ctx = multiprocessing.get_context("spawn")
    committing, release = ctx.Event(), ctx.Event()
    with (
        _fresh_db(db, seed) as engine,
        _running(
            ctx,
            db,
            seed,
            owner_db=owner_db,
            committing=committing,
            release=release,
        ) as (worker, answer),
    ):
        _wait_for(committing, worker)
        assert _plan_ids_and_receipts(db, seed) == []
        # The independent owner and the real Household service both try to
        # change their inputs while the plan is ready but not committed.
        with pytest.raises(sqlite3.OperationalError) as busy:
            _withdraw(owner_db)
        assert busy.value.sqlite_errorcode == sqlite3.SQLITE_BUSY
        homes = create_household_service(engine)
        member = seed.members[1]  # receives beef in the synthetic qualified lunch
        change = {"expected": frozenset(), "selected": frozenset({seed.beef})}
        with pytest.raises(HouseholdPersistenceConflictError):
            homes.replace_member_excluded_food_ids(seed.household, member, **change)
        assert (
            homes.list_member_excluded_food_ids(seed.household, member) == frozenset()
        )
        release.set()
        kind, plan = _outcome(worker, answer)
        assert kind == "plan"
        assert homes.replace_member_excluded_food_ids(seed.household, member, **change)
        leased = _LeasedTestSource(seed.archive, owner_db)
        with pytest.raises(MealPlanPersistenceConflictError):
            _generate(engine, leased, seed)
        # A separate, real revocation now wins before a future admission.
        _withdraw(owner_db)
        assert homes.replace_member_excluded_food_ids(
            seed.household,
            member,
            expected=frozenset({seed.beef}),
            selected=frozenset(),
        )
        with pytest.raises(CurrentAdmissionUnavailable):
            _generate(engine, leased, seed)
        receipt = _receipt(engine, leased, seed.household, plan)
        inputs = json.loads(receipt.payload_json)["inputs"]
        stored = {m["member_id"]: m["stored"] for m in inputs["members"]}
        assert stored == {str(seed.members[0]): [str(seed.beef)], str(member): []}
        assert _plan_ids_and_receipts(db, seed) == [(plan.hex, receipt.payload_sha256)]


def test_lost_reply_after_durable_commit_retries_the_same_complete_plan(tmp_path, seed):
    db = tmp_path / "lost-reply.sqlite"
    source = TechnicalWeekSource(seed.archive)
    observed = []

    class LostReply(RuntimeError):
        pass

    with _fresh_db(db, seed) as engine:

        @event.listens_for(engine, "checkin")
        def fail_after_independent_reader_observes_commit(dbapi_connection, record):
            rows = _plan_ids_and_receipts(db, seed)
            if rows and not observed:
                observed.extend(rows)
                raise LostReply(
                    "Injected after independent SQLite read observed the commit"
                )

        try:
            with pytest.raises(LostReply):
                _generate(engine, source, seed)
        finally:
            event.remove(
                engine, "checkin", fail_after_independent_reader_observes_commit
            )
    retry = create_sqlite_engine(DatabaseConfig(path=db))
    try:
        restored = _generate(retry, TechnicalWeekSource(seed.archive), seed)
        _assert_fresh_graph(restored, seed)
        receipt = _receipt(retry, source, seed.household, restored.plan.id)
        assert (
            _plan_ids_and_receipts(db, seed)
            == observed
            == [(restored.plan.id.hex, receipt.payload_sha256)]
        )
    finally:
        retry.dispose()


def test_sqlite_commit_failure_after_verified_savepoint_rolls_back_complete_week(
    tmp_path, seed, monkeypatch
):
    db = tmp_path / "commit-failure.sqlite"
    source = TechnicalWeekSource(seed.archive)
    with _fresh_db(db, seed) as engine:
        plans = _meal_plan_service(engine)
        previous = WEEK - timedelta(days=7)
        old_plan = plans.create_plan_revision(
            household_id=seed.household,
            week_start=previous,
            member_selection_ids={
                m: plans.get_current_member_pattern(seed.household, m).selection.id
                for m in seed.members
            },
            events=tuple(
                MealEventDraft(
                    previous + timedelta(days=i),
                    1,
                    MealRole.LUNCH,
                    MealSourceKind.COOK_RECIPE,
                    {m: Decimal(1) for m in seed.members},
                    UUID(seed.versions[CHICKEN]),
                )
                for i in range(7)
            ),
        )
        create_pantry_service(engine).add_stock(
            seed.household, food_ingredient_id=seed.beef, quantity=Decimal(50), unit="g"
        )
        old_list = create_shopping_service(engine).generate(
            seed.household, old_plan.plan.id
        )
        assert old_list.items
        before = _data_rows(db)
        issued = {p: p.read_bytes() for p in seed.archive.glob("edition-*.json")}
        assert issued

        stages = []
        original_restore = source.restore_qualification

        def observe_historical_read(*args):
            restored = original_restore(*args)
            if stages == ["receipt inserted"] and restored is not None:
                stages.append("stored decision restored")
            return restored

        monkeypatch.setattr(source, "restore_qualification", observe_historical_read)

        def refuse_durable_commit(action, operation, second, database, trigger):
            if (
                action == sqlite3.SQLITE_TRANSACTION
                and operation == "COMMIT"
                and stages[-1] == "savepoint released"
            ):
                stages.append("outer commit refused")
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        @event.listens_for(engine, "after_cursor_execute")
        def observe_write(conn, cursor, statement, params, context, many):
            if statement.startswith("INSERT INTO meal_plan_initial_admission_receipts"):
                stages.append("receipt inserted")
            elif statement.startswith("RELEASE SAVEPOINT") and stages == [
                "receipt inserted",
                "stored decision restored",
            ]:
                # Arm the real SQLite connection only after the actual nested
                # transaction succeeded; permit rollback and later cleanup.
                stages.append("savepoint released")
                conn.connection.driver_connection.set_authorizer(refuse_durable_commit)

        try:
            with pytest.raises(MealPlanPersistenceError) as failure:
                _generate(engine, source, seed)
            assert stages and stages[-1] == "outer commit refused", (
                stages,
                failure.value.__cause__,
            )
            assert failure.value.__cause__.orig.sqlite_errorcode == sqlite3.SQLITE_AUTH
        finally:
            event.remove(engine, "after_cursor_execute", observe_write)
        assert stages == [
            "receipt inserted",
            "stored decision restored",
            "savepoint released",
            "outer commit refused",
        ]

    # A new read-only SQLite connection compares all application rows, including
    # receipts, every child table, the previous plan/list, Pantry and input facts.
    assert _plan_ids_and_receipts(db, seed) == []
    assert _data_rows(db) == before
    assert all(path.read_bytes() == contents for path, contents in issued.items())
    retry = create_sqlite_engine(DatabaseConfig(path=db))
    try:
        restored = _generate(retry, TechnicalWeekSource(seed.archive), seed)
        _assert_fresh_graph(restored, seed)
        receipt = _receipt(
            retry, TechnicalWeekSource(seed.archive), seed.household, restored.plan.id
        )
        assert _plan_ids_and_receipts(db, seed) == [
            (restored.plan.id.hex, receipt.payload_sha256)
        ]
    finally:
        retry.dispose()
