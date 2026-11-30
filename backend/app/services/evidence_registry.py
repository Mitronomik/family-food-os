"""Transactional registration, replay, reconciliation and scoped history."""

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import UTC, datetime
from time import sleep
from typing import Protocol
from uuid import UUID

from app.domain.evidence_registry import (
    INTENT_SCHEMA,
    PUBLICATION_GATE,
    Binding,
    Conflict,
    Dimension,
    Record,
    RecordKind,
    RecordRef,
    RegistryError,
    Retrieval,
    Role,
    Subject,
    SubjectKind,
    canonical,
    digest,
    parse,
    require,
    seal,
    utc,
)
from app.domain.evidence_registry_graph import (
    Graph,
    Intent,
    artifact_from_json,
    check_external_edge,
)
from app.services.unit_of_work import UnitOfWork


class RegistryUnavailable(RegistryError):
    """The known workspace cannot be read now."""


class OriginalSourceUnavailable(RegistryError):
    """A registration observed bytes that the retry could not verify."""


class RegistryBusy(RegistryUnavailable):
    """A write raced with another transaction or lost the SQLite lock."""


@dataclass(frozen=True, slots=True)
class RegisteredRecord:
    ref: RecordRef
    record: Record


@dataclass(frozen=True, slots=True)
class Registration:
    id: UUID
    graph: Graph
    records: tuple[RegisteredRecord, ...]
    intent_json: str
    intent_sha256: str
    manifest_json: str
    manifest_sha256: str

    def verify(self) -> None:
        try:
            gap = next(
                (
                    artifact_from_json(a)
                    for a in parse(self.intent_json)["artifacts"]
                    if a["artifact_role"] == Role.ORIGINAL_SOURCE
                ),
                None,
            )
            require(Intent(self.graph, gap).json == self.intent_json)
            require(seal(self.intent_json) == self.intent_sha256)
            require(self.graph.manifest(self.intent_sha256) == self.manifest_json)
            require(seal(self.manifest_json) == self.manifest_sha256)
        except (ValueError, KeyError, TypeError) as exc:
            raise Conflict("PERSISTED_GRAPH_CONFLICT") from exc

    @property
    def original_source_verified(self) -> bool:
        return any(
            a.role is Role.ORIGINAL_SOURCE and a.retrieval_status is Retrieval.VERIFIED
            for a in self.graph.artifacts
        )


class EvidenceRegistryRepository(Protocol):
    def find(self, operation_key: UUID) -> Registration | None: ...
    def resolve(self, ref: RecordRef) -> RegisteredRecord: ...
    def subject(self, kind: SubjectKind, key: str) -> Subject | None: ...
    def trace(self, subject: Subject) -> tuple[Registration, ...]: ...


class EvidenceRegistryWriter(EvidenceRegistryRepository, Protocol):
    def insert(self, graph: Graph, intent_json: str, created_at: datetime) -> None: ...


class EvidenceRegistryUnitOfWork(UnitOfWork, Protocol):
    @property
    def registry(self) -> EvidenceRegistryWriter: ...


@dataclass(frozen=True, slots=True)
class RegistrationResult:
    status: str
    registration: Registration | None = None
    retry_checked_at: datetime | None = None
    file_verification: str = "NOT_PERFORMED"
    intent_json: str | None = None
    manifest_json: str | None = None


