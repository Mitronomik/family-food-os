"""Immutable identities and closed envelopes for the local Evidence Registry."""

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from hashlib import sha256
from uuid import RFC_4122, UUID

MAX_MANIFEST_BYTES = 1024 * 1024
INTENT_SCHEMA = "EVIDENCE_REGISTRY_INTENT_V1"
MANIFEST_SCHEMA = "EVIDENCE_REGISTRY_MANIFEST_V1"
PUBLICATION_GATE = "NO_GO_TO_CORRECTION_PUBLICATION"


class RegistryError(ValueError):
    """A fixed diagnostic with no private input values."""


class Conflict(RegistryError):
    """Persisted facts differ from the intended operation."""


class Scope(StrEnum):
    DISPOSABLE_TEST = "DISPOSABLE_TEST"
    OPERATOR_DECLARED_TARGET_SNAPSHOT = "OPERATOR_DECLARED_TARGET_SNAPSHOT"


class Command(StrEnum):
    REGISTER_CANDIDATE_A = "REGISTER_CANDIDATE_A"
    RECORD_DECLARED_DECISION = "RECORD_DECLARED_DECISION"
    RECORD_WITHDRAWAL = "RECORD_WITHDRAWAL"


class SubjectKind(StrEnum):
    SOURCE_REFERENCE = "SOURCE_REFERENCE"
    RECIPE_PREDECESSOR = "RECIPE_PREDECESSOR"
    REVIEW_PROPOSAL = "REVIEW_PROPOSAL"


class RecordKind(StrEnum):
    SOURCE_REFERENCE = "SOURCE_REFERENCE"
    SNAPSHOT = "SNAPSHOT"
    PROPOSAL = "PROPOSAL"
    DIFF = "DIFF"
    TECHNICAL_CHECK = "TECHNICAL_CHECK"
    DECLARED_REVIEW_DECISION = "DECLARED_REVIEW_DECISION"
    WITHDRAWAL = "WITHDRAWAL"


class Role(StrEnum):
    RECEIPT_JSON = "RECEIPT_JSON"
    RECEIPT_MARKDOWN = "RECEIPT_MARKDOWN"
    RECEIPT_MARKER = "RECEIPT_MARKER"
    PROPOSAL_JSON = "PROPOSAL_JSON"
    DIFF_JSON = "DIFF_JSON"
    DIFF_MARKDOWN = "DIFF_MARKDOWN"
    DIFF_MARKER = "DIFF_MARKER"
    ORIGINAL_SOURCE = "ORIGINAL_SOURCE"


class Basis(StrEnum):
    LOCAL_TECHNICAL_OBSERVATION = "LOCAL_TECHNICAL_OBSERVATION"
    OPERATOR_DECLARATION = "OPERATOR_DECLARATION"
    UNVERIFIED_SUBJECT_DECLARATION = "UNVERIFIED_SUBJECT_DECLARATION"
    RECORDED_SOURCE_REFERENCE = "RECORDED_SOURCE_REFERENCE"
    UNKNOWN = "UNKNOWN"


class LinkKind(StrEnum):
    DERIVED_FROM = "DERIVED_FROM"
    COMPARES_BASE = "COMPARES_BASE"
    COMPARES_PROPOSAL = "COMPARES_PROPOSAL"
    CHECKS = "CHECKS"
    REVIEWS = "REVIEWS"
    WITHDRAWS = "WITHDRAWS"
    SUPERSEDES = "SUPERSEDES"


class Retrieval(StrEnum):
    VERIFIED = "VERIFIED"
    UNAVAILABLE = "UNAVAILABLE"
    NOT_PERFORMED = "NOT_PERFORMED"


class Dimension(StrEnum):
    WHOLE_PROCESS = "WHOLE_PROCESS"
    SUCCESSOR_OUTPUT_NUTRITION = "SUCCESSOR_OUTPUT_NUTRITION"
    OWNER_CURRENT_VERSION_CONSENT = "OWNER_CURRENT_VERSION_CONSENT"


