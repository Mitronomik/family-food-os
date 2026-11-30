"""Registration graph rules and the two independent registry seals."""

from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from app.domain.evidence_registry import (
    INTENT_SCHEMA,
    MANIFEST_SCHEMA,
    Artifact,
    Binding,
    Command,
    Link,
    LinkKind,
    Record,
    RecordKind,
    RecordRef,
    RegistryError,
    Retrieval,
    Role,
    canonical,
    fields,
    instant,
    parse,
    require,
    utc,
    uuid4_value,
)

_ARTIFACT_RECORD = {
    Role.ORIGINAL_SOURCE: "source",
    Role.RECEIPT_JSON: "snapshot",
    Role.RECEIPT_MARKDOWN: "snapshot",
    Role.RECEIPT_MARKER: "snapshot",
    Role.PROPOSAL_JSON: "proposal",
    Role.DIFF_JSON: "diff",
    Role.DIFF_MARKDOWN: "diff",
    Role.DIFF_MARKER: "diff",
}
_CANDIDATE_KINDS = {
    "source": RecordKind.SOURCE_REFERENCE,
    "snapshot": RecordKind.SNAPSHOT,
    "proposal": RecordKind.PROPOSAL,
    "diff": RecordKind.DIFF,
    "check": RecordKind.TECHNICAL_CHECK,
}
_CANDIDATE_LINKS = frozenset(
    {
        Link("snapshot", LinkKind.DERIVED_FROM, "source"),
        Link("proposal", LinkKind.DERIVED_FROM, "snapshot"),
        Link("diff", LinkKind.COMPARES_BASE, "snapshot"),
        Link("diff", LinkKind.COMPARES_PROPOSAL, "proposal"),
        Link("check", LinkKind.CHECKS, "diff"),
    }
)


@dataclass(frozen=True, slots=True)
class Operation:
    binding: Binding
    key: UUID
    command: Command

    def __post_init__(self):
        require(type(self.key) is UUID and type(self.command) is Command)
        uuid4_value(self.key)

    def as_json(self) -> dict:
        return {
            **self.binding.as_json(),
            "operation_key": str(self.key),
            "command_kind": self.command.value,
        }


