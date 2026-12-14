"""Small, testable helpers for safe Texdillo Pad source-file I/O."""
from __future__ import annotations

import os
import hashlib
import stat
from dataclasses import dataclass
from typing import NamedTuple
import tempfile
from pathlib import Path

MAX_FILE_SIZE = 25 * 1024 * 1024
SUPPORTED_SUFFIXES = (".tex", ".sty", ".cls", ".bib")


class FileTooLargeError(OSError):
    pass


class UnsupportedFileError(OSError):
    pass


def absolute_user_path(value: str | os.PathLike[str]) -> Path:
    return Path(os.path.abspath(os.fspath(Path(value).expanduser())))


def validate_source_path(path: Path, *, must_exist: bool = True) -> Path:
    path = absolute_user_path(path)
    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise UnsupportedFileError("Texdillo Pad opens .tex, .sty, .cls and .bib source files only.")
    if must_exist:
        if not path.exists() or not path.is_file():
            raise UnsupportedFileError("The selected path is not a regular file.")
        if path.stat().st_size > MAX_FILE_SIZE:
            raise FileTooLargeError("The file exceeds Texdillo Pad's 25 MiB responsiveness limit.")
    return path


class SourceChangedError(OSError):
    """Source identity changed during a verified read."""


class SaveVerificationError(OSError):
    """Replacement committed, but its resulting identity could not be verified."""


class DiskSignature(NamedTuple):
    mtime_ns: int
    size: int
    device: int
    inode: int
    resolved_path: str
    link_device: int
    link_inode: int
    ctime_ns: int
    link_ctime_ns: int
    content_hash: str


@dataclass(frozen=True, slots=True)
class SourceSnapshot:
    path: Path
    resolved_path: Path
    text: str
    encoding: str
    bom: bytes
    newline: str
    signature: DiskSignature
    content_hash: str


def _metadata(info: os.stat_result) -> tuple:
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _path_identity(path: Path) -> tuple:
    return path.resolve(strict=True), path.stat(), path.lstat()


def _same_path_identity(first: tuple, second: tuple) -> bool:
    return (first[0] == second[0] and _metadata(first[1]) == _metadata(second[1])
            and _metadata(first[2]) == _metadata(second[2]))


def _read_bounded(handle) -> bytes:
    return handle.read(MAX_FILE_SIZE + 1)