class Disposition(StrEnum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    ABSTAIN = "ABSTAIN"


def require(condition: bool, code: str = "INVALID_ENVELOPE") -> None:
    if not condition:
        raise RegistryError(code)


def fields(value: object, names: str) -> dict:
    require(type(value) is dict and value.keys() == set(names.split()))
    return value


def text(value: object, limit: int = 256) -> str:
    require(type(value) is str and 0 < len(value) <= limit)
    require(not any(ord(char) < 32 or ord(char) == 127 for char in value))
    return value


def token(value: object, limit: int = 64) -> str:
    value = text(value, limit)
    require(re.fullmatch(r"[A-Za-z0-9_-]+", value) is not None)
    return value


def digest(value: object) -> str:
    require(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None)
    return value


def uuid4_value(value: object) -> UUID:
    if type(value) is str:
        try:
            result = UUID(value)
        except ValueError:
            raise RegistryError("INVALID_UUID") from None
        require(str(result) == value, "INVALID_UUID")
        value = result
    require(
        type(value) is UUID and value.variant == RFC_4122 and value.version == 4,
        "INVALID_UUID",
    )
    return value


def utc(value: object) -> datetime:
    if type(value) is str:
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            raise RegistryError("INVALID_INSTANT") from None
    require(
        type(value) is datetime and value.utcoffset() is not None, "INVALID_INSTANT"
    )
    try:
        return value.astimezone(UTC)
    except (ValueError, OverflowError):
        raise RegistryError("INVALID_INSTANT") from None


def instant(value: datetime | None) -> str | None:
    return utc(value).isoformat() if value is not None else None


def _bounded(value: object, depth: int = 0) -> None:
    require(depth <= 32)
    if type(value) is dict:
        require(len(value) <= 128)
        for key, child in value.items():
            text(key)
            _bounded(child, depth + 1)
    elif type(value) is list:
        require(len(value) <= 256)
        for child in value:
            _bounded(child, depth + 1)
    elif type(value) is str:
        require(len(value) <= 16384)
    elif type(value) is int:
        require(-(2**63) <= value < 2**63)
    else:
        require(value is None or type(value) is bool)


def canonical(value: object) -> str:
    _bounded(value)
    try:
        result = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        require(len(result.encode("utf-8")) <= MAX_MANIFEST_BYTES)
    except (UnicodeError, ValueError) as exc:
        if isinstance(exc, RegistryError):
            raise
        raise RegistryError("INVALID_JSON") from None
    return result


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _invalid_number(_):
    raise RegistryError("UNSUPPORTED_JSON_NUMBER")


def parse(raw: bytes | str) -> object:
    try:
        raw = raw.encode("utf-8") if isinstance(raw, str) else raw
        require(len(raw) <= MAX_MANIFEST_BYTES)
        result = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_pairs,
            parse_float=_invalid_number,
            parse_constant=_invalid_number,
        )
        canonical(result)
        return result
    except (ValueError, UnicodeError, RecursionError) as exc:
        if isinstance(exc, RegistryError):
            raise
        raise RegistryError("INVALID_JSON") from None


def seal(raw: str) -> str:
    return sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class Binding:
    namespace: UUID
    scope: Scope

    def __post_init__(self):
        uuid4_value(self.namespace)
        require(type(self.namespace) is UUID and type(self.scope) is Scope)

    def as_json(self) -> dict:
        return {"namespace": str(self.namespace), "receipt_scope": self.scope.value}


_SUBJECT_FIELDS = {
    SubjectKind.SOURCE_REFERENCE: "source_sha256 card source_version",
    SubjectKind.RECIPE_PREDECESSOR: "recipe_code target_label predecessor_id content_sha256 process_sha256",
    SubjectKind.REVIEW_PROPOSAL: "predecessor_key_sha256 proposal_sha256 proposed_process_sha256",
}