@dataclass(frozen=True, slots=True)
class Graph:
    operation: Operation
    records: tuple[Record, ...]
    artifacts: tuple[Artifact, ...]
    links: tuple[Link, ...]

    def __post_init__(self):
        require(
            all(
                type(group) is tuple
                for group in (self.records, self.artifacts, self.links)
            )
        )
        records = self.by_key
        require(len(records) == len(self.records) <= 8)
        require(all(r.subject.binding == self.operation.binding for r in self.records))
        require(len(self.links) == len(set(self.links)) <= 12)
        require(len(self.artifacts) <= 8)
        require(
            len({(a.record_key, a.role) for a in self.artifacts}) == len(self.artifacts)
        )
        for edge in self.links:
            require(edge.source in records)
            if type(edge.target) is str:
                require(edge.target in records)
            else:
                require(edge.target.binding == self.operation.binding)
        if self.operation.command is Command.REGISTER_CANDIDATE_A:
            self._check_candidate(records)
        else:
            self._check_declaration(records)

    @property
    def by_key(self) -> dict[str, Record]:
        return {record.key: record for record in self.records}

    @property
    def subjects(self):
        return tuple(
            sorted({r.subject for r in self.records}, key=lambda subject: subject.key)
        )

    def _check_candidate(self, records):
        require({key: r.kind for key, r in records.items()} == _CANDIDATE_KINDS)
        require(set(self.links) == _CANDIDATE_LINKS)
        require({a.role: a.record_key for a in self.artifacts} == _ARTIFACT_RECORD)
        require(len({a.stable_id for a in self.artifacts}) == len(self.artifacts))
        require(
            len({a.locator_key for a in self.artifacts if a.locator_key is not None})
            == sum(a.locator_key is not None for a in self.artifacts)
        )
        source, snapshot, proposal, diff, check = (
            records[key] for key in ("source", "snapshot", "proposal", "diff", "check")
        )
        require(
            snapshot.payload["source_sha256"]
            == source.subject.identity["source_sha256"]
        )
        require(
            proposal.subject.identity["predecessor_key_sha256"] == snapshot.subject.key
        )
        require(diff.subject == proposal.subject == check.subject)
        for name in (
            "base_content_sha256",
            "base_process_sha256",
            "proposal_sha256",
            "proposed_process_sha256",
        ):
            require(diff.payload[name] == proposal.payload[name])
        require(
            proposal.payload["base_content_sha256"]
            == snapshot.payload["content_sha256"]
        )
        require(
            proposal.payload["base_process_sha256"]
            == snapshot.payload["process_sha256"]
        )
        require(
            check.payload["checked"]
            == {"record_key": diff.key, "record_sha256": diff.sha256}
        )
        require(check.payload["outcome"] == "PASS")
        require(check.payload["tool_revision"] == check.producer_revision)
        require(
            diff.payload["changes"]
            == [
                {
                    name: operation[name]
                    for name in ("path", "before_sha256", "after_sha256")
                }
                for operation in proposal.payload["operations"]
            ]
        )
        metadata = {a.role: a for a in self.artifacts}
        original = metadata[Role.ORIGINAL_SOURCE]
        require(original.rights_code == source.payload["rights_code"])
        if original.file_sha256 is not None:
            require(original.file_sha256 == source.subject.identity["source_sha256"])
        for role, filename in (
            (Role.RECEIPT_JSON, "snapshot.json"),
            (Role.RECEIPT_MARKDOWN, "review.md"),
            (Role.RECEIPT_MARKER, "complete.json"),
            (Role.PROPOSAL_JSON, "proposal.json"),
        ):
            require(
                diff.payload["input_file_sha256"][filename]
                == metadata[role].file_sha256
            )

    def _check_declaration(self, records):
        require(not self.artifacts and len(self.records) == 1)
        if self.operation.command is Command.RECORD_DECLARED_DECISION:
            require(tuple(records) == ("decision",))
            record = records["decision"]
            require(record.kind is RecordKind.DECLARED_REVIEW_DECISION)
            refs = (
                ("proposal", LinkKind.REVIEWS),
                ("supporting_diff", LinkKind.CHECKS),
                ("supersedes", LinkKind.SUPERSEDES),
            )
        else:
            require(tuple(records) == ("withdrawal",))
            record = records["withdrawal"]
            require(record.kind is RecordKind.WITHDRAWAL)
            refs = (("target", LinkKind.WITHDRAWS),)
        require(
            set(self.links)
            == {
                Link(record.key, kind, RecordRef.from_json(record.payload[field]))
                for field, kind in refs
                if record.payload[field] is not None
            }
        )

    def envelope(self, *, frozen: bool) -> dict:
        records = self.by_key
        return {
            **self.operation.as_json(),
            "subjects": [parse(subject.canonical_json) for subject in self.subjects],
            "records": [
                {**record.as_json(), "record_sha256": record.sha256}
                if frozen
                else {
                    **record.as_json(),
                    "observed_at": None
                    if record.kind is RecordKind.TECHNICAL_CHECK
                    else instant(record.observed_at),
                }
                for record in sorted(self.records, key=lambda item: item.key)
            ],
            "artifacts": [
                artifact.as_json(observation=frozen)
                for artifact in sorted(
                    self.artifacts, key=lambda item: (item.record_key, item.role)
                )
            ],
            "links": sorted(
                [link.as_json(records if frozen else None) for link in self.links],
                key=canonical,
            ),
        }

    def manifest(self, intent_sha256: str) -> str:
        return canonical(
            {
                **self.envelope(frozen=True),
                "schema": MANIFEST_SCHEMA,
                "intent_sha256": intent_sha256,
                "checked_at": instant(self.checked_at),
            }
        )

    @property
    def checked_at(self) -> datetime | None:
        check = self.by_key.get("check")
        if check is None:
            return None
        require(check.observed_at is not None)
        require(
            all(
                a.independently_verified_at == check.observed_at
                for a in self.artifacts
                if a.retrieval_status is Retrieval.VERIFIED
            )
        )
        return check.observed_at


@dataclass(frozen=True, slots=True)
class Intent:
    graph: Graph
    source_gap: Artifact | None = None

    def __post_init__(self):
        if self.graph.operation.command is Command.REGISTER_CANDIDATE_A:
            require(type(self.source_gap) is Artifact)
            require(self.source_gap.role is Role.ORIGINAL_SOURCE)
            require(self.source_gap.retrieval_status is not Retrieval.VERIFIED)
            original = next(
                a for a in self.graph.artifacts if a.role is Role.ORIGINAL_SOURCE
            )
            for name in (
                "record_key",
                "role",
                "stable_id",
                "rights_code",
                "access_boundary_code",
                "dependent_contract",
            ):
                require(getattr(original, name) == getattr(self.source_gap, name))
            if original.retrieval_status is not Retrieval.VERIFIED:
                require(original == self.source_gap)
            else:
                require(original.locator_key == self.source_gap.locator_key)
                require(original.format_code == self.source_gap.format_code)
                require(original.filename == self.source_gap.filename)
        else:
            require(self.source_gap is None)

    @property
    def json(self) -> str:
        envelope = self.graph.envelope(frozen=False)
        if self.source_gap is not None:
            envelope["artifacts"] = [
                self.source_gap.as_json(observation=False)
                if a["artifact_role"] == Role.ORIGINAL_SOURCE
                else a
                for a in envelope["artifacts"]
            ]
        return canonical({**envelope, "schema": INTENT_SCHEMA})

    def freeze(
        self, checked_at: datetime | None, *, preserve_gap: bool = False
    ) -> Graph:
        if self.source_gap is None:
            require(checked_at is None and not preserve_gap)
            return self.graph
        require(checked_at is not None)
        checked_at = utc(checked_at)
        records = tuple(
            replace(record, observed_at=checked_at)
            if record.kind is RecordKind.TECHNICAL_CHECK
            else record
            for record in self.graph.records
        )
        artifacts = []
        for artifact in self.graph.artifacts:
            if artifact.role is Role.ORIGINAL_SOURCE and preserve_gap:
                artifact = self.source_gap
            if artifact.retrieval_status is Retrieval.VERIFIED:
                artifact = replace(artifact, independently_verified_at=checked_at)
            artifacts.append(artifact)
        return Graph(self.graph.operation, records, tuple(artifacts), self.graph.links)


