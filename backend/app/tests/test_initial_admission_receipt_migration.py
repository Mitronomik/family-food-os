"""0047 storage and upgrade/restore on disposable SQLite workspaces."""

import hashlib
import json
import sqlite3
from contextlib import closing, contextmanager
from uuid import UUID, uuid4

import pytest
from app.db import migrations
from app.db.config import DATABASE_PATH_ENV, DatabaseConfig
from app.db.migration_lineage import inspect_migration_lineage
from app.db.paths import USER_DATA_DIR_ENV, resolve_user_data_paths
from app.db.startup_compatibility import StartupSchemaCompatibilityError
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.meal_plan_tables import (
    meal_plan_initial_admission_receipts_table,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.services.backup import backup_sqlite_database
from app.services.startup import initialize_startup
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _compose,
    _setup,
    _write,
)
from app.tests.persistence.test_shopping_composition_v1b import NOW, _internal
from app.tests.persistence.test_shopping_persistence import _service

from launcher.restore.contracts import RestoreOutcome
from launcher.restore.engine import execute_restore
from launcher.tests.restore_fixtures import make_workspace, request_for, stub_services
from scripts import evidence_registry

OLD = "0046_evidence_registry_v1"
NEW = "0047_meal_plan_initial_admission_receipts"
TABLE = "meal_plan_initial_admission_receipts"
INSERT = f"INSERT INTO {TABLE}(plan_id, payload_json, payload_sha256) VALUES (?, ?, ?)"


@contextmanager
def _at_0046(monkeypatch):
    modules = migrations.MIGRATION_MODULES
    cutoff = modules.index(f"app.migrations.versions.{OLD}") + 1
    with monkeypatch.context() as patch:
        patch.setattr(migrations, "MIGRATION_MODULES", modules[:cutoff])
        yield


def _insert_parent(db):
    home = uuid4().hex
    plan = uuid4().hex
    db.execute(
        "INSERT INTO households (id, name, timezone, created_at, updated_at) "
        "VALUES (?, 'Test', 'Europe/Moscow', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
        (home,),
    )
    db.execute(
        "INSERT INTO meal_plans (id, household_id, week_start, revision_number, "
        "status, config_version, created_at) "
        "VALUES (?, ?, '2026-11-02', 1, 'DRAFT', 'test', CURRENT_TIMESTAMP)",
        (plan, home),
    )
    return plan