@dataclass(frozen=True, slots=True)
class Subject:
    binding: Binding
    kind: SubjectKind
    canonical_json: str

    def __post_init__(self):
        require(type(self.kind) is SubjectKind)
        envelope = fields(
            parse(self.canonical_json), "schema namespace receipt_scope kind identity"
        )
        require(
            envelope == self._envelope(self.binding, self.kind, envelope["identity"])
        )
        require(canonical(envelope) == self.canonical_json)
        values = fields(envelope["identity"], _SUBJECT_FIELDS[self.kind])
        for key, value in values.items():
            if key.endswith("_sha256"):
                digest(value)
            elif key == "predecessor_id":
                uuid4_value(value)
            elif key == "target_label":
                token(value)
            else:
                text(value)

    @staticmethod
    def _envelope(binding: Binding, kind: SubjectKind, values: dict) -> dict:
        return {
            "schema": "EVIDENCE_REGISTRY_SUBJECT_V1",
            **binding.as_json(),
            "kind": kind.value,
            "identity": values,
        }

    @classmethod
    def make(cls, binding: Binding, kind: SubjectKind, **values) -> "Subject":
        return cls(binding, kind, canonical(cls._envelope(binding, kind, values)))

    @property
    def key(self) -> str:
        return seal(self.canonical_json)

    @property
    def identity(self) -> dict:
        return parse(self.canonical_json)["identity"]


@dataclass(frozen=True, slots=True)
class RecordRef:
    binding: Binding
    registration_id: UUID
    record_id: UUID
    record_sha256: str

    def __post_init__(self):
        for value in (self.registration_id, self.record_id):
            require(type(value) is UUID)
            uuid4_value(value)
        digest(self.record_sha256)

    @classmethod
    def from_json(cls, value: object) -> "RecordRef":
        value = fields(
            value, "namespace receipt_scope registration_id record_id record_sha256"
        )
        return cls(
            Binding(uuid4_value(value["namespace"]), Scope(value["receipt_scope"])),
            uuid4_value(value["registration_id"]),
            uuid4_value(value["record_id"]),
            digest(value["record_sha256"]),
        )

    def as_json(self) -> dict:
        return {
            **self.binding.as_json(),
            "registration_id": str(self.registration_id),
            "record_id": str(self.record_id),
            "record_sha256": self.record_sha256,
        }


_PAYLOAD_FIELDS = {
    RecordKind.SOURCE_REFERENCE: "source_sha256 name source_version card rights_code rights_reference",
    RecordKind.SNAPSHOT: (
        "receipt_schema content_schema artifact_roles status target tool content_sha256 process_sha256"
        " recipe_code predecessor_id source_sha256 prepared_authority_id prepared_value_set_sha256"
    ),
    RecordKind.PROPOSAL: (
        "proposal_schema mode proposal_sha256 base_content_sha256 base_process_sha256"
        " proposed_process_sha256 operations"
    ),
    RecordKind.DIFF: (
        "report_schema mode status comparison_sha256 base_content_sha256 proposal_sha256"
        " base_process_sha256 proposed_process_sha256 changes unchanged_steps unchanged_groups"
        " food_uuid_mapping technology_equivalence review_decisions publication_gate input_file_sha256"
    ),
    RecordKind.TECHNICAL_CHECK: "check_code check_version outcome checked tool_revision reason",
    RecordKind.DECLARED_REVIEW_DECISION: (
        "dimension disposition reviewer_reference role declared_at evidence_reference subject_sha256"
        " proposal_sha256 authority proposal supporting_diff supersedes"
    ),
    RecordKind.WITHDRAWAL: "target reason_code actor_reference declared_at authority",
}
_SUBJECT_BY_RECORD = {
    RecordKind.SOURCE_REFERENCE: SubjectKind.SOURCE_REFERENCE,
    RecordKind.SNAPSHOT: SubjectKind.RECIPE_PREDECESSOR,
    RecordKind.PROPOSAL: SubjectKind.REVIEW_PROPOSAL,
    RecordKind.DIFF: SubjectKind.REVIEW_PROPOSAL,
    RecordKind.DECLARED_REVIEW_DECISION: SubjectKind.REVIEW_PROPOSAL,
    RecordKind.WITHDRAWAL: SubjectKind.REVIEW_PROPOSAL,
}
_BASIS_BY_RECORD = {
    RecordKind.SOURCE_REFERENCE: Basis.RECORDED_SOURCE_REFERENCE,
    RecordKind.SNAPSHOT: Basis.OPERATOR_DECLARATION,
    RecordKind.PROPOSAL: Basis.OPERATOR_DECLARATION,
    RecordKind.DIFF: Basis.OPERATOR_DECLARATION,
    RecordKind.TECHNICAL_CHECK: Basis.LOCAL_TECHNICAL_OBSERVATION,
    RecordKind.DECLARED_REVIEW_DECISION: Basis.UNVERIFIED_SUBJECT_DECLARATION,
    RecordKind.WITHDRAWAL: Basis.UNVERIFIED_SUBJECT_DECLARATION,
}


