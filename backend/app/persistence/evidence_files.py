"""Owner-only local files for the developer registry boundary."""

import ctypes
import errno
import os
import stat
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from app.domain.evidence_registry import RegistryError, require, text


def _directory_flags():
    require(
        sys.platform in ("darwin", "linux") and os.open in os.supports_dir_fd,
        "UNSUPPORTED_PLATFORM",
    )
    return os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC


def absolute(path: Path) -> Path:
    _directory_flags()
    require(
        path.is_absolute()
        and path.anchor == "/"
        and ".." not in path.parts
        and len(path.parts) > 1,
        "UNSAFE_PATH",
    )
    return path


def relative(value: str) -> Path:
    value = text(value, 512)
    require(
        all(part and part not in (".", "..") for part in value.split("/"))
        and not any(char in value for char in ":\\"),
        "UNSAFE_PATH",
    )
    return Path(value)


def require_disjoint(first: Path, second: Path) -> None:
    require(
        not first.is_relative_to(second) and not second.is_relative_to(first),
        "PATH_OVERLAP",
    )


def _mac_acl_is_private(fd: int, *, allow_denials: bool = False) -> bool:
    # macOS extended ACLs can grant access independently of the mode bits.
    libc = ctypes.CDLL(None, use_errno=True)
    get_acl = libc.acl_get_fd_np
    get_acl.argtypes = [ctypes.c_int, ctypes.c_int]
    get_acl.restype = ctypes.c_void_p
    get_entry = libc.acl_get_entry
    get_entry.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    get_tag = libc.acl_get_tag_type
    get_tag.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
    release = libc.acl_free
    release.argtypes = [ctypes.c_void_p]
    acl = get_acl(fd, 0x100)  # ACL_TYPE_EXTENDED
    if not acl:
        return ctypes.get_errno() == errno.ENOENT
    try:
        selector = 0  # ACL_FIRST_ENTRY
        while True:
            entry = ctypes.c_void_p()
            ctypes.set_errno(0)
            result = get_entry(acl, selector, ctypes.byref(entry))
            if result != 0:
                return result == -1 and ctypes.get_errno() == errno.EINVAL
            tag = ctypes.c_int()
            if (
                not allow_denials
                or get_tag(entry, ctypes.byref(tag)) != 0
                or tag.value != 2
            ):
                return False
            selector = -1  # ACL_NEXT_ENTRY
    finally:
        release(acl)


def require_private(fd: int, *, directory: bool = False, transient: bool = False):
    info = os.fstat(fd)
    require(info.st_uid == os.geteuid(), "UNSAFE_PERMISSIONS")
    if directory:
        require(
            stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700,
            "UNSAFE_PERMISSIONS",
        )
    else:
        if transient and info.st_nlink == 0:
            # SQLite may unlink a rollback journal while another connection is checking it.
            raise FileNotFoundError
        require(
            stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600,
            "UNSAFE_PERMISSIONS",
        )
        require(info.st_nlink == 1, "FILE_ALIAS")
    if sys.platform == "darwin":
        require(_mac_acl_is_private(fd), "UNSAFE_PERMISSIONS")
    return info


@contextmanager
def directory(path: Path):
    path = absolute(path)
    flags = _directory_flags()
    fd = os.open("/", flags)
    try:
        for name in path.parts[1:]:
            info = os.fstat(fd)
            require(
                info.st_uid in (0, os.geteuid())
                and (not info.st_mode & 0o022 or info.st_mode & stat.S_ISVTX),
                "UNSAFE_ANCESTOR",
            )
            if sys.platform == "darwin":
                require(_mac_acl_is_private(fd, allow_denials=True), "UNSAFE_ANCESTOR")
            new_fd = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = new_fd
        require_private(fd, directory=True)
        yield fd
    finally:
        os.close(fd)


@contextmanager
def open_regular(parent: int, name: str, *, transient: bool = False):
    fd = os.open(
        name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=parent
    )
    try:
        require_private(fd, transient=transient)
        yield fd
    finally:
        os.close(fd)


def inode(info) -> tuple[int, int]:
    return info.st_dev, info.st_ino


@dataclass(frozen=True, slots=True)
class FileObservation:
    raw: bytes
    file_sha256: str
    identity: tuple[int, int]


def read_private(root: Path, name: Path, limit: int) -> FileObservation:
    require(
        not name.is_absolute() and name.parts and ".." not in name.parts, "UNSAFE_PATH"
    )
    with directory(root) as root_fd:
        parent = os.dup(root_fd)
        try:
            for part in name.parts[:-1]:
                child = os.open(part, _directory_flags(), dir_fd=parent)
                os.close(parent)
                parent = child
                require_private(parent, directory=True)
            with open_regular(parent, name.name) as fd:
                before = os.fstat(fd)
                require(before.st_size <= limit, "INPUT_TOO_LARGE")
                with os.fdopen(os.dup(fd), "rb") as stream:
                    raw = stream.read(limit + 1)
                after = require_private(fd)
                named = os.stat(name.name, dir_fd=parent, follow_symlinks=False)
                require(len(raw) <= limit, "INPUT_TOO_LARGE")
                require(
                    _file_state(before) == _file_state(after) == _file_state(named)
                    and len(raw) == after.st_size,
                    "FILE_CHANGED",
                )
                return FileObservation(raw, sha256(raw).hexdigest(), inode(after))
        finally:
            os.close(parent)


def _file_state(info):
    return inode(info), info.st_size, info.st_mtime_ns, info.st_ctime_ns


def safe_read(root: Path, name: Path, limit: int) -> FileObservation:
    try:
        return read_private(root, name, limit)
    except OSError:
        raise RegistryError("INPUT_UNAVAILABLE") from None
