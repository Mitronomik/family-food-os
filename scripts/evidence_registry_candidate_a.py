"""Strict, offline projection of a sealed Candidate A bundle."""

from datetime import UTC, datetime
from pathlib import Path

from app.domain.evidence_registry import (
    MAX_MANIFEST_BYTES,
    Artifact,
    Link,
    LinkKind,
    Record,
    RecordKind,
    RegistryError,
    Retrieval,
    Role,
    Subject,
    SubjectKind,
    canonical,
    fields,
    instant,
    parse,
    require,
    utc,
    uuid4_value,
)
from app.domain.evidence_registry_graph import Graph, Intent, Operation
from app.persistence.evidence_files import read_private, relative, safe_read

from scripts import read_pr10_candidate_a_diff as diff_cli
from scripts import recipe_diff as diff

BUNDLE_SCHEMA = "EVIDENCE_REGISTRY_CANDIDATE_A_FILES_V1"
ADAPTER_REVISION = "CANDIDATE_A_ADAPTER_V1"
_RECEIPT_ROLES = (Role.RECEIPT_JSON, Role.RECEIPT_MARKDOWN, Role.RECEIPT_MARKER)
_DIFF_ROLES = (Role.DIFF_JSON, Role.DIFF_MARKDOWN, Role.DIFF_MARKER)
_ROLES = {
    Role.RECEIPT_JSON: ("snapshot", "JSON", diff.SCHEMA),
    Role.RECEIPT_MARKDOWN: ("snapshot", "MARKDOWN", diff.SCHEMA),
    Role.RECEIPT_MARKER: ("snapshot", "JSON", diff.MARKER_SCHEMA),
    Role.PROPOSAL_JSON: ("proposal", "JSON", diff.PROPOSAL_SCHEMA),
    Role.DIFF_JSON: ("diff", "JSON", diff.DIFF_SCHEMA),
    Role.DIFF_MARKDOWN: ("diff", "MARKDOWN", diff.DIFF_SCHEMA),
    Role.DIFF_MARKER: ("diff", "JSON", diff_cli.OUTPUT_MARKER_SCHEMA),
}
_FILE_FIELDS = "path stable_artifact_id locator_key rights_code access_boundary_code"


def _strict_artifact(raw):
    parse(raw)  # Registry size, type and depth bounds also apply to accepted inputs.
    return diff.parse_json(raw)


def _bundle_files(root: Path, manifest_name: Path):
    manifest = safe_read(root, manifest_name, MAX_MANIFEST_BYTES)
    spec = fields(parse(manifest.raw), "schema source files")
    require(spec["schema"] == BUNDLE_SCHEMA, "UNSUPPORTED_MANIFEST")
    files = fields(spec["files"], " ".join(role.value for role in Role))
    source = fields(spec["source"], "rights_reference observed_at")
    names = {manifest_name}
    identities = {manifest.identity}
    observations = {}
    descriptors = {}
    aggregate = len(manifest.raw)
    for role in Role:
        optional = role is Role.ORIGINAL_SOURCE
        entry = fields(
            files[role.value],
            _FILE_FIELDS + (" format_code gap_status" if optional else ""),
        )
        name = relative(entry["path"]) if entry["path"] is not None else None
        observation = None
        if name is None:
            require(
                optional
                and entry["locator_key"] is None
                and entry["format_code"] is None
            )
        else:
            require(name not in names, "FILE_ALIAS")
            names.add(name)
            try:
                observation = read_private(root, name, diff.MAX_INPUT_BYTES)
            except FileNotFoundError:
                require(optional, "REQUIRED_ARTIFACT_UNAVAILABLE")
            except OSError:
                raise RegistryError("INPUT_UNAVAILABLE") from None
        if observation is not None:
            require(observation.identity not in identities, "FILE_ALIAS")
            identities.add(observation.identity)
            aggregate += len(observation.raw)
        observations[role] = (name, observation)
        descriptors[role] = entry
    require(aggregate <= 8 * diff.MAX_INPUT_BYTES + MAX_MANIFEST_BYTES)
    return manifest, source, descriptors, observations