def _fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _data_rows(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        return sorted(sql for sql in db.iterdump() if sql.startswith("INSERT INTO "))


def test_physical_receipt_schema_and_append_only_constraints(tmp_path):
    config = DatabaseConfig(tmp_path / "synthetic.sqlite")
    assert NEW in migrations.apply_migrations(config)
    assert migrations.apply_migrations(config) == []
    with closing(sqlite3.connect(config.path)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA recursive_triggers = OFF")
        assert inspect_migration_lineage(db).is_current_head
        columns = db.execute(f"PRAGMA table_info({TABLE})").fetchall()
        assert [(r[1], r[3], r[5]) for r in columns] == [
            ("plan_id", 1, 1),
            ("payload_json", 1, 0),
            ("payload_sha256", 1, 0),
        ]
        foreign_keys = db.execute(f"PRAGMA foreign_key_list({TABLE})").fetchall()
        assert [(r[2], r[3], r[4], r[6]) for r in foreign_keys] == [
            ("meal_plans", "plan_id", "id", "RESTRICT")
        ]
        parent = _insert_parent(db)
        digest = "a" * 64
        for row in [
            (None, "{}", digest),
            (uuid4().hex, "{}", digest),
            (parent, None, digest),
            (parent, "{", digest),
            (parent, "[]", digest),
            (parent, "null", digest),
            (parent, b"{}", digest),
            (parent, "{}", None),
            (parent, "{}", digest[:-1]),
            (parent, "{}", digest + "a"),
            (parent, "{}", digest.upper()),
            (parent, "{}", "g" * 64),
            (parent, "{}", digest + "\x00"),
            (parent, "{}", digest.encode()),
        ]:
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(INSERT, row)
        assert not db.execute(f"SELECT * FROM {TABLE}").fetchall()
        # This is a physical constraint probe, not a validated runtime payload.
        db.execute(INSERT, (parent, "{}", digest))
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                INSERT.replace("INSERT", "INSERT OR REPLACE"), (parent, "{}", "b" * 64)
            )
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(f"UPDATE {TABLE} SET payload_json = '{{\"updated\":true}}'")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(f"DELETE FROM {TABLE}")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("DELETE FROM meal_plans WHERE id = ?", (parent,))
        assert db.execute(f"SELECT * FROM {TABLE}").fetchall() == [
            (parent, "{}", digest)
        ]
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_ddl_and_migration_marker_rollback_together(tmp_path, monkeypatch):
    config = DatabaseConfig(tmp_path / "atomic.sqlite")
    with _at_0046(monkeypatch):
        assert migrations.apply_migrations(config)[-1] == OLD
    before = _data_rows(config.path)
    real_marker = migrations._insert_migration_marker

    def fail_before_marker(db, migration_id):
        if migration_id == NEW:
            assert db.execute(f"SELECT count(*) FROM {TABLE}").fetchone()[0] == 0
            raise RuntimeError("injected 0047 marker failure")
        real_marker(db, migration_id)

    with monkeypatch.context() as patch:
        patch.setattr(migrations, "_insert_migration_marker", fail_before_marker)
        with pytest.raises(RuntimeError, match="injected 0047 marker failure"):
            migrations.apply_migrations(config)
    assert _data_rows(config.path) == before
    with closing(sqlite3.connect(config.path)) as db:
        assert (
            db.execute(
                "SELECT name FROM sqlite_master WHERE tbl_name=?", (TABLE,)
            ).fetchall()
            == []
        )
    assert migrations.apply_migrations(config) == [NEW]


@pytest.mark.parametrize(
    "damage", ["missing_table", "changed_trigger", "table_without_marker"]
)
def test_startup_rejects_mismatched_receipt_schema_without_writing(
    tmp_path, monkeypatch, damage
):
    monkeypatch.setenv(USER_DATA_DIR_ENV, str(tmp_path / "user-data"))
    config = DatabaseConfig(resolve_user_data_paths().database_path)
    if damage == "table_without_marker":
        with _at_0046(monkeypatch):
            migrations.apply_migrations(config)
    else:
        migrations.apply_migrations(config)
    with closing(sqlite3.connect(config.path)) as db:
        if damage == "missing_table":
            db.execute(f"DROP TABLE {TABLE}")
        elif damage == "changed_trigger":
            trigger = f"trg_{TABLE}_no_delete"
            db.execute(f"DROP TRIGGER {trigger}")
            db.execute(
                f"CREATE TRIGGER {trigger} BEFORE DELETE ON {TABLE} BEGIN SELECT 1; END"
            )
        else:
            db.execute(f"CREATE TABLE {TABLE}(fake TEXT)")
        db.commit()
    monkeypatch.setenv(DATABASE_PATH_ENV, str(config.path))
    before = _fingerprint(config.path)
    for mode in ("development", "user"):
        with pytest.raises(
            StartupSchemaCompatibilityError, match="migration-schema-mismatch"
        ):
            initialize_startup(mode)
        assert _fingerprint(config.path) == before
    with pytest.raises(migrations.MigrationRunnerError):
        migrations.apply_migrations(config)
    assert _fingerprint(config.path) == before


@pytest.mark.parametrize("operation", ["inspect", "caller_transaction", "migrate"])
def test_concurrent_upgrade_observes_one_snapshot(tmp_path, monkeypatch, operation):
    config = DatabaseConfig(tmp_path / "concurrent.sqlite")
    with _at_0046(monkeypatch):
        migrations.apply_migrations(config)
    with closing(sqlite3.connect(config.path)) as db:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"

    migration = migrations.admission_receipts_migration
    inspect_schema = migration.schema_matches
    competing = []

    def advance_before_schema_read(db, *, applied):
        if not competing:
            competing.append(True)
            assert migrations.apply_migrations(config) == [NEW]
        return inspect_schema(db, applied=applied)

    monkeypatch.setattr(migration, "schema_matches", advance_before_schema_read)
    if operation != "migrate":
        with closing(sqlite3.connect(config.path)) as db:
            if operation == "caller_transaction":
                db.execute("BEGIN")
            lineage = inspect_migration_lineage(db)
            assert lineage.is_known_prefix and lineage.applied_ids[-1] == OLD
            assert db.in_transaction == (operation == "caller_transaction")
            db.rollback()
            assert inspect_migration_lineage(db).is_current_head
    else:
        assert migrations.apply_migrations(config) == []
    assert competing == [True]
    with closing(sqlite3.connect(config.path)) as db:
        assert inspect_migration_lineage(db).is_current_head
        assert db.execute(f"SELECT count(*) FROM {TABLE}").fetchone()[0] == 0


def test_read_only_inspection_releases_explicit_snapshot_in_autocommit(tmp_path):
    config = DatabaseConfig(tmp_path / "autocommit.sqlite")
    with closing(sqlite3.connect(config.path, autocommit=True)) as db:
        assert not inspect_migration_lineage(db).is_known_prefix
        assert not db.in_transaction
        migrations.apply_migrations(config)
        assert inspect_migration_lineage(db).is_current_head
        assert not db.in_transaction


def test_operational_restore_before_and_after_upgrade_preserves_cold_history(
    tmp_path, monkeypatch
):
    with _at_0046(monkeypatch):
        config, engine, home, people, prior, recipes, selections = _setup(tmp_path)
        try:
            legacy = _service(engine, NOW).generate(home.id, prior.plan.id)
            composed = _compose(prior, people, recipes, selections)
            _write(engine, composed, people)
            v2 = _internal(engine).generate_diagnostic(home.id, composed.plan.id)
        finally:
            engine.dispose()
    before = _data_rows(config.path)
    old_backup = backup_sqlite_database(
        config.path, tmp_path / "old-backups"
    ).backup_path
    assert migrations.apply_migrations(config) == [NEW]
    with closing(sqlite3.connect(config.path)) as db:
        assert db.execute(f"SELECT count(*) FROM {TABLE}").fetchone() == (0,)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    after = _data_rows(config.path)
    added = [
        row
        for row in after
        if f"INSERT INTO \"schema_migrations\" VALUES('{NEW}'," in row
    ]
    assert len(added) == 1
    assert before == [row for row in after if row != added[0]]

    # A separate synthetic parent probes recovery of the new physical storage;
    # neither historical plan acquires a manufactured receipt.
    with closing(sqlite3.connect(config.path)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        payload = '{"physical_probe":true}'
        digest = hashlib.sha256(
            b"ffos/initial-admission/payload/v1\0" + payload.encode()
        ).hexdigest()
        record = (_insert_parent(db), payload, digest)
        db.execute(INSERT, record)
        db.commit()
    new_backup = backup_sqlite_database(
        config.path, tmp_path / "new-backups"
    ).backup_path
    for backup, receipts in [(old_backup, []), (new_backup, [record])]:
        archive_hash = _fingerprint(backup)
        workspace = make_workspace(
            monkeypatch, tmp_path / backup.parent.name / "restore"
        )
        context = workspace.context()
        try:
            result = execute_restore(
                request_for(backup),
                context,
                services=stub_services(workspace.database_path),
            )
        finally:
            context.release()
        assert result.outcome is RestoreOutcome.COMPLETED
        assert _fingerprint(backup) == archive_hash
        with closing(sqlite3.connect(workspace.database_path)) as db:
            assert inspect_migration_lineage(db).is_current_head
            assert db.execute("PRAGMA foreign_key_check").fetchall() == []
            assert db.execute(f"SELECT * FROM {TABLE}").fetchall() == receipts
        restored = create_sqlite_engine(DatabaseConfig(workspace.database_path))
        try:
            with restored.connect() as connection:
                saved_receipts = connection.execute(
                    meal_plan_initial_admission_receipts_table.select()
                ).all()
                assert saved_receipts == [
                    (UUID(pk), body, digest) for pk, body, digest in receipts
                ]
            with SqlAlchemyMealPlanReadScope(restored) as scope:
                assert scope.plans.get_detail(home.id, prior.plan.id) == prior
                assert scope.plans.get_detail(home.id, composed.plan.id) == composed
            assert (
                _service(restored, NOW).get_detail(home.id, legacy.shopping_list.id)
                == legacy
            )
            assert (
                _internal(restored).get_diagnostic_detail(home.id, v2.shopping_list.id)
                == v2
            )
        finally:
            restored.dispose()


def test_evidence_cli_requires_explicit_upgrade_of_synthetic_0046_workspace(
    tmp_path, monkeypatch, capsys
):
    db_path = tmp_path / "workspace" / "registry.sqlite"
    artifacts = tmp_path / "artifacts"
    db_path.parent.mkdir(mode=0o700)
    artifacts.mkdir(mode=0o700)
    args = [
        "--db",
        str(db_path),
        "--artifact-root",
        str(artifacts),
        "--namespace",
        str(uuid4()),
        "--scope",
        "DISPOSABLE_TEST",
    ]
    with _at_0046(monkeypatch):
        assert evidence_registry.main([*args, "initialize"]) == 0
        assert json.loads(capsys.readouterr().out)["status"] == "INITIALIZED"
    before = _fingerprint(db_path)
    assert evidence_registry.main([*args, "verify-workspace"]) == 2
    assert json.loads(capsys.readouterr().out) == {
        "status": "BLOCKED",
        "reason": "WORKSPACE_SCHEMA_MISMATCH",
    }
    assert _fingerprint(db_path) == before
    assert migrations.apply_migrations(DatabaseConfig(db_path)) == [NEW]
    assert evidence_registry.main([*args, "verify-workspace"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "WORKSPACE_VERIFIED"