def payload_schema(kind: RecordKind) -> str:
    return f"EVIDENCE_REGISTRY_{kind.value}_V1"


def _verify_payload(kind: RecordKind, payload: dict, subject: Subject) -> None:
    require(payload["schema"] == payload_schema(kind))
    identity = subject.identity
    for key, value in payload.items():
        if key.endswith("_sha256") and key != "input_file_sha256":
            digest(value)
        if key in identity:
            require(value == identity[key])
    if kind is RecordKind.SOURCE_REFERENCE:
        for key in ("name", "rights_code", "rights_reference"):
            text(payload[key])
    elif kind is RecordKind.SNAPSHOT:
        require(payload["status"] == "PREDECESSOR_MATCH")
        uuid4_value(payload["prepared_authority_id"])
        require(
            payload["artifact_roles"]
            == [r.value for r in Role if r.name.startswith("RECEIPT_")]
        )
        target = fields(
            payload["target"],
            "id operator_declared_context observed_at schema_lineage recorded_schema_revision schema_revision",
        )
        tool = fields(
            payload["tool"], "receipt_schema operator_declared_source_revision"
        )
        require(target["id"] == identity["target_label"])
        require(target["schema_lineage"] == "known_prefix")
        require(target["schema_revision"] == target["recorded_schema_revision"])
        token(target["schema_revision"])
        scope = {
            Scope.DISPOSABLE_TEST: "disposable-test",
            Scope.OPERATOR_DECLARED_TARGET_SNAPSHOT: "target-snapshot",
        }
        require(target["operator_declared_context"] == scope[subject.binding.scope])
        require(payload["prepared_authority_id"] == identity["predecessor_id"])
        require(tool["receipt_schema"] == payload["receipt_schema"])
        revision = tool["operator_declared_source_revision"]
        require(
            revision is None
            or type(revision) is str
            and re.fullmatch(r"[0-9a-f]{40}", revision) is not None
        )
        require(target["observed_at"] == instant(utc(target["observed_at"])))
        token(payload["receipt_schema"])
        token(payload["content_schema"])
    elif kind is RecordKind.PROPOSAL:
        require(payload["mode"] == "REVIEW_ONLY")
        token(payload["proposal_schema"])
        require(type(payload["operations"]) is list and len(payload["operations"]) <= 1)
        for operation in payload["operations"]:
            fields(operation, "path before_sha256 after_sha256 evidence_reference")
            require(operation["path"] == "steps/4/instruction")
            digest(operation["before_sha256"])
            digest(operation["after_sha256"])
            text(operation["evidence_reference"])
    elif kind is RecordKind.DIFF:
        require(payload["publication_gate"] == PUBLICATION_GATE)
        require(payload["mode"] == "BASE_TO_PROPOSAL")
        token(payload["report_schema"])
        require(payload["status"] in ("CHANGES_DETECTED", "NO_CHANGES"))
        changed = payload["status"] == "CHANGES_DETECTED"
        require(
            type(payload["changes"]) is list and len(payload["changes"]) == int(changed)
        )
        steps = payload["unchanged_steps"]
        require(
            type(steps) is list and all(type(position) is int for position in steps)
        )
        require(steps == ([1, 2, 3] if changed else [1, 2, 3, 4]))
        require(
            payload["unchanged_groups"]
            == ["equipment", "ingredients", "source_reference"]
        )
        require(payload["technology_equivalence"] == "NOT_ASSESSED")
        require(payload["food_uuid_mapping"] == "OPERATOR_RECEIPT_ONLY")
        decisions = fields(
            payload["review_decisions"],
            "source_process successor_nutrition_output owner_current_version_consent",
        )
        require(set(decisions.values()) == {"NOT_PROVIDED"})
        for change in payload["changes"]:
            fields(change, "path before_sha256 after_sha256")
            require(change["path"] == "steps/4/instruction")
            digest(change["before_sha256"])
            digest(change["after_sha256"])
        for value in fields(
            payload["input_file_sha256"],
            "snapshot.json review.md complete.json proposal.json",
        ).values():
            digest(value)
    elif kind is RecordKind.TECHNICAL_CHECK:
        require(payload["outcome"] in ("PASS", "FAIL", "UNAVAILABLE", "NOT_PERFORMED"))
        checked = fields(payload["checked"], "record_key record_sha256")
        token(checked["record_key"])
        digest(checked["record_sha256"])
        for key in ("check_code", "check_version", "tool_revision", "reason"):
            token(payload[key])
    elif kind is RecordKind.DECLARED_REVIEW_DECISION:
        Dimension(payload["dimension"])
        Disposition(payload["disposition"])
        require(payload["subject_sha256"] == subject.key)
        require(payload["authority"] == "UNVERIFIED")
        for key in ("reviewer_reference", "role", "evidence_reference"):
            text(payload[key])
        for key in ("proposal", "supporting_diff", "supersedes"):
            if key == "proposal" or payload[key] is not None:
                require(RecordRef.from_json(payload[key]).binding == subject.binding)
        utc(payload["declared_at"])
    elif kind is RecordKind.WITHDRAWAL:
        require(payload["authority"] == "UNVERIFIED")
        require(RecordRef.from_json(payload["target"]).binding == subject.binding)
        token(payload["reason_code"])
        text(payload["actor_reference"])
        utc(payload["declared_at"])


