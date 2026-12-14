"""Bounded final-pass log assessment, independent of Qt and retained console tail."""
from __future__ import annotations

import os
import re
import stat
from pathlib import Path

MAX_FINAL_LOG_BYTES = 32 * 1024 * 1024
UNRESOLVED = "unresolved"
INCOMPLETE = "incomplete"
CLEAR = "clear"
_WARNING = re.compile(r"(?m)^(?:LaTeX Warning:|Package biblatex Warning:)[^\r\n]*(?:\r?\n(?!\s*\r?$|LaTeX Warning:|Package \S+ Warning:|!|\*\*\*)[^\r\n]*){0,8}", re.IGNORECASE)
_KIND = re.compile(r"\b(?:citations?|references?)\b", re.IGNORECASE)
_UNRESOLVED = re.compile(r"\b(?:undefined|unresolved)\b", re.IGNORECASE)


def log_identity(path: Path) -> tuple | None:
    try:
        s = path.lstat()
        if stat.S_ISREG(s.st_mode):
            return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    except OSError:
        pass
    return None


def assess_final_log(path: Path, previous: tuple | None = None) -> str:
    """Assess a newly generated final log, never earlier-pass console output."""
    before = log_identity(path)
    if before is None or before == previous or before[2] > MAX_FINAL_LOG_BYTES:
        return INCOMPLETE
    try:
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            s = os.fstat(stream.fileno())
            if not stat.S_ISREG(s.st_mode) or (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) != before:
                return INCOMPLETE
            data = stream.read(MAX_FINAL_LOG_BYTES + 1)
        if len(data) > MAX_FINAL_LOG_BYTES or log_identity(path) != before:
            return INCOMPLETE
    except OSError:
        return INCOMPLETE
    if not data:
        return INCOMPLETE
    text = data.decode("latin-1")  # ASCII warning tokens survive legacy log encodings.
    for match in _WARNING.finditer(text):
        message = match.group()
        # TeX wraps long lines, sometimes inside words. Check both forms.
        for joined in (" ".join(message.splitlines()), "".join(message.splitlines())):
            if _KIND.search(joined) and _UNRESOLVED.search(joined):
                return UNRESOLVED
    # A missing normal TeX completion footer cannot establish a clean final pass.
    if not re.search(r"(?m)^Output written on ", text):
        return INCOMPLETE
    return CLEAR


def successful_build_label(assessment: str) -> str:
    return {UNRESOLVED: "Build OK — unresolved references", INCOMPLETE: "Build OK — check Diagnostics"}.get(assessment, "Build OK")