class EvidenceRegistry:
    def __init__(
        self,
        binding: Binding,
        write: Callable[[], AbstractContextManager[EvidenceRegistryUnitOfWork]],
        read: Callable[[], AbstractContextManager[EvidenceRegistryRepository]],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._binding = binding
        self._write = write
        self._read = read
        self._clock = clock

    @staticmethod
    def _validate_external(repo: EvidenceRegistryRepository, graph: Graph) -> None:
        records = graph.by_key
        for link in graph.links:
            if isinstance(link.target, RecordRef):
                target = repo.resolve(link.target)
                check_external_edge(records[link.source], link.kind, target.record)

    def _replay(self, repo, existing: Registration, incoming: Intent, checked_at):
        existing.verify()
        if incoming.json != existing.intent_json:
            raise Conflict("INTENT_CONFLICT")
        previous_time = existing.graph.checked_at
        has_source = any(
            a.role is Role.ORIGINAL_SOURCE and a.retrieval_status is Retrieval.VERIFIED
            for a in incoming.graph.artifacts
        )
        if existing.original_source_verified and not has_source:
            raise OriginalSourceUnavailable("ORIGINALLY_VERIFIED_SOURCE_UNAVAILABLE")
        expected = incoming.freeze(
            previous_time,
            preserve_gap=incoming.source_gap is not None
            and not existing.original_source_verified,
        )
        if expected.manifest(existing.intent_sha256) != existing.manifest_json:
            raise Conflict("MANIFEST_CONFLICT")
        self._validate_external(repo, expected)
        return RegistrationResult(
            "EXACT_REPLAY",
            existing,
            checked_at,
            "VERIFIED" if checked_at is not None else "NOT_PERFORMED",
        )

    def register(
        self, incoming: Intent, *, retry_checked_at: datetime | None = None
    ) -> RegistrationResult:
        require(
            incoming.graph.operation.binding == self._binding,
            "WORKSPACE_BINDING_MISMATCH",
        )
        require((retry_checked_at is not None) == (incoming.source_gap is not None))
        intent_json = incoming.json
        graph = incoming.freeze(retry_checked_at)
        planned_manifest = graph.manifest(seal(intent_json))
        key = graph.operation.key
        committing = False
        try:
            with self._write() as unit:
                repo = unit.registry
                existing = repo.find(key)
                if existing is not None:
                    return self._replay(repo, existing, incoming, retry_checked_at)
                self._validate_external(repo, graph)
                repo.insert(graph, intent_json, self._clock())
                written = repo.find(key)
                if written is None:
                    raise Conflict("INCOMPLETE_REGISTRATION")
                written.verify()
                if (
                    written.intent_json != intent_json
                    or written.manifest_json != planned_manifest
                ):
                    raise Conflict("READBACK_CONFLICT")
                self._validate_external(repo, written.graph)
                committing = True
                unit.commit()
            return RegistrationResult(
                "FRESH",
                written,
                retry_checked_at,
                "VERIFIED" if retry_checked_at is not None else "NOT_PERFORMED",
            )
        except Exception as exc:
            if committing:
                return RegistrationResult(
                    "COMMIT_UNCERTAIN",
                    retry_checked_at=retry_checked_at,
                    intent_json=intent_json,
                    manifest_json=planned_manifest,
                )
            if not isinstance(exc, RegistryBusy):
                raise
        # A losing writer may roll back before the winner commits. Reopen only read scopes.
        for delay in (0, 0.025, 0.05, 0.1, 0.2):
            if delay:
                sleep(delay)
            try:
                with self._read() as repo:
                    existing = repo.find(key)
                    if existing is not None:
                        return self._replay(repo, existing, incoming, retry_checked_at)
            except RegistryBusy:
                continue
        raise RegistryError("CONCURRENT_REGISTRATION_UNAVAILABLE")

    def reconcile(
        self,
        key: UUID,
        *,
        expected_intent: str,
        expected_manifest: str | None = None,
        verified_intent: Intent | None = None,
        retry_checked_at: datetime | None = None,
    ) -> RegistrationResult:
        intended = parse(expected_intent)
        require(canonical(intended) == expected_intent and type(intended) is dict)
        require(
            intended.get("schema") == INTENT_SCHEMA
            and intended.get("operation_key") == str(key)
            and all(
                intended.get(field) == value
                for field, value in self._binding.as_json().items()
            ),
            "RECONCILIATION_INTENT_BINDING_MISMATCH",
        )
        frozen = None
        if expected_manifest is not None:
            frozen = parse(expected_manifest)
            require(canonical(frozen) == expected_manifest and type(frozen) is dict)
        try:
            with self._read() as repo:
                stored = repo.find(key)
                if stored is None:
                    return RegistrationResult("NOT_FOUND")
                stored.verify()
                if stored.intent_json != expected_intent:
                    raise Conflict("INTENT_CONFLICT")
                self._validate_external(repo, stored.graph)
                same_manifest = (
                    expected_manifest is None
                    or stored.manifest_json == expected_manifest
                )
                file_verification = "NOT_PERFORMED"
                if not same_manifest and verified_intent is not None:
                    try:
                        claimed_time = frozen.get("checked_at")
                        claimed_gap = any(
                            a["artifact_role"] == Role.ORIGINAL_SOURCE
                            and a["retrieval_status"] != Retrieval.VERIFIED
                            for a in frozen.get("artifacts", ())
                        )
                        proposed = verified_intent.freeze(
                            utc(claimed_time) if claimed_time is not None else None,
                            preserve_gap=claimed_gap,
                        )
                    except (ValueError, KeyError, TypeError) as exc:
                        raise Conflict("MANIFEST_CONFLICT") from exc
                    if proposed.manifest(stored.intent_sha256) != expected_manifest:
                        raise Conflict("MANIFEST_CONFLICT")
                if verified_intent is None:
                    if not same_manifest:
                        raise Conflict("MANIFEST_CONFLICT")
                else:
                    try:
                        replay = self._replay(
                            repo, stored, verified_intent, retry_checked_at
                        )
                    except OriginalSourceUnavailable:
                        if not same_manifest:
                            raise Conflict("MANIFEST_CONFLICT") from None
                        file_verification = "UNAVAILABLE_OR_INVALID"
                    else:
                        file_verification = replay.file_verification
                return RegistrationResult(
                    "COMMITTED", stored, retry_checked_at, file_verification
                )
        except RegistryUnavailable:
            return RegistrationResult("COMMIT_UNCERTAIN")

    def resolve_subject(self, ref: RecordRef, expected_kind: RecordKind) -> Subject:
        require(ref.binding == self._binding, "REFERENCE_BINDING_MISMATCH")
        with self._read() as repo:
            value = repo.resolve(ref)
            require(value.record.kind == expected_kind, "REFERENCE_KIND_MISMATCH")
            return value.record.subject

    def inspect(self, kind: SubjectKind, key: str) -> dict | None:
        digest(key)
        with self._read() as repo:
            subject = repo.subject(kind, key)
            if subject is None:
                return None
            registrations = repo.trace(subject)
            for registration in registrations:
                registration.verify()
                self._validate_external(repo, registration.graph)
        return _history(subject, registrations)


def _history(subject: Subject, registrations: tuple[Registration, ...]) -> dict:
    records = sorted(
        (record for registration in registrations for record in registration.records),
        key=lambda value: (
            value.record.key,
            value.ref.record_sha256,
            value.ref.registration_id,
            value.ref.record_id,
        ),
    )
    withdrawals = set()
    superseded = set()
    for registration in registrations:
        for edge in registration.graph.links:
            if edge.kind.value == "WITHDRAWS":
                withdrawals.add(edge.target)
            if edge.kind.value == "SUPERSEDES":
                superseded.add(edge.target)
    decisions = [
        value
        for value in records
        if value.record.subject == subject
        and value.record.kind is RecordKind.DECLARED_REVIEW_DECISION
    ]
    dimensions = {}
    for dim in Dimension:
        matching = [
            value for value in decisions if value.record.payload["dimension"] == dim
        ]
        active = {
            value.record.payload["disposition"]
            for value in matching
            if value.ref not in withdrawals and value.ref not in superseded
        }
        if len(active) > 1:
            state = "CONFLICTING_DECLARATIONS"
        elif active:
            state = "UNVERIFIED_DECLARATIONS"
        elif matching:
            state = "NO_ACTIVE_DECLARATION"
        else:
            state = "NOT_PROVIDED"
        dimensions[dim.value] = state
    return {
        "subject": parse(subject.canonical_json),
        "subject_sha256": subject.key,
        "publication_gate": PUBLICATION_GATE,
        "qualified_decisions": dict.fromkeys(
            (dim.value for dim in Dimension), "NOT_PROVIDED"
        ),
        "declaration_summary": dimensions,
        "current_artifact_availability": "UNKNOWN",
        "records": [
            {
                **value.record.as_json(),
                "reference": value.ref.as_json(),
                **(
                    {
                        "withdrawn": value.ref in withdrawals,
                        "superseded": value.ref in superseded,
                    }
                    if value.record.kind is RecordKind.DECLARED_REVIEW_DECISION
                    else {}
                ),
            }
            for value in records
        ],
        "registrations": [
            {
                "registration_id": str(value.id),
                "intent_sha256": value.intent_sha256,
                "manifest_sha256": value.manifest_sha256,
                "manifest": parse(value.manifest_json),
            }
            for value in registrations
        ],
    }