@dataclass(frozen=True, slots=True)
class Record:
    key: str
    kind: RecordKind
    subject: Subject
    basis: Basis
    payload_json: str
    observed_at: datetime | None = None
    producer_revision: str | None = None

    def __post_init__(self):
        token(self.key)
        require(type(self.kind) is RecordKind and type(self.basis) is Basis)
        require(
            self.subject.kind == _SUBJECT_BY_RECORD.get(self.kind, self.subject.kind)
        )
        require(self.basis == _BASIS_BY_RECORD[self.kind])
        if self.producer_revision is not None:
            token(self.producer_revision)
        if self.observed_at is not None:
            object.__setattr__(self, "observed_at", utc(self.observed_at))
        payload = fields(
            parse(self.payload_json), "schema " + _PAYLOAD_FIELDS[self.kind]
        )
        require(canonical(payload) == self.payload_json)
        _verify_payload(self.kind, payload, self.subject)
        if self.kind in (RecordKind.DECLARED_REVIEW_DECISION, RecordKind.WITHDRAWAL):
            require(payload["declared_at"] == instant(self.observed_at))
        if self.kind is RecordKind.SNAPSHOT:
            require(utc(payload["target"]["observed_at"]) == self.observed_at)
            require(
                payload["tool"]["operator_declared_source_revision"]
                == self.producer_revision
            )

    @classmethod
    def make(
        cls, key, kind, subject, payload, *, observed_at=None, producer_revision=None
    ):
        return cls(
            key,
            kind,
            subject,
            _BASIS_BY_RECORD[kind],
            canonical({**payload, "schema": payload_schema(kind)}),
            observed_at,
            producer_revision,
        )

    @property
    def payload(self) -> dict:
        return parse(self.payload_json)

    def as_json(self) -> dict:
        return {
            **self.subject.binding.as_json(),
            "record_key": self.key,
            "record_kind": self.kind.value,
            "subject_sha256": self.subject.key,
            "evidence_basis": self.basis.value,
            "producer_revision": self.producer_revision,
            "observed_at": instant(self.observed_at),
            "payload": self.payload,
        }

    @property
    def sha256(self) -> str:
        return seal(canonical(self.as_json()))