def artifact_from_json(value: dict) -> Artifact:
    value = fields(
        value,
        (
            "record_key artifact_role stable_artifact_id filename byte_size file_sha256 format_code"
            " rights_code locator_key access_boundary_code retrieval_status independently_verified_at dependent_contract"
        ),
    )
    observed = value["independently_verified_at"]
    return Artifact(
        value["record_key"],
        Role(value["artifact_role"]),
        uuid4_value(value["stable_artifact_id"]),
        value["filename"],
        value["byte_size"],
        value["file_sha256"],
        value["format_code"],
        value["rights_code"],
        value["locator_key"],
        value["access_boundary_code"],
        Retrieval(value["retrieval_status"]),
        utc(observed) if observed is not None else None,
        value["dependent_contract"],
    )


def decision_graph(operation: Operation, subject, declaration: dict) -> Intent:
    declaration = dict(
        fields(
            declaration,
            (
                "dimension disposition reviewer_reference role declared_at evidence_reference"
                " proposal supporting_diff supersedes"
            ),
        )
    )
    observed = utc(declaration["declared_at"])
    declaration["declared_at"] = instant(observed)
    record = Record.make(
        "decision",
        RecordKind.DECLARED_REVIEW_DECISION,
        subject,
        {
            **declaration,
            "authority": "UNVERIFIED",
            "subject_sha256": subject.key,
            "proposal_sha256": subject.identity["proposal_sha256"],
        },
        observed_at=observed,
    )
    links = tuple(
        Link("decision", kind, RecordRef.from_json(declaration[name]))
        for name, kind in (
            ("proposal", LinkKind.REVIEWS),
            ("supporting_diff", LinkKind.CHECKS),
            ("supersedes", LinkKind.SUPERSEDES),
        )
        if declaration[name] is not None
    )
    return Intent(Graph(operation, (record,), (), links))


def withdrawal_graph(operation: Operation, subject, withdrawal: dict) -> Intent:
    withdrawal = dict(
        fields(withdrawal, "target reason_code actor_reference declared_at")
    )
    observed = utc(withdrawal["declared_at"])
    withdrawal["declared_at"] = instant(observed)
    record = Record.make(
        "withdrawal",
        RecordKind.WITHDRAWAL,
        subject,
        {**withdrawal, "authority": "UNVERIFIED"},
        observed_at=observed,
    )
    link = Link(
        "withdrawal", LinkKind.WITHDRAWS, RecordRef.from_json(withdrawal["target"])
    )
    return Intent(Graph(operation, (record,), (), (link,)))


def check_external_edge(source: Record, kind: LinkKind, target: Record) -> None:
    expected = {
        LinkKind.REVIEWS: RecordKind.PROPOSAL,
        LinkKind.CHECKS: RecordKind.DIFF,
        LinkKind.WITHDRAWS: RecordKind.DECLARED_REVIEW_DECISION,
        LinkKind.SUPERSEDES: RecordKind.DECLARED_REVIEW_DECISION,
    }
    if target.kind != expected.get(kind) or target.subject != source.subject:
        raise RegistryError("REFERENCE_BINDING_MISMATCH")
    if (
        kind is LinkKind.SUPERSEDES
        and target.payload["dimension"] != source.payload["dimension"]
    ):
        raise RegistryError("REFERENCE_BINDING_MISMATCH")
    if source.kind is RecordKind.DECLARED_REVIEW_DECISION and (
        kind is LinkKind.CHECKS
        and source.payload["proposal_sha256"] != target.payload["proposal_sha256"]
    ):
        raise RegistryError("REFERENCE_BINDING_MISMATCH")