def _read_once(path: Path) -> tuple[bytes, DiskSignature]:
    initial = _path_identity(path)
    if not stat.S_ISREG(initial[1].st_mode):
        raise UnsupportedFileError("The selected path is not a regular file.")
    # Nonblocking open avoids hanging if a regular file is replaced with a FIFO.
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as handle:
        before = os.fstat(handle.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise UnsupportedFileError("The selected path is not a regular file.")
        if _metadata(before) != _metadata(initial[1]):
            raise SourceChangedError("The selected file changed while opening it.")
        if before.st_size > MAX_FILE_SIZE:
            raise FileTooLargeError("The file exceeds Texdillo Pad's 25 MiB responsiveness limit.")
        raw = _read_bounded(handle)
        if len(raw) > MAX_FILE_SIZE:
            raise FileTooLargeError("The file exceeds Texdillo Pad's 25 MiB responsiveness limit.")
        after = os.fstat(handle.fileno())
        try:
            final = _path_identity(path)
        except (FileNotFoundError, RuntimeError) as error:
            raise SourceChangedError("The selected file changed while reading it.") from error
        if (_metadata(before) != _metadata(after) or len(raw) != after.st_size
                or not _same_path_identity(initial, final)
                or _metadata(after) != _metadata(final[1])):
            raise SourceChangedError("The selected file changed while reading it.")
        resolved, _, link = final
        signature = DiskSignature(after.st_mtime_ns, after.st_size, after.st_dev,
                                  after.st_ino, str(resolved), link.st_dev,
                                  link.st_ino, after.st_ctime_ns, link.st_ctime_ns,
                                  hashlib.sha256(raw).hexdigest())
        return raw, signature


def _read_verified(path: Path) -> tuple[bytes, DiskSignature]:
    for attempt in range(3):
        try:
            return _read_once(path)
        except SourceChangedError:
            if attempt == 2:
                raise
    raise AssertionError("unreachable")


def read_source_snapshot(path: Path) -> SourceSnapshot:
    path = validate_source_path(path, must_exist=False)
    try:
        raw, signature = _read_verified(path)
    except RuntimeError as error:
        raise UnsupportedFileError(f"Cannot resolve source: {error}") from error
    bom = b""
    if raw.startswith(b"\xef\xbb\xbf"):
        bom, raw = raw[:3], raw[3:]
    try:
        text, encoding = raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        text, encoding = raw.decode("latin-1"), "latin-1"
    newline = "\r\n" if b"\r\n" in raw else "\n"
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return SourceSnapshot(path, Path(signature.resolved_path), text, encoding,
                          bom, newline, signature, signature.content_hash)


def read_text_file(path: Path) -> tuple[str, str, bytes, str]:
    snapshot = read_source_snapshot(path)
    return snapshot.text, snapshot.encoding, snapshot.bom, snapshot.newline


def encode_source_text(text: str, encoding: str = "utf-8", bom: bytes = b"", newline: str = "\n") -> bytes:
    normalised = text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", newline)
    payload = bom + normalised.encode(encoding)
    if len(payload) > MAX_FILE_SIZE:
        raise FileTooLargeError("The document exceeds Texdillo Pad's 25 MiB responsiveness limit.")
    return payload


def resolved_save_target(path: Path) -> Path:
    """Follow existing links; refuse broken links, cycles and non-files."""
    try:
        if path.is_symlink():
            target = path.resolve(strict=True)
            if not target.is_file():
                raise UnsupportedFileError("Symbolic link does not point to a regular file.")
            return target
        target = path.resolve(strict=False)
        if target.exists() and not target.is_file():
            raise UnsupportedFileError("Save target is not a regular file.")
        return target
    except (OSError, RuntimeError) as error:
        raise UnsupportedFileError(f"Cannot resolve save target: {error}") from error


UNSPECIFIED_SIGNATURE = object()


def atomic_write_text(path: Path, text: str, encoding: str = "utf-8", bom: bytes = b"", newline: str = "\n", *, expected_signature=UNSPECIFIED_SIGNATURE) -> DiskSignature:
    original = validate_source_path(path, must_exist=False)
    signature = disk_signature(original)
    if expected_signature is not UNSPECIFIED_SIGNATURE and signature != expected_signature:
        raise OSError("Save target changed before writing; please retry.")
    path = resolved_save_target(original)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = encode_source_text(text, encoding, bom, newline)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            mode = path.stat().st_mode & 0o777
            os.chmod(temp_name, mode)
        except OSError:
            pass
        if resolved_save_target(original) != path or disk_signature(original) != signature:
            raise OSError("Save target changed while writing; please retry.")
        staged = os.stat(temp_name)
        os.replace(temp_name, path)
        # The pathname may already have been changed by an external writer.
        # Never adopt a signature for bytes other than those we committed.
        try:
            committed = disk_signature(original)
            if (committed is None or committed.resolved_path != str(path)
                    or (committed.device, committed.inode) != (staged.st_dev, staged.st_ino)
                    or committed.size != len(payload)
                    or committed.content_hash != hashlib.sha256(payload).hexdigest()
                    or (signature is not None and original.is_symlink()
                        and (committed.link_device, committed.link_inode, committed.link_ctime_ns)
                        != (signature.link_device, signature.link_inode, signature.link_ctime_ns))):
                raise SourceChangedError("The saved file changed after replacement.")
        except (OSError, RuntimeError) as error:
            raise SaveVerificationError(f"The replacement was written, but its identity could not be verified: {error}") from error
        if os.name != "nt":
            try:
                dfd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
            except OSError:
                pass
        return committed
    finally:
        try:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
        except OSError:
            pass


def disk_signature(path: Path) -> DiskSignature | None:
    """Return a verified, content-bound signature; fail closed on read errors."""
    try:
        _, signature = _read_verified(absolute_user_path(path))
        return signature
    except FileNotFoundError:
        return None
    except RuntimeError as error:
        raise UnsupportedFileError(f"Cannot resolve source: {error}") from error


def same_renamed_content(before: DiskSignature, after: DiskSignature | None) -> bool:
    """Rename can change path and ctime, but not content or inode ownership."""
    return after is not None and (before.device, before.inode, before.link_device,
        before.link_inode, before.mtime_ns, before.size, before.content_hash) == (
        after.device, after.inode, after.link_device, after.link_inode,
        after.mtime_ns, after.size, after.content_hash)


def backing_file_status(path: Path, expected_signature: tuple | None, *, current_signature=UNSPECIFIED_SIGNATURE) -> str:
    """Describe the state of a previously-backed file.

    ``untracked`` means there is no prior on-disk signature (for example a new
    document), ``missing`` means a previously-backed path disappeared, and the
    remaining values distinguish unchanged from externally changed content.
    """
    if expected_signature is None:
        return "untracked"
    current = disk_signature(path) if current_signature is UNSPECIFIED_SIGNATURE else current_signature
    if current is None:
        return "missing"
    return "unchanged" if current == expected_signature else "changed"
