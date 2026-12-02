"""Synthetic end-to-end and adversarial acceptance of the local registry."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from importlib import import_module
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest
from app.db import migrations
from app.db.config import DatabaseConfig
from app.db.migration_lineage import inspect_migration_lineage
from app.domain.evidence_registry import (
    PUBLICATION_GATE,
    Binding,
    Command,
    Conflict,
    Link,
    LinkKind,
    RecordKind,
    RegistryError,
    Retrieval,
    Role,
    Scope,
    SubjectKind,
    canonical,
    parse,
    seal,
)
from app.domain.evidence_registry_graph import (
    Intent,
    Operation,
    decision_graph,
    withdrawal_graph,
)
from app.persistence import evidence_files
from app.persistence.sqlalchemy_core.evidence_registry import (
    TABLES,
    CoreEvidenceRepository,
)
from app.persistence.sqlalchemy_core.evidence_workspace import (
    EvidenceWorkspace,
    initialize_workspace,
)
from app.persistence.sqlalchemy_core.uow import SqlAlchemyUnitOfWork
from app.seed.r2c_breakfast_grain_diversity import seed_r2c_breakfast_grain_diversity
from app.tests.evidence_registry_historical import (
    ROOT,
    SCHEMA_0045,
)
from app.tests.evidence_registry_historical import (
    historical_candidate_a as _candidate_fixture,
)

from scripts import evidence_registry as registry_cli
from scripts import read_pr10_candidate_a_diff as diff_cli
from scripts import read_pr10_candidate_a_predecessor as exporter
from scripts import recipe_diff as diff
from scripts.evidence_registry_candidate_a import BUNDLE_SCHEMA, prepare_candidate_a

historical_candidate_a = _candidate_fixture


REVISION = "0046_evidence_registry_v1"
T0 = datetime(2026, 11, 30, 10, tzinfo=UTC)
T1 = T0 + timedelta(hours=1)
MANIFEST = Path("manifest.json")
BASELINE = "da06ad62eb9d5e6c55eeaf92ca6bfb942d5f38a8"


def write_private(path, raw):
    path.write_bytes(raw)
    path.chmod(0o600)


def write_json(path, value):
    write_private(path, canonical(value).encode())


def configure(
    tmp_path, source, *, change=True, scope=Scope.DISPOSABLE_TEST, namespace=None
):
    artifact_root = tmp_path / "artifacts"
    artifact_root.mkdir(mode=0o700)
    workspace = tmp_path / "workspace"
    workspace.mkdir(mode=0o700)
    stem = "disposable-test" if scope is Scope.DISPOSABLE_TEST else "target-snapshot"
    profile = f"{stem}-{'changed' if change else 'unchanged'}"
    paths = {
        Role.RECEIPT_JSON: source / stem / "snapshot.json",
        Role.RECEIPT_MARKDOWN: source / stem / "review.md",
        Role.RECEIPT_MARKER: source / stem / "complete.json",
        Role.PROPOSAL_JSON: source / f"{profile}.json",
        Role.DIFF_JSON: source / profile / "diff.json",
        Role.DIFF_MARKDOWN: source / profile / "review.md",
        Role.DIFF_MARKER: source / profile / "complete.json",
    }
    files = {}
    for role, original in paths.items():
        dest = f"{role.value.lower()}{original.suffix}"
        write_private(artifact_root / dest, original.read_bytes())
        files[role.value] = {
            "path": dest,
            "stable_artifact_id": str(uuid4()),
            "locator_key": role.value,
            "rights_code": "UNKNOWN",
            "access_boundary_code": "PRIVATE",
        }
    files["ORIGINAL_SOURCE"] = {
        "path": None,
        "stable_artifact_id": str(uuid4()),
        "locator_key": None,
        "format_code": None,
        "rights_code": "UNKNOWN",
        "access_boundary_code": "UNKNOWN",
        "gap_status": "NOT_PERFORMED",
    }
    write_json(
        artifact_root / MANIFEST,
        {
            "schema": BUNDLE_SCHEMA,
            "source": {"rights_reference": "UNKNOWN", "observed_at": None},
            "files": files,
        },
    )
    path = workspace / "registry.sqlite"
    binding = Binding(namespace or uuid4(), scope)
    assert initialize_workspace(path, artifact_root, binding) == "INITIALIZED"
    return EvidenceWorkspace(
        path, artifact_root, binding, exclusions=(source / "fixture.sqlite",)
    )


@pytest.fixture
def workspace(tmp_path, historical_candidate_a):
    return configure(tmp_path, historical_candidate_a)


def candidate(workspace, key=None, now=T0):
    operation = Operation(
        workspace.binding, key or uuid4(), Command.REGISTER_CANDIDATE_A
    )
    return prepare_candidate_a(
        operation, workspace.artifact_root, MANIFEST, clock=lambda: now
    )


def register(workspace, key=None, now=T0, **kwargs):
    incoming, time = candidate(workspace, key, now)
    return workspace.service(clock=lambda: now, **kwargs).register(
        incoming, retry_checked_at=time
    )


def read_db(path, sql, values=()):
    with closing(sqlite3.connect(path)) as db:
        return db.execute(sql, values).fetchall()


def mutate(path, sql, values=()):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(sql, values)


def sqlite_state(path, *, include_registry=True, include_lineage=True):
    with closing(sqlite3.connect(path)) as db:
        names = db.execute(
            "SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name"
        )
        by_name = {}
        for (name,) in names:
            if (not include_registry and name.startswith("evidence_")) or (
                not include_lineage and name == "schema_migrations"
            ):
                continue
            by_name[name] = sorted(
                db.execute(f'SELECT * FROM "{name}"').fetchall(), key=repr
            )
        return by_name


def counts(path):
    return tuple(
        read_db(path, f"SELECT count(*) FROM {table.name}")[0][0] for table in TABLES
    )


def item(result, key):
    return next(
        value for value in result.registration.records if value.record.key == key
    )


def manifest_update(workspace, callback):
    path = workspace.artifact_root / MANIFEST
    document = parse(path.read_bytes())
    callback(document)
    write_json(path, document)


def member_path(workspace, role):
    manifest = parse((workspace.artifact_root / MANIFEST).read_bytes())
    return workspace.artifact_root / manifest["files"][role]["path"]


def declaration(
    workspace,
    proposal,
    *,
    disposition="APPROVE",
    supersedes=None,
    dimension="WHOLE_PROCESS",
    supporting_diff=None,
    date=T0,
):
    payload = {
        "dimension": dimension,
        "disposition": disposition,
        "reviewer_reference": "synthetic-reviewer",
        "role": "synthetic-role",
        "declared_at": date.isoformat(),
        "evidence_reference": "synthetic-review-note",
        "proposal": proposal.ref.as_json(),
        "supporting_diff": supporting_diff.ref.as_json() if supporting_diff else None,
        "supersedes": supersedes.ref.as_json() if supersedes else None,
    }
    return decision_graph(
        Operation(workspace.binding, uuid4(), Command.RECORD_DECLARED_DECISION),
        proposal.record.subject,
        payload,
    )


def withdrawal(workspace, decision, ref=None):
    return withdrawal_graph(
        Operation(workspace.binding, uuid4(), Command.RECORD_WITHDRAWAL),
        decision.record.subject,
        {
            "target": (ref or decision.ref).as_json(),
            "reason_code": "SYNTHETIC_REASON",
            "actor_reference": "synthetic-actor",
            "declared_at": T1.isoformat(),
        },
    )


@pytest.mark.parametrize("change", [True, False])
def test_historical_candidate_acceptance_and_zero_write_replay(
    tmp_path, historical_candidate_a, change
):
    originals = {
        p: p.read_bytes() for p in historical_candidate_a.rglob("*") if p.is_file()
    }
    workspace = configure(tmp_path, historical_candidate_a, change=change)
    canonical_before = sqlite_state(workspace.path, include_registry=False)
    inputs_before = {p: p.read_bytes() for p in workspace.artifact_root.iterdir()}
    key = uuid4()
    fresh = register(workspace, key)
    assert fresh.status == "FRESH"
    assert counts(workspace.path) == (1, 3, 5, 8, 5)
    by_key = {pair.record.key: pair.record for pair in fresh.registration.records}
    assert by_key["diff"].payload["status"] == (
        "CHANGES_DETECTED" if change else "NO_CHANGES"
    )
    assert by_key["snapshot"].payload["target"]["schema_revision"] == SCHEMA_0045
    graph = fresh.registration.graph
    assert graph.checked_at == T0
    assert len(graph.subjects) == 3
    assert (
        graph.manifest(fresh.registration.intent_sha256)
        == fresh.registration.manifest_json
    )
    assert fresh.registration.intent_sha256 != fresh.registration.manifest_sha256
    prior_db = workspace.path.read_bytes()
    replay = register(workspace, key, T1)
    assert replay.status == "EXACT_REPLAY"
    assert replay.registration.id == fresh.registration.id
    assert replay.registration.manifest_json == fresh.registration.manifest_json
    assert replay.registration.graph.checked_at == T0
    assert replay.retry_checked_at == T1
    assert workspace.path.read_bytes() == prior_db
    assert sqlite_state(workspace.path, include_registry=False) == canonical_before
    assert {p: p.read_bytes() for p in inputs_before} == inputs_before
    assert {p: p.read_bytes() for p in originals} == originals
    for subject in graph.subjects:
        trace = workspace.service().inspect(subject.kind, subject.key)
        assert trace == workspace.service().inspect(subject.kind, subject.key)
        assert [row["record_key"] for row in trace["records"]] == [
            "check",
            "diff",
            "proposal",
            "snapshot",
            "source",
        ]
        assert set(trace["qualified_decisions"].values()) == {"NOT_PROVIDED"}
        assert trace["current_artifact_availability"] == "UNKNOWN"
        assert trace["publication_gate"] == PUBLICATION_GATE
    assert workspace.path.read_bytes() == prior_db
    new_observation = register(workspace, uuid4(), T1)
    assert new_observation.status == "FRESH"
    assert (
        item(new_observation, "check").record.sha256
        != item(fresh, "check").record.sha256
    )
    assert counts(workspace.path) == (2, 3, 10, 16, 10)


def test_receipt_revision_contours_and_frozen_runtime(historical_candidate_a, tmp_path):
    old = historical_candidate_a / "fixture.sqlite"
    before = old.read_bytes()
    obsolete = exporter.readback(
        sqlite_path=old, target_id="synthetic", context="disposable-test"
    )
    assert obsolete["status"] == "BLOCKED"
    assert obsolete["reason"] == "SCHEMA_NOT_AT_ACCEPTED_REVISION"
    assert old.read_bytes() == before
    new = tmp_path / "current.sqlite"
    seed_r2c_breakfast_grain_diversity(DatabaseConfig(new))
    before = new.read_bytes()
    report = exporter.seal_report(
        exporter.readback(
            sqlite_path=new,
            target_id="synthetic",
            context="disposable-test",
        )
    )
    assert report["status"] == "PREDECESSOR_MATCH"
    assert (
        report["target"]["schema_revision"]
        == report["target"]["recorded_schema_revision"]
        == "0047_meal_plan_initial_admission_receipts"
    )
    with pytest.raises(diff.DiffBlocked, match="UNSUPPORTED_TARGET_SCHEMA"):
        diff.validate_candidate_a_receipt(report)
    assert new.read_bytes() == before
    for module in (
        "read_pr10_candidate_a_predecessor",
        "recipe_diff",
        "read_pr10_candidate_a_diff",
    ):
        name = f"scripts/{module}.py"
        assert (ROOT / name).read_bytes() == subprocess.check_output(
            ["git", "show", f"{BASELINE}:{name}"],
            cwd=ROOT,
        )


def test_migration_upgrade_preserves_all_canonical_rows_and_rollback(
    tmp_path, historical_candidate_a, monkeypatch
):
    original = historical_candidate_a / "fixture.sqlite"
    target = tmp_path / "upgrade.sqlite"
    shutil.copyfile(original, target)
    before = sqlite_state(target, include_lineage=False)
    migration = import_module("app.migrations.versions." + REVISION)
    original_upgrade = migration.upgrade

    def failed_upgrade(db):
        original_upgrade(db)
        raise RuntimeError("synthetic DDL failure")

    monkeypatch.setattr(migration, "upgrade", failed_upgrade)
    with pytest.raises(RuntimeError, match="synthetic DDL"):
        migrations.apply_migrations(DatabaseConfig(target))
    assert sqlite_state(target, include_lineage=False) == before
    assert REVISION not in migrations.current_migrations(DatabaseConfig(target))
    monkeypatch.undo()

    def failed_marker(db, name):
        raise RuntimeError("synthetic marker failure")

    with monkeypatch.context() as patch:
        patch.setattr(migrations, "_insert_migration_marker", failed_marker)
        with pytest.raises(RuntimeError, match="synthetic marker"):
            migrations.apply_migrations(DatabaseConfig(target))
    assert sqlite_state(target, include_lineage=False) == before
    assert REVISION not in migrations.current_migrations(DatabaseConfig(target))
    assert migrations.apply_migrations(DatabaseConfig(target)) == [
        REVISION,
        "0047_meal_plan_initial_admission_receipts",
    ]
    assert sqlite_state(target, include_lineage=False, include_registry=False) == {
        **before,
        "meal_plan_initial_admission_receipts": [],
    }
    assert migrations.apply_migrations(DatabaseConfig(target)) == []
    with migrations.session(DatabaseConfig(target)) as db:
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert inspect_migration_lineage(db).is_current_head
    assert counts(target) == (0, 0, 0, 0, 0)
    assert not read_db(
        target, "SELECT * FROM app_settings WHERE key GLOB 'evidence_registry.*'"
    )


def test_workspace_identity_atomic_initialization_and_no_adoption(
    workspace, monkeypatch
):
    root = workspace.artifact_root
    path = workspace.path
    plain = path.with_name("ordinary.sqlite")
    config = DatabaseConfig(plain)
    migrations.apply_migrations(config)
    plain.chmod(0o600)
    settings = "SELECT key,value,value_type,description FROM app_settings "
    rows = read_db(path, settings + "ORDER BY key")
    ordinary_rows = read_db(plain, settings + "ORDER BY key")
    assert set(rows) - set(ordinary_rows) == {
        (
            "evidence_registry.namespace",
            str(workspace.binding.namespace),
            "string",
            "Evidence Registry v1 workspace namespace.",
        ),
        (
            "evidence_registry.receipt_scope",
            str(workspace.binding.scope),
            "string",
            "Evidence Registry v1 workspace receipt scope.",
        ),
        (
            "evidence_registry.workspace_purpose",
            "EVIDENCE_REGISTRY_V1",
            "string",
            "Evidence Registry v1 dedicated workspace.",
        ),
    }
    assert not set(ordinary_rows) - set(rows)
    failed = path.with_name("failed.sqlite")
    with pytest.raises(RuntimeError, match="marker failure"):
        initialize_workspace(
            failed,
            root,
            workspace.binding,
            after_marker=lambda _: (_ for _ in ()).throw(
                RuntimeError("marker failure")
            ),
        )
    assert not read_db(failed, settings + "WHERE key GLOB 'evidence_registry.*'")
    real_commit = SqlAlchemyUnitOfWork.commit

    def committed_then_raised(unit):
        real_commit(unit)
        raise RuntimeError("lost setup acknowledgement")

    with monkeypatch.context() as patch:
        patch.setattr(SqlAlchemyUnitOfWork, "commit", committed_then_raised)
        uncertain = path.with_name("uncertain.sqlite")
        assert (
            initialize_workspace(uncertain, root, workspace.binding)
            == "COMMIT_UNCERTAIN"
        )
    EvidenceWorkspace(uncertain, root, workspace.binding).verify()
    for existing in (plain, path, failed, uncertain):
        with pytest.raises(RegistryError, match="WORKSPACE_ALREADY_EXISTS"):
            initialize_workspace(existing, root, workspace.binding)
    incoming, now = candidate(workspace)
    for wrong in (
        EvidenceWorkspace(plain, root, workspace.binding),
        EvidenceWorkspace(failed, root, workspace.binding),
        EvidenceWorkspace(path, root, Binding(uuid4(), workspace.binding.scope)),
        EvidenceWorkspace(
            path,
            root,
            Binding(
                workspace.binding.namespace, Scope.OPERATOR_DECLARED_TARGET_SNAPSHOT
            ),
        ),
    ):
        previous = wrong.path.read_bytes()
        registry = wrong.service()
        with pytest.raises(RegistryError, match="WORKSPACE_BINDING_MISMATCH"):
            wrong.verify()
        with pytest.raises(RegistryError, match="WORKSPACE_BINDING_MISMATCH"):
            registry.inspect(SubjectKind.SOURCE_REFERENCE, "0" * 64)
        with pytest.raises(RegistryError, match="WORKSPACE_BINDING_MISMATCH"):
            registry.register(incoming, retry_checked_at=now)
        with pytest.raises(
            RegistryError, match="(?:WORKSPACE|RECONCILIATION_INTENT)_BINDING_MISMATCH"
        ):
            registry.reconcile(
                incoming.graph.operation.key, expected_intent=incoming.json
            )
        assert wrong.path.read_bytes() == previous
    missing = path.with_name("missing.sqlite")
    with pytest.raises(RegistryError, match="WORKSPACE_UNAVAILABLE"):
        EvidenceWorkspace(missing, root, workspace.binding)
    assert not missing.exists()


@pytest.mark.parametrize(
    "fault",
    [
        "partial",
        "purpose",
        "value_type",
        "missing_table",
        "unknown_lineage",
        "foreign_scope",
    ],
)
def test_workspace_rejects_drift(workspace, fault):
    if fault == "partial":
        mutate(
            workspace.path,
            "DELETE FROM app_settings WHERE key = 'evidence_registry.namespace'",
        )
    elif fault == "purpose":
        mutate(
            workspace.path,
            "UPDATE app_settings SET value='ORDINARY' WHERE key = 'evidence_registry.workspace_purpose'",
        )
    elif fault == "value_type":
        mutate(
            workspace.path,
            "UPDATE app_settings SET value_type='integer' WHERE key = 'evidence_registry.namespace'",
        )
    elif fault == "missing_table":
        mutate(workspace.path, "DROP TABLE evidence_links")
    elif fault == "unknown_lineage":
        mutate(
            workspace.path,
            "INSERT INTO schema_migrations(migration_id) VALUES ('9999_unknown')",
        )
    else:
        register(workspace)
        mutate(
            workspace.path,
            "UPDATE evidence_artifacts SET namespace = ?",
            (uuid4().hex,),
        )
    previous = workspace.path.read_bytes()
    with pytest.raises(RegistryError):
        workspace.verify()
    assert workspace.path.read_bytes() == previous


def test_scope_and_exact_sql_foreign_keys(tmp_path, historical_candidate_a):
    synth_path, target_path = tmp_path / "synthetic", tmp_path / "target"
    synth_path.mkdir(mode=0o700)
    target_path.mkdir(mode=0o700)
    left = configure(synth_path, historical_candidate_a)
    right = configure(
        target_path,
        historical_candidate_a,
        scope=Scope.OPERATOR_DECLARED_TARGET_SNAPSHOT,
        namespace=left.binding.namespace,
    )
    lresult, rresult = register(left), register(right)
    ldiff, rdiff = item(lresult, "diff"), item(rresult, "diff")
    assert (
        ldiff.record.payload["comparison_sha256"]
        == rdiff.record.payload["comparison_sha256"]
    )
    assert ldiff.record.subject.key != rdiff.record.subject.key
    assert (
        left.service().inspect(rdiff.record.subject.kind, rdiff.record.subject.key)
        is None
    )
    with pytest.raises(RegistryError, match="REFERENCE_BINDING_MISMATCH"):
        left.service().resolve_subject(rdiff.ref, RecordKind.DIFF)
    other_result = register(left)
    other_proposal = item(other_result, "proposal")
    with closing(sqlite3.connect(left.path)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        row = db.execute("SELECT * FROM evidence_links LIMIT 1").fetchone()
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            db.execute(
                "INSERT INTO evidence_links VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    row[0],
                    row[1],
                    row[2],
                    row[3],
                    row[2],
                    other_proposal.ref.record_id.hex,
                    "SUPERSEDES",
                ),
            )
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            db.execute(
                "UPDATE evidence_links SET receipt_scope = ?",
                (right.binding.scope.value,),
            )
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            db.execute(
                "DELETE FROM evidence_records WHERE id = ?", (ldiff.ref.record_id.hex,)
            )


def test_equal_hash_declarations_withdrawal_and_supersession(
    workspace, historical_candidate_a, tmp_path
):
    registry = workspace.service(clock=lambda: T0)
    initial = register(workspace)
    proposal, supporting_diff = item(initial, "proposal"), item(initial, "diff")
    declared = declaration(workspace, proposal, supporting_diff=supporting_diff)
    one = item(registry.register(declared), "decision")
    two = item(
        registry.register(
            declaration(workspace, proposal, supporting_diff=supporting_diff)
        ),
        "decision",
    )
    assert one.ref.record_sha256 == two.ref.record_sha256
    assert one.ref.record_id != two.ref.record_id
    previous = workspace.path.read_bytes()
    for bad_ref in (
        replace(one.ref, registration_id=two.ref.registration_id),
        replace(one.ref, record_sha256="0" * 64),
    ):
        with pytest.raises(RegistryError, match="EXACT_RECORD_REFERENCE_UNRESOLVED"):
            registry.register(withdrawal(workspace, one, bad_ref))
    wrong_dimension = declaration(
        workspace, proposal, supersedes=one, dimension="OWNER_CURRENT_VERSION_CONSENT"
    )
    with pytest.raises(RegistryError, match="REFERENCE_BINDING_MISMATCH"):
        registry.register(wrong_dimension)
    assert workspace.path.read_bytes() == previous
    rejected = item(
        registry.register(declaration(workspace, proposal, disposition="REJECT")),
        "decision",
    )
    subject = proposal.record.subject
    assert (
        registry.inspect(subject.kind, subject.key)["declaration_summary"][
            "WHOLE_PROCESS"
        ]
        == "CONFLICTING_DECLARATIONS"
    )
    w = item(registry.register(withdrawal(workspace, one)), "withdrawal")
    with pytest.raises(RegistryError, match="REFERENCE_BINDING_MISMATCH"):
        registry.register(withdrawal(workspace, w))
    registry.register(
        declaration(workspace, proposal, disposition="ABSTAIN", supersedes=two)
    )
    history = registry.inspect(subject.kind, subject.key)
    entries = {value["reference"]["record_id"]: value for value in history["records"]}
    assert entries[str(one.ref.record_id)]["withdrawn"]
    assert not entries[str(two.ref.record_id)]["withdrawn"]
    assert entries[str(two.ref.record_id)]["superseded"]
    assert not entries[str(rejected.ref.record_id)]["superseded"]
    assert set(history["qualified_decisions"].values()) == {"NOT_PROVIDED"}
    before = workspace.path.read_bytes()
    assert registry.register(declared).status == "EXACT_REPLAY"
    assert workspace.path.read_bytes() == before
    other_dir = tmp_path / "other-proposal"
    other_dir.mkdir(mode=0o700)
    changed = configure(
        other_dir,
        historical_candidate_a,
        change=False,
        namespace=workspace.binding.namespace,
    )
    new_proposal = item(register(changed), "proposal").record.subject
    assert new_proposal.key != subject.key
    assert set(
        changed.service()
        .inspect(new_proposal.kind, new_proposal.key)["declaration_summary"]
        .values()
    ) == {"NOT_PROVIDED"}


@pytest.mark.parametrize("group", [table.name for table in TABLES] + ["before_commit"])
def test_injected_insert_failures_do_not_leave_partial_graph(
    workspace, group, monkeypatch
):
    before = workspace.path.read_bytes()

    def fail_at(name):
        if name == group:
            raise RuntimeError("synthetic pre-commit failure")

    if group == "before_commit":
        cached_find = CoreEvidenceRepository.find

        def fail_after_readback(repo, key):
            result = cached_find(repo, key)
            if result is not None:
                result.verify()
                fail_at("before_commit")
            return result

        monkeypatch.setattr(CoreEvidenceRepository, "find", fail_after_readback)

    with pytest.raises(RuntimeError, match="synthetic pre-commit failure"):
        register(workspace, after_insert=fail_at)
    assert counts(workspace.path) == (0, 0, 0, 0, 0)
    assert workspace.path.read_bytes() == before


@pytest.mark.parametrize("committed", [False, True])
def test_uncertain_commit_reconciles_without_artifacts(
    workspace, monkeypatch, committed
):
    real_commit = SqlAlchemyUnitOfWork.commit

    def failed_ack(unit):
        if committed:
            real_commit(unit)
        raise RuntimeError("synthetic lost commit acknowledgement")

    key = uuid4()
    with monkeypatch.context() as patch:
        patch.setattr(SqlAlchemyUnitOfWork, "commit", failed_ack)
        uncertain = register(workspace, key)
    assert uncertain.status == "COMMIT_UNCERTAIN"
    before = workspace.path.read_bytes()
    member_path(workspace, Role.RECEIPT_JSON).unlink()
    with pytest.raises(RegistryError, match="REQUIRED_ARTIFACT_UNAVAILABLE"):
        register(workspace, key, T1)
    result = workspace.service().reconcile(
        key,
        expected_intent=uncertain.intent_json,
        expected_manifest=uncertain.manifest_json,
    )
    assert result.status == ("COMMITTED" if committed else "NOT_FOUND")
    assert result.file_verification == "NOT_PERFORMED"
    if committed:
        assert result.registration.graph.checked_at == T0
    assert workspace.path.read_bytes() == before


def test_concurrent_identical_registrations_choose_one_frozen_time(workspace):
    future = [candidate(workspace, key := uuid4(), T0)]
    future.append(candidate(workspace, key, T1))
    barrier = Barrier(2, timeout=6)
    original_find = type(workspace).write

    def run(pair):
        plan, now = pair
        from contextlib import contextmanager

        @contextmanager
        def write():
            with original_find(workspace, lambda _group: None) as unit:
                barrier.wait()
                yield unit

        from app.services.evidence_registry import EvidenceRegistry

        service = EvidenceRegistry(
            workspace.binding, write, workspace.read, lambda: now
        )
        return service.register(plan, retry_checked_at=now)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(run, future))
    assert {result.status for result in results} == {"FRESH", "EXACT_REPLAY"}
    assert results[0].registration.id == results[1].registration.id
    assert (
        results[0].registration.graph.checked_at
        == results[1].registration.graph.checked_at
    )
    winner = next(result for result in results if result.status == "FRESH")
    loser = next(result for result in results if result.status == "EXACT_REPLAY")
    assert winner.retry_checked_at != loser.retry_checked_at
    assert counts(workspace.path) == (1, 3, 5, 8, 5)
    old = future[0][0]
    another_time = T1 if winner.registration.graph.checked_at == T0 else T0
    another_manifest = old.freeze(another_time).manifest(
        winner.registration.intent_sha256
    )
    result = workspace.service().reconcile(
        key,
        expected_intent=old.json,
        expected_manifest=another_manifest,
        verified_intent=old,
        retry_checked_at=T1,
    )
    assert result.status == "COMMITTED"
    assert result.registration.graph.checked_at == winner.registration.graph.checked_at
    forged = parse(another_manifest)
    forged["intent_sha256"] = "0" * 64
    before = workspace.path.read_bytes()
    with pytest.raises(Conflict, match="MANIFEST_CONFLICT"):
        workspace.service().reconcile(
            key,
            expected_intent=old.json,
            expected_manifest=canonical(forged),
            verified_intent=old,
            retry_checked_at=T1,
        )
    assert workspace.path.read_bytes() == before


def test_replay_conflicts_with_changed_intent_and_stable_id(workspace):
    key = uuid4()
    register(workspace, key)
    before = workspace.path.read_bytes()
    manifest_update(
        workspace, lambda doc: doc["source"].update(observed_at=T1.isoformat())
    )
    with pytest.raises(Conflict, match="INTENT_CONFLICT"):
        register(workspace, key, T1)
    manifest_update(
        workspace,
        lambda doc: doc["files"]["RECEIPT_JSON"].update(locator_key="NEW_LOCATOR"),
    )
    with pytest.raises(Conflict, match="STABLE_ARTIFACT_CONFLICT"):
        register(workspace)
    assert workspace.path.read_bytes() == before


@pytest.mark.parametrize(
    "fault", ["missing", "extra", "time", "manifest", "digest", "bad_edge"]
)
def test_persisted_graph_conflicts_are_not_repaired(workspace, fault):
    key = uuid4()
    register(workspace, key)
    if fault == "missing":
        mutate(
            workspace.path,
            "DELETE FROM evidence_artifacts WHERE artifact_role = 'RECEIPT_JSON'",
        )
    elif fault == "extra":
        mutate(
            workspace.path,
            "INSERT INTO evidence_artifacts SELECT ?, namespace, receipt_scope, "
            "(SELECT id FROM evidence_records WHERE record_key = 'diff'), artifact_role, stable_artifact_id, "
            "filename, byte_size, file_sha256, format_code, rights_code, locator_key, access_boundary_code, "
            "retrieval_status, independently_verified_at, dependent_contract FROM evidence_artifacts "
            "WHERE artifact_role = 'RECEIPT_JSON'",
            (uuid4().hex,),
        )
    elif fault == "time":
        mutate(
            workspace.path,
            "UPDATE evidence_records SET observed_at = ? WHERE record_key = 'check'",
            (T1.isoformat(),),
        )
    elif fault == "manifest":
        mutate(
            workspace.path,
            "UPDATE evidence_registrations SET manifest_json = '{}', manifest_sha256 = ?",
            (seal("{}"),),
        )
    elif fault == "digest":
        mutate(
            workspace.path,
            "UPDATE evidence_records SET record_sha256 = ? WHERE record_key = 'snapshot'",
            ("0" * 64,),
        )
    else:
        mutate(
            workspace.path,
            "UPDATE evidence_links SET link_kind = 'SUPERSEDES' WHERE link_kind = 'CHECKS'",
        )
    before = workspace.path.read_bytes()
    with pytest.raises(Conflict):
        register(workspace, key, T1)
    assert workspace.path.read_bytes() == before


def test_wrong_graph_topology_blocked_before_writes(workspace):
    plan, _ = candidate(workspace)
    base = plan.graph
    for altered in (
        base.links[1:],
        base.links + (base.links[0],),
        base.links + (Link("source", LinkKind.DERIVED_FROM, "snapshot"),),
        (replace(base.links[0], target="proposal"), *base.links[1:]),
        (replace(base.links[0], target="not-found"), *base.links[1:]),
    ):
        with pytest.raises(RegistryError):
            replace(base, links=altered)
    with pytest.raises(RegistryError):
        replace(
            base,
            records=tuple(
                replace(row, subject=base.by_key["snapshot"].subject)
                if row.key == "check"
                else row
                for row in base.records
            ),
        )
    assert counts(workspace.path) == (0, 0, 0, 0, 0)


@pytest.mark.parametrize(
    "fault",
    [
        "snapshot",
        "receipt_marker",
        "proposal",
        "diff_marker",
        "forged_report",
        "forged_markdown",
        "wrong_scope",
        "wrong_schema",
        "wrong_base",
        "wrong_step",
        "wrong_hash",
        "wrong_target",
        "duplicate",
        "float",
        "nonfinite",
        "deep",
        "unsupported_manifest",
        "missing_required",
    ],
)
def test_tampered_bundle_blocked_without_writes(workspace, fault):
    root = workspace.artifact_root
    roles = {
        "snapshot": Role.RECEIPT_JSON,
        "receipt_marker": Role.RECEIPT_MARKER,
        "proposal": Role.PROPOSAL_JSON,
        "diff_marker": Role.DIFF_MARKER,
    }
    if fault in roles:
        path = member_path(workspace, roles[fault])
        if fault == "diff_marker":
            marker = parse(path.read_bytes())
            marker["files"]["diff.json"] = "0" * 64
            write_json(path, marker)
        else:
            write_private(path, path.read_bytes() + b" ")
    elif fault in ("forged_report", "forged_markdown"):
        report_path = member_path(workspace, Role.DIFF_JSON)
        markdown_path = member_path(workspace, Role.DIFF_MARKDOWN)
        report = parse(report_path.read_bytes())
        if fault == "forged_report":
            report["operator_metadata"]["target"]["id"] = "forged"
            write_json(report_path, report)
        else:
            write_private(markdown_path, markdown_path.read_bytes() + b"forged")
        write_json(
            member_path(workspace, Role.DIFF_MARKER),
            {
                "schema": diff_cli.OUTPUT_MARKER_SCHEMA,
                "files": {
                    "diff.json": diff.digest_bytes(report_path.read_bytes()),
                    "review.md": diff.digest_bytes(markdown_path.read_bytes()),
                },
            },
        )
    elif fault in ("wrong_scope", "wrong_schema", "wrong_target"):
        path = member_path(workspace, Role.RECEIPT_JSON)
        snapshot = parse(path.read_bytes())
        if fault == "wrong_scope":
            snapshot["receipt_scope"] = Scope.OPERATOR_DECLARED_TARGET_SNAPSHOT.value
            snapshot["target"]["operator_declared_context"] = "target-snapshot"
        elif fault == "wrong_schema":
            snapshot["target"]["schema_revision"] = snapshot["target"][
                "recorded_schema_revision"
            ] = REVISION
            snapshot["content_sha256"] = diff.fingerprint(
                diff.content_projection(snapshot)
            )
        else:
            snapshot["target"]["id"] = "forged-target"
        write_json(path, snapshot)
        write_json(
            member_path(workspace, Role.RECEIPT_MARKER),
            {
                "schema": diff.MARKER_SCHEMA,
                "files": {
                    "snapshot.json": diff.digest_bytes(path.read_bytes()),
                    "review.md": diff.digest_bytes(
                        member_path(workspace, Role.RECEIPT_MARKDOWN).read_bytes()
                    ),
                },
            },
        )
    elif fault in ("wrong_base", "wrong_step", "wrong_hash"):
        path = member_path(workspace, Role.PROPOSAL_JSON)
        proposal = parse(path.read_bytes())
        if fault == "wrong_base":
            proposal["base_content_sha256"] = "0" * 64
        elif fault == "wrong_step":
            proposal["operations"][0]["position"] = 3
        else:
            proposal["operations"][0]["proposed_step_sha256"] = "0" * 64
        write_json(path, proposal)
    elif fault in ("duplicate", "float", "nonfinite", "deep"):
        invalid = {
            "duplicate": b'{"schema":1,"schema":2}',
            "float": b'{"schema":1.1}',
            "nonfinite": b'{"schema":NaN}',
            "deep": b"[" * 40 + b"0" + b"]" * 40,
        }
        write_private(root / MANIFEST, invalid[fault])
    elif fault == "missing_required":
        member_path(workspace, Role.DIFF_JSON).unlink()
    else:
        manifest_update(workspace, lambda doc: doc.update(schema="OTHER"))
    before = workspace.path.read_bytes()
    with pytest.raises(RegistryError):
        register(workspace)
    assert counts(workspace.path) == (0, 0, 0, 0, 0)
    assert workspace.path.read_bytes() == before


def test_optional_gap_metadata_and_frozen_observation(workspace):
    plan, now = candidate(workspace)
    registry = workspace.service()
    source = plan.source_gap
    assert all(
        getattr(source, key) is None
        for key in (
            "filename",
            "byte_size",
            "file_sha256",
            "format_code",
            "locator_key",
            "independently_verified_at",
        )
    )
    assert source.retrieval_status is Retrieval.NOT_PERFORMED
    assert plan.graph.by_key["source"].payload["source_sha256"]
    original = registry.register(plan, retry_checked_at=now)
    assert not original.registration.original_source_verified
    path = workspace.artifact_root / "original.pdf"
    write_private(path, b"synthetic bytes that do not match the source digest")

    def locate(doc):
        doc["files"]["ORIGINAL_SOURCE"].update(
            path=path.name,
            locator_key="ORIGINAL",
            format_code="PDF",
            gap_status="UNAVAILABLE",
        )

    manifest_update(workspace, locate)
    with pytest.raises(RegistryError, match="ORIGINAL_SOURCE_DIGEST_MISMATCH"):
        register(workspace)
    path.unlink()
    plan, now = candidate(workspace)
    previous = registry.register(plan, retry_checked_at=now)
    # Exercise the registry's optional-source replay state machine in isolation.
    # The adapter above tests the real pinned digest and never fabricates bytes.
    known_source = replace(
        plan.source_gap,
        byte_size=5,
        file_sha256=plan.graph.by_key["source"].payload["source_sha256"],
        retrieval_status=Retrieval.VERIFIED,
        independently_verified_at=T1,
    )
    found = Intent(
        replace(plan.graph, artifacts=(*plan.graph.artifacts[:-1], known_source)),
        plan.source_gap,
    )
    replay = registry.register(found, retry_checked_at=T1)
    assert replay.status == "EXACT_REPLAY"
    assert not replay.registration.original_source_verified
    assert previous.registration.manifest_json == replay.registration.manifest_json
    graph = replace(found.graph, operation=replace(found.graph.operation, key=uuid4()))
    new_plan = Intent(graph, found.source_gap)
    fresh = registry.register(new_plan, retry_checked_at=T1)
    assert fresh.registration.original_source_verified
    absent = Intent(replace(graph, artifacts=plan.graph.artifacts), plan.source_gap)
    before = workspace.path.read_bytes()
    with pytest.raises(RegistryError, match="ORIGINALLY_VERIFIED_SOURCE_UNAVAILABLE"):
        registry.register(absent, retry_checked_at=T1)
    assert workspace.path.read_bytes() == before


@pytest.mark.parametrize(
    "fault",
    [
        "path_escape",
        "url",
        "symlink_file",
        "symlink_parent",
        "hardlink",
        "fifo",
        "broad_permissions",
        "oversized",
        "db_inside_artifacts",
        "db_alias",
        "application_path",
        "unsupported_os",
    ],
)
def test_private_files_and_workspace_boundary(workspace, fault, monkeypatch):
    root = workspace.artifact_root
    prior = workspace.path.read_bytes()
    path = member_path(workspace, Role.RECEIPT_JSON)
    if fault in ("path_escape", "url"):
        manifest_update(
            workspace,
            lambda doc: doc["files"]["RECEIPT_JSON"].update(
                path="../private.sqlite"
                if fault == "path_escape"
                else "https://example.invalid/secret",
            ),
        )
    elif fault in ("symlink_file", "hardlink", "fifo"):
        previous = path.with_suffix(".original")
        path.rename(previous)
        if fault == "symlink_file":
            path.symlink_to(previous)
        elif fault == "hardlink":
            path.hardlink_to(previous)
        else:
            os.mkfifo(path, 0o600)
    elif fault == "symlink_parent":
        folder = root / "hidden"
        folder.mkdir(mode=0o700)
        path.rename(folder / path.name)
        (root / "alias").symlink_to(folder, target_is_directory=True)
        manifest_update(
            workspace,
            lambda doc: doc["files"]["RECEIPT_JSON"].update(path=f"alias/{path.name}"),
        )
    elif fault == "broad_permissions":
        path.chmod(0o644)
    elif fault == "oversized":
        write_private(path, b"x" * (diff.MAX_INPUT_BYTES + 1))
    elif fault == "db_inside_artifacts":
        attempt = root / "prohibited.sqlite"
        with pytest.raises(RegistryError, match="PATH_OVERLAP"):
            initialize_workspace(attempt, root, workspace.binding)
        assert not attempt.exists()
        return
    elif fault == "db_alias":
        alias = workspace.path.with_name("alias.sqlite")
        alias.hardlink_to(workspace.path)
        with pytest.raises(RegistryError, match="FILE_ALIAS"):
            EvidenceWorkspace(alias, root, workspace.binding)
        return
    elif fault == "application_path":
        monkeypatch.setenv("FAMILY_FOOD_DB_PATH", str(workspace.path))
        with pytest.raises(RegistryError, match="PATH_OVERLAP"):
            EvidenceWorkspace(workspace.path, root, workspace.binding)
        return
    else:
        monkeypatch.setattr(sys, "platform", "win32")
    with pytest.raises(RegistryError):
        register(workspace)
    assert workspace.path.read_bytes() == prior


def test_sqlite_sidecar_disappearance_is_safe_but_alias_is_blocked(
    workspace, monkeypatch
):
    journal = workspace.path.with_name(workspace.path.name + "-journal")
    write_private(journal, b"")
    alias = workspace.path.with_name("alias-of-journal")
    alias.hardlink_to(journal)
    with pytest.raises(RegistryError, match="FILE_ALIAS"):
        workspace.verify()
    alias.unlink()

    identity = evidence_files.inode(journal.stat())
    check_private = evidence_files.require_private

    def remove_open_journal(fd, **options):
        if evidence_files.inode(os.fstat(fd)) == identity:
            assert options["transient"]
            journal.unlink()
        return check_private(fd, **options)

    monkeypatch.setattr(evidence_files, "require_private", remove_open_journal)
    workspace.verify()
    assert not journal.exists()


def test_sqlite_online_backup_preserves_binding_and_historical_cut(workspace):
    added = register(workspace)
    registry = workspace.service()
    decision = item(
        registry.register(declaration(workspace, item(added, "proposal"))), "decision"
    )
    restored = workspace.path.with_name("backup.sqlite")
    restored.touch(mode=0o600)
    with (
        closing(
            sqlite3.connect(workspace.path.as_uri() + "?mode=ro", uri=True)
        ) as source,
        closing(sqlite3.connect(restored)) as destination,
    ):
        source.backup(destination)
    registry.register(withdrawal(workspace, decision))
    restored_registry = EvidenceWorkspace(
        restored, workspace.artifact_root, workspace.binding
    ).service()
    member_path(workspace, Role.DIFF_JSON).unlink()
    subject = decision.record.subject
    trace = restored_registry.inspect(subject.kind, subject.key)
    assert trace["declaration_summary"]["WHOLE_PROCESS"] == "UNVERIFIED_DECLARATIONS"
    assert trace["current_artifact_availability"] == "UNKNOWN"
    assert trace["publication_gate"] == PUBLICATION_GATE
    assert (
        registry.inspect(subject.kind, subject.key)["declaration_summary"][
            "WHOLE_PROCESS"
        ]
        == "NO_ACTIVE_DECLARATION"
    )


def test_privacy_safe_cli_and_no_implicit_write(workspace):
    argv = [
        sys.executable,
        "-m",
        "scripts.evidence_registry",
        "--namespace",
        str(workspace.binding.namespace),
        "--scope",
        str(workspace.binding.scope),
        "--artifact-root",
        str(workspace.artifact_root),
    ]

    def run(path, *args, status=0):
        process = subprocess.run(
            [*argv, "--db", str(path), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        assert process.returncode == status
        assert not process.stderr
        for private in (
            str(workspace.binding.namespace),
            str(path),
            str(workspace.artifact_root),
            "sensitive-secret",
        ):
            assert private not in process.stdout
        return json.loads(process.stdout)

    assert run(workspace.path, "verify-workspace")["status"] == "WORKSPACE_VERIFIED"
    key = str(uuid4())
    args = ("register", "--manifest", str(MANIFEST), "--operation-key", key)
    assert run(workspace.path, *args)["status"] == "FRESH"
    before = workspace.path.read_bytes()
    assert run(workspace.path, *args)["status"] == "EXACT_REPLAY"
    assert key not in str(run(workspace.path, *args))
    assert (
        run(
            workspace.path,
            "reconcile",
            "--manifest",
            str(MANIFEST),
            "--operation-key",
            key,
        )["status"]
        == "COMMITTED"
    )
    operation = candidate(workspace, uuid4())
    assert (
        run(
            workspace.path,
            "reconcile",
            "--manifest",
            str(MANIFEST),
            "--operation-key",
            str(operation[0].graph.operation.key),
        )["status"]
        == "NOT_FOUND"
    )
    assert workspace.path.read_bytes() == before
    assert run(workspace.path, "sensitive-secret", status=2) == {
        "status": "BLOCKED",
        "reason": "INVALID_ARGUMENTS",
    }
    missing = workspace.path.with_name("sensitive-secret.sqlite")
    assert run(missing, "verify-workspace", status=2)["status"] == "BLOCKED"
    assert not missing.exists()


@pytest.mark.parametrize("command", ["declare", "withdraw"])
@pytest.mark.parametrize("committed", [False, True])
def test_cli_reconciles_declaration_manifest_after_lost_response(
    workspace, monkeypatch, capsys, command, committed
):
    registry = workspace.service(clock=lambda: T0)
    proposal = item(register(workspace), "proposal")
    if command == "declare":
        document = {
            "schema": "EVIDENCE_REGISTRY_DECLARATION_V1",
            "declaration": {
                "dimension": "WHOLE_PROCESS",
                "disposition": "APPROVE",
                "reviewer_reference": "synthetic-reviewer",
                "role": "synthetic-role",
                "declared_at": T0.isoformat(),
                "evidence_reference": "synthetic-review-note",
                "proposal": proposal.ref.as_json(),
                "supporting_diff": None,
                "supersedes": None,
            },
        }
    else:
        decision = item(registry.register(declaration(workspace, proposal)), "decision")
        document = {
            "schema": "EVIDENCE_REGISTRY_WITHDRAWAL_V1",
            "declaration": {
                "target": decision.ref.as_json(),
                "reason_code": "SYNTHETIC_REASON",
                "actor_reference": "synthetic-actor",
                "declared_at": T1.isoformat(),
            },
        }
    manifest = workspace.artifact_root / f"{command}.json"
    write_json(manifest, document)
    manifest_before = manifest.read_bytes()
    key = str(uuid4())
    argv = [
        "--db",
        str(workspace.path),
        "--artifact-root",
        str(workspace.artifact_root),
        "--namespace",
        str(workspace.binding.namespace),
        "--scope",
        str(workspace.binding.scope),
    ]
    options = ["--operation-key", key, "--manifest", manifest.name]
    before_attempt = sqlite_state(workspace.path)
    real_commit = SqlAlchemyUnitOfWork.commit

    def failed_ack(unit):
        if committed:
            real_commit(unit)
        raise RuntimeError("synthetic lost commit acknowledgement")

    with monkeypatch.context() as patch:
        patch.setattr(SqlAlchemyUnitOfWork, "commit", failed_ack)
        assert registry_cli.main([*argv, command, *options]) == 2
    lost = capsys.readouterr()
    assert not lost.err
    uncertain = json.loads(lost.out)
    assert uncertain["status"] == "COMMIT_UNCERTAIN"
    assert "attempt" not in uncertain
    assert key not in lost.out
    # Recovery uses only the original manifest and key, not the lost response.
    del uncertain, lost
    after_attempt = sqlite_state(workspace.path)
    assert (after_attempt != before_attempt) == committed
    before = workspace.path.read_bytes()

    def forbid_write(*_args, **_kwargs):
        pytest.fail("Reconciliation must not open a write scope")

    with monkeypatch.context() as patch:
        patch.setattr(EvidenceWorkspace, "write", forbid_write)
        assert registry_cli.main([*argv, "reconcile", *options]) == 0
        recovered = capsys.readouterr()
        assert not recovered.err
        result = json.loads(recovered.out)
        assert result["status"] == ("COMMITTED" if committed else "NOT_FOUND")
        assert result["file_verification"] == "NOT_PERFORMED"
        assert result["publication_gate"] == PUBLICATION_GATE
        assert key not in recovered.out
        assert "attempt" not in result
        assert manifest.read_bytes() == manifest_before
        assert workspace.path.read_bytes() == before
        assert sqlite_state(workspace.path) == after_attempt

        if committed:
            document["declaration"]["declared_at"] = (
                T1 + timedelta(hours=1)
            ).isoformat()
            write_json(manifest, document)
            assert registry_cli.main([*argv, "reconcile", *options]) == 2
            conflict = capsys.readouterr()
            assert not conflict.err
            assert json.loads(conflict.out) == {
                "status": "CONFLICT",
                "reason": "INTENT_CONFLICT",
            }
            assert workspace.path.read_bytes() == before
            assert sqlite_state(workspace.path) == after_attempt


def test_canonical_v1_golden_and_immutability():
    assert (
        canonical({"я": ["точно  ", None, False], "a": 1})
        == '{"a":1,"я":["точно  ",null,false]}'
    )
    assert seal(canonical({"я": ["точно  ", None, False], "a": 1})) == (
        "c0a57a15f651887a8437296f3f9fb82aa86e1fa22cba69327052013c3157ba98"
    )
    with pytest.raises(RegistryError):
        canonical({"amount": 1.5})