def _verify_comparison(observations, operation):
    def raw(role):
        return observations[role][1].raw

    receipt_bytes, receipt_review, receipt_marker = map(raw, _RECEIPT_ROLES)
    proposal_bytes = raw(Role.PROPOSAL_JSON)
    diff_bytes, diff_review, diff_marker = map(raw, _DIFF_ROLES)
    try:
        diff.validate_marker(
            receipt_bytes, receipt_review, _strict_artifact(receipt_marker)
        )
        snapshot = _strict_artifact(receipt_bytes)
        proposal = _strict_artifact(proposal_bytes)
        expected = diff.compare_candidate_a(snapshot, proposal)
        require(
            expected["receipt_scope"] == operation.binding.scope,
            "RECEIPT_SCOPE_MISMATCH",
        )
        expected["input_file_sha256"] = {
            name: diff.digest_bytes(value)
            for name, value in (
                ("snapshot.json", receipt_bytes),
                ("review.md", receipt_review),
                ("complete.json", receipt_marker),
                ("proposal.json", proposal_bytes),
            )
        }
        # Canonical typed equality deliberately distinguishes bool/int and all nested fields.
        require(
            canonical(_strict_artifact(diff_bytes)) == canonical(expected),
            "DIFF_REPORT_MISMATCH",
        )
        require(
            diff_review == diff_cli._markdown(expected).encode("utf-8"),
            "DIFF_MARKDOWN_MISMATCH",
        )
        require(
            _strict_artifact(diff_marker)
            == {
                "schema": diff_cli.OUTPUT_MARKER_SCHEMA,
                "files": {
                    "diff.json": diff.digest_bytes(diff_bytes),
                    "review.md": diff.digest_bytes(diff_review),
                },
            },
            "DIFF_MARKER_MISMATCH",
        )
    except (diff.DiffBlocked, KeyError, TypeError, OverflowError) as exc:
        raise RegistryError("CANDIDATE_A_VALIDATION_FAILED") from exc
    return snapshot, proposal, expected


def _project_records(binding, snapshot, proposal, report, source_spec, source_rights):
    predecessor = snapshot["predecessor"]["version"]
    authority = snapshot["prepared"]["authority"]
    source_subject = Subject.make(
        binding,
        SubjectKind.SOURCE_REFERENCE,
        source_sha256=predecessor["source_document_sha256"],
        card=predecessor["source_recipe_id"],
        source_version=predecessor["source_version"],
    )
    source = Record.make(
        "source",
        RecordKind.SOURCE_REFERENCE,
        source_subject,
        {
            **source_subject.identity,
            "name": predecessor["source_name"],
            "rights_code": source_rights,
            "rights_reference": source_spec["rights_reference"],
        },
        observed_at=utc(source_spec["observed_at"])
        if source_spec["observed_at"] is not None
        else None,
    )
    observed_at = utc(snapshot["target"]["observed_at"])
    target = {**snapshot["target"], "observed_at": instant(observed_at)}
    tool = snapshot["tool"]
    snapshot_subject = Subject.make(
        binding,
        SubjectKind.RECIPE_PREDECESSOR,
        recipe_code=snapshot["recipe_code"],
        target_label=target["id"],
        predecessor_id=predecessor["id"],
        content_sha256=snapshot["content_sha256"],
        process_sha256=snapshot["predecessor"]["process_sha256"],
    )
    snapshot_record = Record.make(
        "snapshot",
        RecordKind.SNAPSHOT,
        snapshot_subject,
        {
            **{
                key: value
                for key, value in snapshot_subject.identity.items()
                if key != "target_label"
            },
            "receipt_schema": snapshot["schema"],
            "content_schema": snapshot["content_schema"],
            "artifact_roles": [role.value for role in _RECEIPT_ROLES],
            "status": snapshot["status"],
            "target": target,
            "tool": tool,
            "source_sha256": source_subject.identity["source_sha256"],
            "prepared_authority_id": authority["recipe_version_id"],
            "prepared_value_set_sha256": authority["value_sha256"],
        },
        observed_at=observed_at,
        producer_revision=tool["operator_declared_source_revision"],
    )
    proposal_subject = Subject.make(
        binding,
        SubjectKind.REVIEW_PROPOSAL,
        predecessor_key_sha256=snapshot_subject.key,
        proposal_sha256=report["proposal_sha256"],
        proposed_process_sha256=report["proposed_process_sha256"],
    )
    proposal_record = Record.make(
        "proposal",
        RecordKind.PROPOSAL,
        proposal_subject,
        {
            "proposal_schema": proposal["schema"],
            "mode": proposal["mode"],
            **{
                key: report[key]
                for key in (
                    "proposal_sha256",
                    "base_content_sha256",
                    "base_process_sha256",
                    "proposed_process_sha256",
                )
            },
            "operations": [
                {
                    "path": "steps/4/instruction",
                    "before_sha256": item["expected_old_step_sha256"],
                    "after_sha256": item["proposed_step_sha256"],
                    "evidence_reference": item["evidence_reference"],
                }
                for item in proposal["operations"]
            ],
        },
    )
    diff_record = Record.make(
        "diff",
        RecordKind.DIFF,
        proposal_subject,
        {
            **{
                key: report[key]
                for key in (
                    "mode",
                    "status",
                    "comparison_sha256",
                    "base_content_sha256",
                    "proposal_sha256",
                    "base_process_sha256",
                    "proposed_process_sha256",
                    "food_uuid_mapping",
                    "technology_equivalence",
                    "review_decisions",
                    "publication_gate",
                    "input_file_sha256",
                )
            },
            "report_schema": report["schema"],
            "changes": [
                {key: row[key] for key in ("path", "before_sha256", "after_sha256")}
                for row in report["changes"]
            ],
            "unchanged_steps": report["unchanged_step_positions"],
            "unchanged_groups": report["unchanged_proposal_groups"],
        },
    )
    check = Record.make(
        "check",
        RecordKind.TECHNICAL_CHECK,
        proposal_subject,
        {
            "check_code": "CANDIDATE_A_SEALED_BUNDLE",
            "check_version": "V1",
            "outcome": "PASS",
            "checked": {
                "record_key": diff_record.key,
                "record_sha256": diff_record.sha256,
            },
            "tool_revision": ADAPTER_REVISION,
            "reason": "SEALED_COMPARISON_RECOMPUTED",
        },
        producer_revision=ADAPTER_REVISION,
    )
    return source, snapshot_record, proposal_record, diff_record, check


