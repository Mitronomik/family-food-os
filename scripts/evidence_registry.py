"""Локальный реестр свидетельств Candidate A для разработчика."""

import argparse
import json
import sqlite3
from pathlib import Path

from app.db.migrations import MigrationRunnerError
from app.domain.evidence_registry import (
    MAX_MANIFEST_BYTES,
    PUBLICATION_GATE,
    Binding,
    Command,
    Conflict,
    RecordKind,
    RecordRef,
    RegistryError,
    Role,
    Scope,
    SubjectKind,
    fields,
    instant,
    parse,
    uuid4_value,
)
from app.domain.evidence_registry_graph import (
    Operation,
    decision_graph,
    withdrawal_graph,
)
from app.persistence.evidence_files import relative, safe_read
from app.persistence.sqlalchemy_core.evidence_workspace import (
    EvidenceWorkspace,
    initialize_workspace,
)
from app.services.evidence_registry import RegistryUnavailable

from scripts.evidence_registry_candidate_a import prepare_candidate_a


class _Parser(argparse.ArgumentParser):
    def error(self, _message):
        raise RegistryError("INVALID_ARGUMENTS")


def _arguments(argv):
    parser = _Parser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--scope", choices=list(Scope), required=True)
    parser.add_argument("--exclude-path", type=Path, action="append", default=[])
    parser.add_argument(
        "--details", action="store_true", help="Вывести закрытые сведения в stdout."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("initialize")
    commands.add_parser("verify-workspace")
    for name in ("register", "declare", "withdraw", "reconcile"):
        command = commands.add_parser(name)
        command.add_argument("--operation-key", required=True)
        if name == "reconcile":
            command.add_argument("--attempt")
            command.add_argument("--manifest")
        else:
            command.add_argument("--manifest", required=True)
    inspect = commands.add_parser("inspect")
    inspect.add_argument("--subject-kind", choices=list(SubjectKind), required=True)
    inspect.add_argument("--subject-sha256", required=True)
    return parser.parse_args(argv)


def _read_manifest(root, relative_name):
    return parse(safe_read(root, relative(relative_name), MAX_MANIFEST_BYTES).raw)


_DECLARATION_SCHEMA = "EVIDENCE_REGISTRY_DECLARATION_V1"
_WITHDRAWAL_SCHEMA = "EVIDENCE_REGISTRY_WITHDRAWAL_V1"


def _declaration_intent(registry, binding, key, document, *, command=None):
    document = fields(document, "schema declaration")
    declaration = document["declaration"]
    if document["schema"] == _DECLARATION_SCHEMA and command in (None, "declare"):
        subject = registry.resolve_subject(
            RecordRef.from_json(declaration["proposal"]), RecordKind.PROPOSAL
        )
        return decision_graph(
            Operation(binding, key, Command.RECORD_DECLARED_DECISION),
            subject,
            declaration,
        )
    if document["schema"] == _WITHDRAWAL_SCHEMA and command in (None, "withdraw"):
        subject = registry.resolve_subject(
            RecordRef.from_json(declaration["target"]),
            RecordKind.DECLARED_REVIEW_DECISION,
        )
        return withdrawal_graph(
            Operation(binding, key, Command.RECORD_WITHDRAWAL), subject, declaration
        )
    raise RegistryError("UNSUPPORTED_DECLARATION")


def _result(result, details):
    output = {
        "status": result.status,
        "file_verification": result.file_verification,
        "publication_gate": PUBLICATION_GATE,
    }
    if result.registration is not None:
        for artifact in result.registration.graph.artifacts:
            if artifact.role is Role.ORIGINAL_SOURCE:
                output["original_source_retrieval"] = artifact.retrieval_status.value
                break
    if details:
        output["retry_checked_at"] = instant(result.retry_checked_at)
        if result.registration is not None:
            item = result.registration
            output.update(
                registration_id=str(item.id),
                intent_sha256=item.intent_sha256,
                manifest_sha256=item.manifest_sha256,
                records={
                    record.record.key: record.ref.as_json() for record in item.records
                },
                manifest=parse(item.manifest_json),
            )
        if result.intent_json is not None:
            output["attempt"] = {
                "schema": "EVIDENCE_REGISTRY_ATTEMPT_V1",
                "intent_json": result.intent_json,
                "manifest_json": result.manifest_json,
            }
    return output


def _dispatch(args):
    binding = Binding(uuid4_value(args.namespace), Scope(args.scope))
    params = args.db, args.artifact_root, binding
    if args.command == "initialize":
        return {
            "status": initialize_workspace(*params, exclusions=tuple(args.exclude_path))
        }
    try:
        workspace = EvidenceWorkspace(*params, exclusions=tuple(args.exclude_path))
    except RegistryUnavailable:
        if args.command == "reconcile":
            return {"status": "COMMIT_UNCERTAIN"}
        raise
    if args.command == "verify-workspace":
        workspace.verify()
        return {"status": "WORKSPACE_VERIFIED"}
    registry = workspace.service()
    if args.command == "inspect":
        trace = registry.inspect(SubjectKind(args.subject_kind), args.subject_sha256)
        if trace is None:
            return {"status": "NOT_FOUND"}
        if args.details:
            return {"status": "FOUND", **trace}
        return {
            "status": "FOUND",
            "record_count": len(trace["records"]),
            "qualified_decisions": trace["qualified_decisions"],
            "declaration_summary": trace["declaration_summary"],
            "current_artifact_availability": trace["current_artifact_availability"],
            "publication_gate": PUBLICATION_GATE,
        }
    key = uuid4_value(args.operation_key)
    if args.command == "reconcile":
        attempt = None
        if args.attempt:
            attempt = fields(
                _read_manifest(args.artifact_root, args.attempt),
                "schema intent_json manifest_json",
            )
            if attempt["schema"] != "EVIDENCE_REGISTRY_ATTEMPT_V1":
                raise RegistryError("UNSUPPORTED_ATTEMPT")
        verified = checked_at = None
        failed_files = False
        if args.manifest:
            try:
                document = _read_manifest(args.artifact_root, args.manifest)
            except (OSError, ValueError, TypeError):
                failed_files = True
            else:
                schema = document.get("schema") if type(document) is dict else None
                if schema in (_DECLARATION_SCHEMA, _WITHDRAWAL_SCHEMA):
                    try:
                        verified = _declaration_intent(
                            registry, binding, key, document
                        )
                    except RegistryUnavailable:
                        return {"status": "COMMIT_UNCERTAIN"}
                    if attempt is not None and attempt["intent_json"] != verified.json:
                        raise Conflict("INTENT_CONFLICT")
                else:
                    try:
                        verified, checked_at = prepare_candidate_a(
                            Operation(binding, key, Command.REGISTER_CANDIDATE_A),
                            args.artifact_root,
                            relative(args.manifest),
                        )
                    except (OSError, ValueError, TypeError):
                        failed_files = True
        if attempt is None:
            if verified is None:
                raise RegistryError("RECONCILIATION_INTENT_REQUIRED")
            attempt = {"intent_json": verified.json, "manifest_json": None}
        output = _result(
            registry.reconcile(
                key,
                expected_intent=attempt["intent_json"],
                expected_manifest=attempt["manifest_json"],
                verified_intent=verified,
                retry_checked_at=checked_at,
            ),
            args.details,
        )
        if failed_files:
            output["file_verification"] = "UNAVAILABLE_OR_INVALID"
        return output
    if args.command == "register":
        intent, checked_at = prepare_candidate_a(
            Operation(binding, key, Command.REGISTER_CANDIDATE_A),
            args.artifact_root,
            relative(args.manifest),
        )
        return _result(
            registry.register(intent, retry_checked_at=checked_at), args.details
        )

    intent = _declaration_intent(
        registry,
        binding,
        key,
        _read_manifest(args.artifact_root, args.manifest),
        command=args.command,
    )
    return _result(registry.register(intent), args.details)


def main(argv=None):
    try:
        output = _dispatch(_arguments(argv))
    except Conflict as exc:
        output = {"status": "CONFLICT", "reason": str(exc)}
    except RegistryError as exc:
        output = {"status": "BLOCKED", "reason": str(exc)}
    except (
        MigrationRunnerError,
        sqlite3.Error,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
    ):
        output = {"status": "BLOCKED", "reason": "INPUT_OR_WORKSPACE_UNAVAILABLE"}
    print(json.dumps(output, ensure_ascii=False, sort_keys=True))
    return 2 if output["status"] in {"BLOCKED", "CONFLICT", "COMMIT_UNCERTAIN"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
