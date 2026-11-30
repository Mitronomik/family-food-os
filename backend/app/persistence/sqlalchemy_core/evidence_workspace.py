"""Explicit, private workspace identity and transaction composition."""

import os
import sqlite3
from collections.abc import Callable
from contextlib import closing, contextmanager
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.pool import NullPool

from app.db.config import DEFAULT_DATABASE_PATH, DatabaseConfig, get_database_config
from app.db.migration_lineage import (
    has_family_food_workspace_identity,
    inspect_migration_lineage,
    missing_required_tables,
)
from app.db.migrations import apply_migrations
from app.db.paths import default_user_data_base_dir, resolve_user_data_paths
from app.domain.evidence_registry import Binding, Conflict, RegistryError, require
from app.persistence.evidence_files import (
    absolute,
    directory,
    inode,
    open_regular,
    require_disjoint,
    require_private,
)
from app.persistence.sqlalchemy_core.engine import _enable_sqlite_foreign_keys
from app.persistence.sqlalchemy_core.evidence_registry import (
    TABLES,
    CoreEvidenceRepository,
)
from app.persistence.sqlalchemy_core.uow import (
    SqlAlchemyReadOnlyScope,
    SqlAlchemyUnitOfWork,
)
from app.services.evidence_registry import (
    EvidenceRegistry,
    RegistryBusy,
    RegistryUnavailable,
)

_PURPOSE = "EVIDENCE_REGISTRY_V1"
_PREFIX = "evidence_registry."


def _markers(binding: Binding) -> list[tuple[str, str, str, str]]:
    return [
        (
            _PREFIX + "namespace",
            str(binding.namespace),
            "string",
            "Evidence Registry v1 workspace namespace.",
        ),
        (
            _PREFIX + "receipt_scope",
            binding.scope.value,
            "string",
            "Evidence Registry v1 workspace receipt scope.",
        ),
        (
            _PREFIX + "workspace_purpose",
            _PURPOSE,
            "string",
            "Evidence Registry v1 dedicated workspace.",
        ),
    ]


def _check_layout(path: Path, artifact_root: Path, exclusions: tuple[Path, ...]):
    absolute(path)
    absolute(artifact_root)
    require_disjoint(path.parent, artifact_root)
    protected = (
        default_user_data_base_dir(),
        resolve_user_data_paths().base_dir,
        DEFAULT_DATABASE_PATH.parent,
        get_database_config().path,
    )
    for other in protected:
        require_disjoint(path.parent, other.absolute().resolve())
        require_disjoint(artifact_root, other.absolute().resolve())
    for other in exclusions:
        absolute(other)
        require_disjoint(path.parent, other)
        require_disjoint(artifact_root, other)
    with directory(artifact_root):
        pass


def _check_file(path: Path, expected=None):
    with directory(path.parent) as parent:
        with open_regular(parent, path.name) as fd:
            identity = inode(os.fstat(fd))
        for suffix in ("-journal", "-wal", "-shm"):
            try:
                with open_regular(parent, path.name + suffix, transient=True):
                    pass
            except FileNotFoundError:
                pass
    require(expected is None or identity == expected, "WORKSPACE_FILE_CHANGED")
    return identity


def _connect(path: Path, identity, *, write: bool):
    _check_file(path, identity)
    connection = sqlite3.connect(
        path.as_uri() + ("?mode=rw" if write else "?mode=ro"),
        uri=True,
        timeout=1.5,
        autocommit=False,
    )
    try:
        _check_file(path, identity)
    except (RegistryError, OSError):
        connection.close()
        raise
    return connection


def _check_schema(db, binding: Binding, *, initial: bool = False):
    lineage = inspect_migration_lineage(db)
    require(
        lineage.is_current_head
        and not missing_required_tables(db, lineage.applied_ids),
        "WORKSPACE_SCHEMA_MISMATCH",
    )
    require(
        has_family_food_workspace_identity(db, lineage.applied_ids),
        "WORKSPACE_PRODUCT_MISMATCH",
    )
    rows = db.execute(
        "SELECT key, value, value_type, description FROM app_settings "
        "WHERE key GLOB 'evidence_registry.*' ORDER BY key"
    ).fetchall()
    require(
        rows == ([] if initial else _markers(binding)), "WORKSPACE_BINDING_MISMATCH"
    )
    for table in TABLES:
        if initial:
            unexpected = db.execute(f"SELECT 1 FROM {table.name} LIMIT 1").fetchone()
        else:
            unexpected = db.execute(
                f"SELECT 1 FROM {table.name} WHERE namespace <> ? OR receipt_scope <> ? LIMIT 1",
                (binding.namespace.hex, binding.scope.value),
            ).fetchone()
        if unexpected:
            raise Conflict("WORKSPACE_SCOPE_CONFLICT")


def _engine(path, identity, *, write):
    engine = create_engine(
        "sqlite+pysqlite://",
        creator=lambda: _connect(path, identity, write=write),
        poolclass=NullPool,
        hide_parameters=True,
    )
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


