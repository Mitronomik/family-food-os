"""Core mappings and insert-only repository for the Evidence Registry."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Column, Integer, MetaData, String, Table, and_, or_, select

from app.domain.evidence_registry import (
    MANIFEST_SCHEMA,
    Artifact,
    Basis,
    Binding,
    Command,
    Conflict,
    Link,
    LinkKind,
    Record,
    RecordKind,
    RecordRef,
    RegistryError,
    Retrieval,
    Role,
    Subject,
    SubjectKind,
    require,
    seal,
)
from app.domain.evidence_registry_graph import Graph, Operation
from app.persistence.sqlalchemy_core.types import UTCDateTime, entity_uuid_type
from app.services.evidence_registry import RegisteredRecord, Registration

_metadata = MetaData()


def _table(name, uuid_columns, **columns):
    types = {
        "id": entity_uuid_type(),
        "namespace": entity_uuid_type(),
        "receipt_scope": String(),
        **{key: entity_uuid_type() for key in uuid_columns.split()},
        **columns,
    }
    return Table(
        "evidence_" + name,
        _metadata,
        *(
            Column(key, value, primary_key=(key == "id"))
            for key, value in types.items()
        ),
    )


registrations = _table(
    "registrations",
    "operation_key",
    command_kind=String(),
    manifest_schema=String(),
    intent_sha256=String(),
    intent_json=String(),
    manifest_sha256=String(),
    manifest_json=String(),
    created_at=UTCDateTime(),
)
subjects = _table(
    "subjects",
    "",
    subject_kind=String(),
    subject_key_sha256=String(),
    subject_json=String(),
    created_at=UTCDateTime(),
)
records = _table(
    "records",
    "registration_id subject_id",
    record_key=String(),
    record_kind=String(),
    payload_schema=String(),
    payload_json=String(),
    record_sha256=String(),
    evidence_basis=String(),
    producer_revision=String(),
    observed_at=UTCDateTime(),
    created_at=UTCDateTime(),
)
artifacts = _table(
    "artifacts",
    "record_id stable_artifact_id",
    artifact_role=String(),
    filename=String(),
    byte_size=Integer(),
    file_sha256=String(),
    format_code=String(),
    rights_code=String(),
    locator_key=String(),
    access_boundary_code=String(),
    retrieval_status=String(),
    independently_verified_at=UTCDateTime(),
    dependent_contract=String(),
)
links = Table(
    "evidence_links",
    _metadata,
    Column("namespace", entity_uuid_type()),
    Column("receipt_scope", String()),
    *(
        Column(name, entity_uuid_type(), primary_key=name != "to_registration_id")
        for name in (
            "registration_id",
            "from_record_id",
            "to_registration_id",
            "to_record_id",
        )
    ),
    Column("link_kind", String(), primary_key=True),
)
TABLES = (registrations, subjects, records, artifacts, links)
_TRACE_LIMIT = 96


class CoreEvidenceRepository:
    def __init__(self, connection, binding: Binding, after_insert=lambda _group: None):
        self._db = connection
        self._binding = binding
        self._scope = {
            "namespace": binding.namespace,
            "receipt_scope": binding.scope.value,
        }
        self._after_insert = after_insert

    def _scoped(self, table):
        return and_(*(table.c[key] == value for key, value in self._scope.items()))

    def _select(self, table, *conditions):
        return select(table).where(self._scoped(table), *conditions)

    def _all(self, table, *conditions, limit=16):
        rows = (
            self._db.execute(self._select(table, *conditions).limit(limit + 1))
            .mappings()
            .all()
        )
        if len(rows) > limit:
            raise Conflict("PERSISTED_GRAPH_LIMIT")
        return rows

    def _one(self, table, *conditions):
        return (
            self._db.execute(self._select(table, *conditions)).mappings().one_or_none()
        )

    def _subject(self, row):
        if row is None:
            raise Conflict("PERSISTED_SUBJECT_MISSING")
        try:
            subject = Subject(
                self._binding, SubjectKind(row["subject_kind"]), row["subject_json"]
            )
            require(subject.key == row["subject_key_sha256"])
        except (ValueError, TypeError) as exc:
            raise Conflict("PERSISTED_SUBJECT_CONFLICT") from exc
        return subject

    def _subject_row(self, kind, key):
        return self._one(
            subjects,
            subjects.c.subject_kind == kind,
            subjects.c.subject_key_sha256 == key,
        )

    def subject(self, kind: SubjectKind, key: str) -> Subject | None:
        row = self._subject_row(kind, key)
        return self._subject(row) if row is not None else None

    def _load(self, row) -> Registration:
        try:
            return self._decode(row)
        except (ValueError, TypeError, KeyError) as exc:
            raise Conflict("PERSISTED_GRAPH_CONFLICT") from exc

    def _decode(self, row) -> Registration:
        require(row["manifest_schema"] == MANIFEST_SCHEMA)
        registration_id = row["id"]
        operation = Operation(
            self._binding, row["operation_key"], Command(row["command_kind"])
        )
        stored_records = self._all(
            records, records.c.registration_id == registration_id, limit=8
        )
        decoded = {}
        for stored in stored_records:
            subject = self._subject(
                self._one(subjects, subjects.c.id == stored["subject_id"])
            )
            record = Record(
                stored["record_key"],
                RecordKind(stored["record_kind"]),
                subject,
                Basis(stored["evidence_basis"]),
                stored["payload_json"],
                stored["observed_at"],
                stored["producer_revision"],
            )
            require(record.payload["schema"] == stored["payload_schema"])
            require(stored["created_at"] == row["created_at"])
            require(record.sha256 == stored["record_sha256"])
            ref = RecordRef(self._binding, registration_id, stored["id"], record.sha256)
            decoded[ref.record_id] = RegisteredRecord(ref, record)
        raw_artifacts = self._all(
            artifacts, artifacts.c.record_id.in_(decoded.keys()), limit=8
        )
        decoded_artifacts = tuple(
            self._artifact(item, decoded[item["record_id"]].record.key)
            for item in raw_artifacts
        )
        raw_links = self._all(
            links,
            or_(
                links.c.registration_id == registration_id,
                links.c.from_record_id.in_(decoded.keys()),
            ),
            limit=12,
        )
        decoded_links = []
        for item in raw_links:
            require(item["registration_id"] == registration_id)
            if item["to_registration_id"] == registration_id:
                target = decoded[item["to_record_id"]].record.key
            else:
                target_row = self._one(
                    records,
                    records.c.registration_id == item["to_registration_id"],
                    records.c.id == item["to_record_id"],
                )
                require(target_row is not None)
                target = RecordRef(
                    self._binding,
                    target_row["registration_id"],
                    target_row["id"],
                    target_row["record_sha256"],
                )
            decoded_links.append(
                Link(
                    decoded[item["from_record_id"]].record.key,
                    LinkKind(item["link_kind"]),
                    target,
                )
            )
        decoded_records = tuple(decoded.values())
        graph = Graph(
            operation,
            tuple(item.record for item in decoded_records),
            decoded_artifacts,
            tuple(decoded_links),
        )
        result = Registration(
            registration_id,
            graph,
            decoded_records,
            row["intent_json"],
            row["intent_sha256"],
            row["manifest_json"],
            row["manifest_sha256"],
        )
        result.verify()
        return result

    @staticmethod
    def _artifact(row, record_key):
        return Artifact(
            record_key,
            Role(row["artifact_role"]),
            row["stable_artifact_id"],
            row["filename"],
            row["byte_size"],
            row["file_sha256"],
            row["format_code"],
            row["rights_code"],
            row["locator_key"],
            row["access_boundary_code"],
            Retrieval(row["retrieval_status"]),
            row["independently_verified_at"],
            row["dependent_contract"],
        )

    def find(self, operation_key: UUID) -> Registration | None:
        row = self._one(registrations, registrations.c.operation_key == operation_key)
        return self._load(row) if row is not None else None

    def resolve(self, ref: RecordRef) -> RegisteredRecord:
        require(ref.binding == self._binding, "REFERENCE_BINDING_MISMATCH")
        row = self._one(registrations, registrations.c.id == ref.registration_id)
        if row is not None:
            for item in self._load(row).records:
                if item.ref == ref:
                    return item
        raise RegistryError("EXACT_RECORD_REFERENCE_UNRESOLVED")

    def trace(self, subject: Subject) -> tuple[Registration, ...]:
        require(subject.binding == self._binding)
        row = self._subject_row(subject.kind, subject.key)
        if self._subject(row) != subject:
            raise Conflict("PERSISTED_SUBJECT_CONFLICT")
        ids = self._db.scalars(
            select(records.c.registration_id)
            .where(self._scoped(records), records.c.subject_id == row["id"])
            .distinct()
            .order_by(records.c.registration_id)
            .limit(_TRACE_LIMIT + 1)
        ).all()
        if len(ids) > _TRACE_LIMIT:
            raise RegistryError("TRACE_LIMIT_EXCEEDED")
        return tuple(
            self._load(self._one(registrations, registrations.c.id == value))
            for value in ids
        )

    def _insert(self, table, values):
        if values:
            self._db.execute(
                table.insert(), [{**self._scope, **value} for value in values]
            )
        self._after_insert(table.name)

    def _check_artifact_reuse(self, artifact: Artifact):
        stmt = self._select(
            artifacts, artifacts.c.stable_artifact_id == artifact.stable_id
        )
        for row in self._db.execute(stmt).mappings():
            existing = self._artifact(row, artifact.record_key)
            for name in (
                "role",
                "rights_code",
                "access_boundary_code",
                "dependent_contract",
            ):
                if getattr(existing, name) != getattr(artifact, name):
                    raise Conflict("STABLE_ARTIFACT_CONFLICT")
            for name in (
                "filename",
                "byte_size",
                "file_sha256",
                "format_code",
                "locator_key",
            ):
                before, after = getattr(existing, name), getattr(artifact, name)
                if before is not None and after is not None and before != after:
                    raise Conflict("STABLE_ARTIFACT_CONFLICT")

    def insert(self, graph: Graph, intent_json: str, created_at: datetime) -> None:
        require(graph.operation.binding == self._binding)
        for artifact in graph.artifacts:
            self._check_artifact_reuse(artifact)
        subject_ids = {}
        new_subjects = []
        for subject in graph.subjects:
            row = self._subject_row(subject.kind, subject.key)
            if row is None:
                subject_ids[subject.key] = uuid4()
                new_subjects.append(
                    {
                        "id": subject_ids[subject.key],
                        "subject_kind": subject.kind.value,
                        "subject_key_sha256": subject.key,
                        "subject_json": subject.canonical_json,
                        "created_at": created_at,
                    }
                )
            else:
                if self._subject(row) != subject:
                    raise Conflict("PERSISTED_SUBJECT_CONFLICT")
                subject_ids[subject.key] = row["id"]
        self._insert(subjects, new_subjects)
        registration_id = uuid4()
        intent_sha = seal(intent_json)
        manifest_json = graph.manifest(intent_sha)
        self._insert(
            registrations,
            [
                {
                    "id": registration_id,
                    "operation_key": graph.operation.key,
                    "command_kind": graph.operation.command.value,
                    "manifest_schema": MANIFEST_SCHEMA,
                    "intent_json": intent_json,
                    "intent_sha256": intent_sha,
                    "manifest_json": manifest_json,
                    "manifest_sha256": seal(manifest_json),
                    "created_at": created_at,
                }
            ],
        )
        record_ids = {record.key: uuid4() for record in graph.records}
        self._insert(
            records,
            [
                {
                    "id": record_ids[record.key],
                    "registration_id": registration_id,
                    "subject_id": subject_ids[record.subject.key],
                    "record_key": record.key,
                    "record_kind": record.kind.value,
                    "payload_schema": record.payload["schema"],
                    "payload_json": record.payload_json,
                    "record_sha256": record.sha256,
                    "evidence_basis": record.basis.value,
                    "producer_revision": record.producer_revision,
                    "observed_at": record.observed_at,
                    "created_at": created_at,
                }
                for record in graph.records
            ],
        )
        new_artifacts = []
        for artifact in graph.artifacts:
            values = artifact.as_json()
            del values["record_key"]
            values.update(
                id=uuid4(),
                record_id=record_ids[artifact.record_key],
                stable_artifact_id=artifact.stable_id,
                independently_verified_at=artifact.independently_verified_at,
            )
            new_artifacts.append(values)
        self._insert(artifacts, new_artifacts)
        new_links = []
        for link in graph.links:
            if isinstance(link.target, RecordRef):
                target_registration, target_record = (
                    link.target.registration_id,
                    link.target.record_id,
                )
            else:
                target_registration, target_record = (
                    registration_id,
                    record_ids[link.target],
                )
            new_links.append(
                {
                    "registration_id": registration_id,
                    "from_record_id": record_ids[link.source],
                    "to_registration_id": target_registration,
                    "to_record_id": target_record,
                    "link_kind": link.kind.value,
                }
            )
        self._insert(links, new_links)