@dataclass(frozen=True, slots=True)
class Artifact:
    record_key: str
    role: Role
    stable_id: UUID
    filename: str | None
    byte_size: int | None
    file_sha256: str | None
    format_code: str | None
    rights_code: str
    locator_key: str | None
    access_boundary_code: str
    retrieval_status: Retrieval
    independently_verified_at: datetime | None
    dependent_contract: str

    def __post_init__(self):
        token(self.record_key)
        uuid4_value(self.stable_id)
        require(type(self.stable_id) is UUID and type(self.role) is Role)
        require(type(self.retrieval_status) is Retrieval)
        token(self.rights_code)
        token(self.access_boundary_code)
        token(self.dependent_contract, 128)
        if self.filename is not None:
            text(self.filename)
            require(
                self.filename not in (".", "..")
                and not any(c in self.filename for c in "/\\")
            )
        if self.byte_size is not None:
            require(
                type(self.byte_size) is int
                and 0 <= self.byte_size <= MAX_MANIFEST_BYTES
            )
        if self.file_sha256 is not None:
            digest(self.file_sha256)
        for value in (self.format_code, self.locator_key):
            if value is not None:
                token(value, 128)
        if self.retrieval_status is Retrieval.VERIFIED:
            require(
                None
                not in (
                    self.filename,
                    self.byte_size,
                    self.file_sha256,
                    self.format_code,
                    self.locator_key,
                    self.independently_verified_at,
                )
            )
            object.__setattr__(
                self, "independently_verified_at", utc(self.independently_verified_at)
            )
        else:
            require(
                self.role is Role.ORIGINAL_SOURCE
                and self.independently_verified_at is None
            )

    def as_json(self, *, observation: bool = True) -> dict:
        return {
            "record_key": self.record_key,
            "artifact_role": self.role.value,
            "stable_artifact_id": str(self.stable_id),
            "filename": self.filename,
            "byte_size": self.byte_size,
            "file_sha256": self.file_sha256,
            "format_code": self.format_code,
            "rights_code": self.rights_code,
            "locator_key": self.locator_key,
            "access_boundary_code": self.access_boundary_code,
            "retrieval_status": self.retrieval_status.value,
            "independently_verified_at": instant(self.independently_verified_at)
            if observation
            else None,
            "dependent_contract": self.dependent_contract,
        }


@dataclass(frozen=True, slots=True)
class Link:
    source: str
    kind: LinkKind
    target: str | RecordRef

    def __post_init__(self):
        token(self.source)
        require(type(self.kind) is LinkKind)
        if type(self.target) is str:
            token(self.target)
            require(self.target != self.source)
        else:
            require(type(self.target) is RecordRef)

    def as_json(self, records: dict[str, Record] | None = None) -> dict:
        if isinstance(self.target, RecordRef):
            ref = self.target.as_json()
        else:
            ref = {"record_key": self.target}
            if records is not None:
                ref["record_sha256"] = records[self.target].sha256
        return {"from": self.source, "kind": self.kind.value, "to": ref}