def _sqlite_failure(error):
    original = getattr(error, "orig", error)
    if getattr(original, "sqlite_errorcode", 0) & 0xFF in (
        sqlite3.SQLITE_BUSY,
        sqlite3.SQLITE_LOCKED,
    ):
        raise RegistryBusy("WORKSPACE_BUSY") from None
    raise RegistryUnavailable("WORKSPACE_UNAVAILABLE") from None


class _WriteUnit(SqlAlchemyUnitOfWork):
    def __init__(self, engine, workspace, after_insert):
        super().__init__(engine)
        self._workspace = workspace
        self._after_insert = after_insert

    @property
    def registry(self):
        return CoreEvidenceRepository(
            self.adapter_connection, self._workspace.binding, self._after_insert
        )

    def commit(self):
        self._workspace.check_identity()
        super().commit()


class EvidenceWorkspace:
    """Validated file/binding shared by separately constructed query and write scopes."""

    def __init__(
        self, path: Path, artifact_root: Path, binding: Binding, *, exclusions=()
    ):
        self.binding = binding
        self.path = path
        self.artifact_root = artifact_root
        try:
            _check_layout(path, artifact_root, exclusions)
            self._identity = _check_file(path)
        except OSError:
            raise RegistryUnavailable("WORKSPACE_UNAVAILABLE") from None

    def check_identity(self):
        _check_file(self.path, self._identity)

    def verify(self):
        """Validate a possibly-uncertain setup with a read-only existing-file open."""
        try:
            with closing(_connect(self.path, self._identity, write=False)) as db:
                _check_schema(db, self.binding)
        except (sqlite3.Error, OSError) as exc:
            _sqlite_failure(exc)

    @contextmanager
    def read(self):
        self.verify()
        engine = _engine(self.path, self._identity, write=False)
        try:
            with SqlAlchemyReadOnlyScope(engine) as scope:
                raw = scope.adapter_connection.connection.driver_connection
                _check_schema(raw, self.binding)
                yield CoreEvidenceRepository(scope.adapter_connection, self.binding)
                self.check_identity()
        except (SQLAlchemyError, sqlite3.Error, OSError) as exc:
            _sqlite_failure(exc)
        finally:
            engine.dispose()

    @contextmanager
    def write(self, after_insert):
        self.verify()
        engine = _engine(self.path, self._identity, write=True)
        try:
            with _WriteUnit(engine, self, after_insert) as unit:
                raw = unit.adapter_connection.connection.driver_connection
                _check_schema(raw, self.binding)
                yield unit
        except IntegrityError as exc:
            if getattr(exc.orig, "sqlite_errorcode", None) in (
                sqlite3.SQLITE_CONSTRAINT_UNIQUE,
                sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY,
            ):
                raise RegistryBusy("CONCURRENT_REGISTRATION") from None
            raise Conflict("WORKSPACE_CONSTRAINT_CONFLICT") from None
        except (OperationalError, SQLAlchemyError, sqlite3.Error, OSError) as exc:
            _sqlite_failure(exc)
        finally:
            engine.dispose()

    def service(self, *, clock=None, after_insert: Callable = lambda _group: None):
        return EvidenceRegistry(
            self.binding,
            lambda: self.write(after_insert),
            self.read,
            **({"clock": clock} if clock is not None else {}),
        )


def initialize_workspace(
    path: Path,
    artifact_root: Path,
    binding: Binding,
    *,
    exclusions=(),
    after_marker=lambda _index: None,
) -> str:
    """Create once. A failed destination is left in place for explicit inspection."""
    try:
        _check_layout(path, artifact_root, exclusions)
        with directory(path.parent) as parent:
            fd = os.open(
                path.name,
                os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_RDWR | os.O_CLOEXEC,
                mode=0o600,
                dir_fd=parent,
            )
            try:
                identity = inode(require_private(fd))
            finally:
                os.close(fd)
    except FileExistsError:
        raise RegistryError("WORKSPACE_ALREADY_EXISTS") from None
    except OSError:
        raise RegistryUnavailable("WORKSPACE_UNAVAILABLE") from None
    _check_file(path, identity)
    apply_migrations(DatabaseConfig(path))
    engine = _engine(path, identity, write=True)
    committing = False
    try:
        with SqlAlchemyUnitOfWork(engine) as unit:
            connection = unit.adapter_connection
            raw = connection.connection.driver_connection
            _check_schema(raw, binding, initial=True)
            for index, marker in enumerate(_markers(binding)):
                connection.exec_driver_sql(
                    "INSERT INTO app_settings (key, value, value_type, description) VALUES (?, ?, ?, ?)",
                    marker,
                )
                after_marker(index)
            _check_schema(raw, binding)
            _check_file(path, identity)
            committing = True
            unit.commit()
    except Exception as exc:
        if committing:
            return "COMMIT_UNCERTAIN"
        if isinstance(exc, (SQLAlchemyError, sqlite3.Error, OSError)):
            _sqlite_failure(exc)
        raise
    finally:
        engine.dispose()
    return "INITIALIZED"
