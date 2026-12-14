"""Bounded inspection of reachable generated Full Build bibliography controls.

Only literal top-level AUX records are inspected; this is not a TeX parser
or a sandbox. References use the bibliography process's build-root cwd.
"""
from __future__ import annotations

import os
import re
import stat
from pathlib import Path

MAX_AUX_FILES = 256
MAX_AUX_DEPTH = 32
MAX_AUX_BYTES = 8 * 1024 * 1024
MAX_TOTAL_AUX_BYTES = 32 * 1024 * 1024
MAX_AUX_REFERENCES = 4096
_TOKEN = re.compile(rb"\\[A-Za-z@]+|\\[^\r\n]|%[^\r\n]*|[{}]")
_SPACE = re.compile(rb"(?:[ \t\r\n\f\v]+|%[^\r\n]*)*")
_RECORDS = {b"\\@input", b"\\bibdata", b"\\bibstyle", b"\\citation"}


class BibliographyControlError(OSError):
    """A required control could not safely be inspected."""


def _control_path(root: Path, name: str, *, aux: bool = True) -> Path:
    # Check portable syntax before using native Path semantics.
    if (not name or any(ord(c) < 32 or ord(c) == 127 for c in name)
            or "\\" in name or ":" in name or name.startswith("/")
            or any(part in {"", ".", ".."} for part in name.split("/"))
            or (aux and not name.endswith(".aux"))):
        raise BibliographyControlError(f"Unsafe bibliography control path: {name!r}")
    path = root
    parts = name.split("/")
    for i, part in enumerate(parts):
        path /= part
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            raise BibliographyControlError(f"Symbolic-link bibliography control: {name!r}")
        if i < len(parts) - 1 and not stat.S_ISDIR(mode):
            raise BibliographyControlError(f"Invalid control directory: {name!r}")
        if i == len(parts) - 1 and not stat.S_ISREG(mode):
            raise BibliographyControlError(f"Not a regular bibliography control: {name!r}")
    if not path.resolve(strict=True).is_relative_to(root):
        raise BibliographyControlError(f"Bibliography control outside build directory: {name!r}")
    return path


def _read_control(root: Path, name: str, limit: int, *, aux: bool = True,
                  probe: bool = False) -> bytes:
    path = _control_path(root, name, aux=aux)
    # Refuse special files, even if replaced between the pathname check and open
    # on platforms providing nonblocking/no-follow flags.
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError as exc:
        raise BibliographyControlError(f"Control disappeared during inspection: {name!r}") from exc
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise BibliographyControlError(f"Not a regular bibliography control: {name!r}")
        if not probe and before.st_size > limit:
            raise BibliographyControlError(f"Bibliography control byte limit exceeded: {name!r}")
        data = stream.read(1 if probe else limit + 1)
        after = os.fstat(stream.fileno())
        try:
            current = _control_path(root, name, aux=aux).stat()
        except FileNotFoundError as exc:
            raise BibliographyControlError(f"Control disappeared during inspection: {name!r}") from exc
        def identity(s):
            return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if identity(before) != identity(after) or identity(after) != identity(current):
            raise BibliographyControlError(f"Bibliography control changed during inspection: {name!r}")
        if not probe and len(data) > limit:
            raise BibliographyControlError(f"Bibliography control byte limit exceeded: {name!r}")
        return data


def _records(data: bytes, name: str):
    """Yield literal top-level relevant commands, ignoring comments and groups."""
    depth = pos = 0
    while (match := _TOKEN.search(data, pos)) is not None:
        token = match.group()
        pos = match.end()
        if token.startswith(b"%"):
            continue
        if token == b"{":
            depth += 1
        elif token == b"}":
            depth = max(0, depth - 1)
        elif depth == 0 and token in {b"\\string", b"\\noexpand"}:
            # Quoted control tokens are not executable records.
            next_token = _TOKEN.match(data, _SPACE.match(data, pos).end())
            if next_token is not None:
                pos = next_token.end()
        elif depth == 0 and token in _RECORDS:
            start = _SPACE.match(data, pos).end()
            if start >= len(data) or data[start:start + 1] != b"{":
                raise BibliographyControlError(f"Malformed {token.decode()} record in {name!r}")
            # Relevant records use a literal, non-nested argument. Reject macro
            # paths rather than attempting expansion or alternative lookup.
            end = data.find(b"}", start + 1)
            if end < 0:
                raise BibliographyControlError(f"Unterminated {token.decode()} record in {name!r}")
            value = data[start + 1:end].strip()
            if (b"{" in value or b"\\" in value or b"%" in value
                    or (not value and token != b"\\citation")):
                raise BibliographyControlError(f"Malformed {token.decode()} argument in {name!r}")
            pos = end + 1
            yield token, value


def inspect_bibliography(build_dir: Path, jobname: str) -> tuple[str | None, str | None]:
    root = build_dir.resolve(strict=True)
    if not root.is_dir():
        raise BibliographyControlError("Invalid build directory")
    # A readable BCF retains precedence; Biber validates its own XML content.
    try:
        _read_control(root, f"{jobname}.bcf", 1, aux=False, probe=True)
    except FileNotFoundError:
        pass
    else:
        return "biber", f"{jobname}.bcf"
    primary = f"{jobname}.aux"
    # Iterative DFS: active nodes detect cycles, completed heights enforce depth
    # even when a shared subtree was previously visited by a shorter path.
    stack = [(primary, False, 1)]
    active: set[str] = set()
    heights: dict[str, int] = {}
    edges: dict[str, list[str]] = {}
    total = references = 0
    required_by: str | None = None
    while stack:
        name, exiting, depth = stack.pop()
        if exiting:
            heights[name] = 1 + max((heights[child] for child in edges[name]), default=0)
            active.remove(name)
            continue
        if depth > MAX_AUX_DEPTH:
            raise BibliographyControlError(f"AUX traversal depth limit exceeded at {name!r}")
        if name in active:
            raise BibliographyControlError(f"Cyclic AUX reference: {name!r}")
        if name in heights:
            if depth + heights[name] - 1 > MAX_AUX_DEPTH:
                raise BibliographyControlError(f"AUX traversal depth limit exceeded at {name!r}")
            continue
        if len(edges) >= MAX_AUX_FILES:
            raise BibliographyControlError(f"AUX file-count limit exceeded at {name!r}")
        try:
            data = _read_control(root, name, min(MAX_AUX_BYTES, MAX_TOTAL_AUX_BYTES - total))
        except FileNotFoundError as exc:
            if name == primary and not edges:
                return None, None
            raise BibliographyControlError(f"Referenced AUX file missing: {name!r}") from exc
        except OSError as exc:
            raise BibliographyControlError(f"Cannot inspect {name!r}: {exc}") from exc
        total += len(data)
        children = []
        for command, arg in _records(data, name):
            if command == b"\\bibdata":
                if required_by is None:
                    required_by = name
            elif command == b"\\@input":
                references += 1
                if references > MAX_AUX_REFERENCES:
                    raise BibliographyControlError(f"AUX reference limit exceeded at {name!r}")
                children.append(os.fsdecode(arg))
        edges[name] = children
        active.add(name)
        stack.append((name, True, depth))
        stack.extend((child, False, depth + 1) for child in reversed(children))
    return ("bibtex", required_by) if required_by is not None else (None, None)


def required_bibliography_tool(build_dir: Path, jobname: str) -> str | None:
    """Compatibility interface returning only the selected executable name."""
    return inspect_bibliography(build_dir, jobname)[0]