def prepare_candidate_a(
    operation: Operation,
    root: Path,
    manifest_name: Path,
    *,
    clock=lambda: datetime.now(UTC),
) -> tuple[Intent, datetime]:
    manifest, source_spec, descriptors, observations = _bundle_files(
        root, manifest_name
    )
    snapshot, proposal, report = _verify_comparison(observations, operation)
    source_entry = descriptors[Role.ORIGINAL_SOURCE]
    records = _project_records(
        operation.binding,
        snapshot,
        proposal,
        report,
        source_spec,
        source_entry["rights_code"],
    )
    original_file = observations[Role.ORIGINAL_SOURCE][1]
    if original_file is not None:
        require(
            original_file.file_sha256 == records[0].subject.identity["source_sha256"],
            "ORIGINAL_SOURCE_DIGEST_MISMATCH",
        )
    repeated_manifest, _, _, repeated_files = _bundle_files(root, manifest_name)
    require(
        (repeated_manifest, repeated_files) == (manifest, observations), "FILE_CHANGED"
    )
    check_time = utc(clock())

    def observed_artifact(role, record_key, format_code, contract):
        entry = descriptors[role]
        name, file = observations[role]
        return Artifact(
            record_key,
            role,
            uuid4_value(entry["stable_artifact_id"]),
            name.name,
            len(file.raw),
            file.file_sha256,
            format_code,
            entry["rights_code"],
            entry["locator_key"],
            entry["access_boundary_code"],
            Retrieval.VERIFIED,
            check_time,
            contract,
        )

    artifacts = [observed_artifact(role, *shape) for role, shape in _ROLES.items()]
    source_path, _ = observations[Role.ORIGINAL_SOURCE]
    source_gap = Artifact(
        "source",
        Role.ORIGINAL_SOURCE,
        uuid4_value(source_entry["stable_artifact_id"]),
        source_path.name if source_path is not None else None,
        None,
        None,
        source_entry["format_code"],
        source_entry["rights_code"],
        source_entry["locator_key"],
        source_entry["access_boundary_code"],
        Retrieval(source_entry["gap_status"]),
        None,
        "DATA_CORPUS_V1",
    )
    artifacts.append(
        source_gap
        if original_file is None
        else observed_artifact(
            Role.ORIGINAL_SOURCE,
            "source",
            source_entry["format_code"],
            "DATA_CORPUS_V1",
        )
    )
    links = (
        Link("snapshot", LinkKind.DERIVED_FROM, "source"),
        Link("proposal", LinkKind.DERIVED_FROM, "snapshot"),
        Link("diff", LinkKind.COMPARES_BASE, "snapshot"),
        Link("diff", LinkKind.COMPARES_PROPOSAL, "proposal"),
        Link("check", LinkKind.CHECKS, "diff"),
    )
    return Intent(
        Graph(operation, records, tuple(artifacts), links), source_gap
    ), check_time
