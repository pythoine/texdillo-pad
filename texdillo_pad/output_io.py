"""Atomic PDF export without Qt dependencies; caller retains the preview lease."""
from __future__ import annotations

import os
import shutil
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass(frozen=True, slots=True)
class DestinationIdentity:
    resolved_path: Path
    parent_identity: tuple[int, int]
    file_identity: tuple | None


class ExportCommittedError(OSError):
    """Output committed, but post-commit durability verification failed."""


def _identity(info: os.stat_result) -> tuple:
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def pdf_destination_identity(path: Path, *, protected_root: Path | None = None) -> DestinationIdentity:
    path = Path(os.path.abspath(path))
    try:
        parent = path.parent.resolve(strict=True)
    except RuntimeError as error:
        raise OSError(f"Cannot resolve export directory: {error}") from error
    parent_stat = parent.stat()
    resolved = parent / path.name
    if protected_root is not None and resolved.is_relative_to(protected_root.resolve()):
        raise OSError("Cannot export into preview-owned temporary storage.")
    try:
        info = path.lstat()
    except FileNotFoundError:
        identity = None
    else:
        if not stat.S_ISREG(info.st_mode):
            raise OSError("Export destination must be a regular file, not a symbolic link or special file.")
        identity = _identity(info)
    return DestinationIdentity(resolved, (parent_stat.st_dev, parent_stat.st_ino), identity)


def atomic_export_pdf(source: Path, target: Path, *, expected: DestinationIdentity,
                      protected_root: Path | None = None,
                      still_valid: Callable[[], bool] = lambda: True) -> None:
    """Stage all bytes beside the destination; compare identities before commit.

    The final comparison and os.replace are not a portable compare-and-swap.
    """
    source = Path(source)
    target = Path(os.path.abspath(target))
    if pdf_destination_identity(target, protected_root=protected_root) != expected or not still_valid():
        raise OSError("Export destination or preview changed; please retry.")
    source_info = source.stat()
    if not stat.S_ISREG(source_info.st_mode):
        raise OSError("Preview source is not a regular file.")
    if expected.file_identity is not None and expected.file_identity[:2] == (source_info.st_dev, source_info.st_ino):
        raise OSError("Cannot overwrite the preview source.")
    fd, name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=expected.resolved_path.parent)
    staged = Path(name)
    try:
        with os.fdopen(fd, "wb") as output:
            with source.open("rb") as input_file:
                if _identity(os.fstat(input_file.fileno())) != _identity(source_info):
                    raise OSError("Preview source changed before copying.")
                shutil.copyfileobj(input_file, output)
                if _identity(os.fstat(input_file.fileno())) != _identity(source_info):
                    raise OSError("Preview source changed while copying.")
            output.flush()
            if os.fstat(output.fileno()).st_size != source_info.st_size:
                raise OSError("Incomplete PDF copy.")
            shutil.copystat(source, staged)
            os.fsync(output.fileno())
        if (pdf_destination_identity(target, protected_root=protected_root) != expected
                or _identity(source.stat()) != _identity(source_info) or not still_valid()):
            raise OSError("Export destination or preview changed during copying; please retry.")
        os.replace(staged, expected.resolved_path)
        if os.name != "nt":
            try:
                directory = os.open(expected.resolved_path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
            except OSError as error:
                raise ExportCommittedError(f"PDF was exported, but directory synchronisation failed: {error}") from error
    finally:
        try:
            staged.unlink(missing_ok=True)
        except OSError:
            pass
