"""Add the five Evidence Registry tables to the FamilyFoodOS schema."""

MIGRATION_ID = "0046_evidence_registry_v1"
SQLITE_MIGRATION_MODE = "foreign_key_rebuild"

_SCOPE = "'DISPOSABLE_TEST', 'OPERATOR_DECLARED_TARGET_SNAPSHOT'"
_ROLES = """
    'RECEIPT_JSON', 'RECEIPT_MARKDOWN', 'RECEIPT_MARKER', 'PROPOSAL_JSON',
    'DIFF_JSON', 'DIFF_MARKDOWN', 'DIFF_MARKER', 'ORIGINAL_SOURCE'
"""


def upgrade(db):
    db.execute(f"""
        CREATE TABLE evidence_registrations (
            id CHAR(32) NOT NULL PRIMARY KEY,
            namespace CHAR(32) NOT NULL,
            receipt_scope TEXT NOT NULL CHECK (receipt_scope IN ({_SCOPE})),
            operation_key CHAR(32) NOT NULL,
            command_kind TEXT NOT NULL CHECK (command_kind IN
                ('REGISTER_CANDIDATE_A', 'RECORD_DECLARED_DECISION', 'RECORD_WITHDRAWAL')),
            manifest_schema TEXT NOT NULL CHECK (manifest_schema = 'EVIDENCE_REGISTRY_MANIFEST_V1'),
            intent_sha256 CHAR(64) NOT NULL CHECK (length(intent_sha256) = 64),
            intent_json TEXT NOT NULL,
            manifest_sha256 CHAR(64) NOT NULL CHECK (length(manifest_sha256) = 64),
            manifest_json TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            UNIQUE (namespace, receipt_scope, operation_key),
            UNIQUE (namespace, receipt_scope, id)
        )
    """)
    db.execute(f"""
        CREATE TABLE evidence_subjects (
            id CHAR(32) NOT NULL PRIMARY KEY,
            namespace CHAR(32) NOT NULL,
            receipt_scope TEXT NOT NULL CHECK (receipt_scope IN ({_SCOPE})),
            subject_kind TEXT NOT NULL CHECK (subject_kind IN
                ('SOURCE_REFERENCE', 'RECIPE_PREDECESSOR', 'REVIEW_PROPOSAL')),
            subject_key_sha256 CHAR(64) NOT NULL CHECK (length(subject_key_sha256) = 64),
            subject_json TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            UNIQUE (namespace, receipt_scope, subject_kind, subject_key_sha256),
            UNIQUE (namespace, receipt_scope, id)
        )
    """)
    db.execute(f"""
        CREATE TABLE evidence_records (
            id CHAR(32) NOT NULL PRIMARY KEY,
            namespace CHAR(32) NOT NULL,
            receipt_scope TEXT NOT NULL CHECK (receipt_scope IN ({_SCOPE})),
            registration_id CHAR(32) NOT NULL,
            subject_id CHAR(32) NOT NULL,
            record_key TEXT NOT NULL CHECK (length(record_key) BETWEEN 1 AND 64),
            record_kind TEXT NOT NULL CHECK (record_kind IN (
                'SOURCE_REFERENCE', 'SNAPSHOT', 'PROPOSAL', 'DIFF', 'TECHNICAL_CHECK',
                'DECLARED_REVIEW_DECISION', 'WITHDRAWAL')),
            payload_schema TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            record_sha256 CHAR(64) NOT NULL CHECK (length(record_sha256) = 64),
            evidence_basis TEXT NOT NULL CHECK (evidence_basis IN (
                'LOCAL_TECHNICAL_OBSERVATION', 'OPERATOR_DECLARATION',
                'UNVERIFIED_SUBJECT_DECLARATION', 'RECORDED_SOURCE_REFERENCE', 'UNKNOWN')),
            producer_revision TEXT,
            observed_at DATETIME,
            created_at DATETIME NOT NULL,
            UNIQUE (namespace, receipt_scope, id),
            UNIQUE (namespace, receipt_scope, registration_id, id),
            UNIQUE (registration_id, record_key),
            FOREIGN KEY (namespace, receipt_scope, registration_id)
                REFERENCES evidence_registrations(namespace, receipt_scope, id)
                ON DELETE RESTRICT,
            FOREIGN KEY (namespace, receipt_scope, subject_id)
                REFERENCES evidence_subjects(namespace, receipt_scope, id) ON DELETE RESTRICT
        )
    """)
    db.execute(f"""
        CREATE TABLE evidence_artifacts (
            id CHAR(32) NOT NULL PRIMARY KEY,
            namespace CHAR(32) NOT NULL,
            receipt_scope TEXT NOT NULL CHECK (receipt_scope IN ({_SCOPE})),
            record_id CHAR(32) NOT NULL,
            artifact_role TEXT NOT NULL CHECK (artifact_role IN ({_ROLES})),
            stable_artifact_id CHAR(32) NOT NULL,
            filename TEXT,
            byte_size INTEGER CHECK (typeof(byte_size) = 'integer' AND byte_size >= 0
                OR byte_size IS NULL),
            file_sha256 CHAR(64) CHECK (length(file_sha256) = 64),
            format_code TEXT,
            rights_code TEXT NOT NULL,
            locator_key TEXT,
            access_boundary_code TEXT NOT NULL,
            retrieval_status TEXT NOT NULL CHECK (retrieval_status IN
                ('VERIFIED', 'UNAVAILABLE', 'NOT_PERFORMED')),
            independently_verified_at DATETIME,
            dependent_contract TEXT NOT NULL,
            UNIQUE (record_id, artifact_role),
            FOREIGN KEY (namespace, receipt_scope, record_id)
                REFERENCES evidence_records(namespace, receipt_scope, id) ON DELETE RESTRICT,
            CHECK (
                (retrieval_status = 'VERIFIED' AND filename IS NOT NULL
                    AND byte_size IS NOT NULL AND file_sha256 IS NOT NULL
                    AND format_code IS NOT NULL AND locator_key IS NOT NULL
                    AND independently_verified_at IS NOT NULL)
                OR (artifact_role = 'ORIGINAL_SOURCE'
                    AND retrieval_status IN ('UNAVAILABLE', 'NOT_PERFORMED')
                    AND independently_verified_at IS NULL)
            )
        )
    """)
    db.execute(f"""
        CREATE TABLE evidence_links (
            namespace CHAR(32) NOT NULL,
            receipt_scope TEXT NOT NULL CHECK (receipt_scope IN ({_SCOPE})),
            registration_id CHAR(32) NOT NULL,
            from_record_id CHAR(32) NOT NULL,
            to_registration_id CHAR(32) NOT NULL,
            to_record_id CHAR(32) NOT NULL,
            link_kind TEXT NOT NULL CHECK (link_kind IN (
                'DERIVED_FROM', 'COMPARES_BASE', 'COMPARES_PROPOSAL', 'CHECKS',
                'REVIEWS', 'WITHDRAWS', 'SUPERSEDES')),
            PRIMARY KEY (registration_id, from_record_id, to_record_id, link_kind),
            CHECK (from_record_id <> to_record_id),
            FOREIGN KEY (namespace, receipt_scope, registration_id)
                REFERENCES evidence_registrations(namespace, receipt_scope, id)
                ON DELETE RESTRICT,
            FOREIGN KEY (namespace, receipt_scope, registration_id, from_record_id)
                REFERENCES evidence_records(namespace, receipt_scope, registration_id, id)
                ON DELETE RESTRICT,
            FOREIGN KEY (namespace, receipt_scope, to_registration_id, to_record_id)
                REFERENCES evidence_records(namespace, receipt_scope, registration_id, id)
                ON DELETE RESTRICT
        )
    """)
    for name, table, columns in (
        ("record_subject_kind", "records", "subject_id, record_kind"),
        ("link_to_kind", "links", "to_record_id, link_kind"),
        ("link_from_kind", "links", "from_record_id, link_kind"),
        ("artifact_stable_id", "artifacts", "stable_artifact_id"),
    ):
        db.execute(f"""
            CREATE INDEX idx_evidence_{name}
            ON evidence_{table} (namespace, receipt_scope, {columns})
        """)
