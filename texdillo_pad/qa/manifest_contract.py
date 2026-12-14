"""Pythoine Universal source-manifest verification helpers."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path, PurePosixPath

_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


def _valid_relative_posix_path(raw: str) -> bool:
    if not raw or "\\" in raw or raw.startswith("/") or raw.startswith("./"):
        return False
    path = PurePosixPath(raw)
    if path.is_absolute():
        return False
    parts = path.parts
    if not parts or any(part in {"", ".", ".."} for part in parts):
        return False
    return path.as_posix() == raw


def parse_manifest(text: str) -> tuple[dict[str, str], list[str]]:
    entries: dict[str, str] = {}
    errors: list[str] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        if "  " not in line:
            errors.append(f"manifest line {line_number} is malformed")
            continue
        digest, rel = line.split("  ", 1)
        if not _DIGEST_RE.fullmatch(digest):
            errors.append(f"manifest line {line_number} has an invalid SHA-256 digest")
        if not _valid_relative_posix_path(rel):
            errors.append(f"manifest line {line_number} has an invalid source-relative POSIX path: {rel!r}")
            continue
        if rel in entries:
            errors.append(f"manifest path is duplicated: {rel}")
            continue
        entries[rel] = digest
    return entries, errors


def actual_source_hashes(root: Path, manifest_rel: str = "texdillo_pad/SOURCE_MANIFEST.sha256") -> dict[str, str]:
    root = root.resolve()
    actual: dict[str, str] = {}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel == manifest_rel:
            continue
        actual[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return actual


def verify_source_manifest(root: Path, manifest_rel: str = "texdillo_pad/SOURCE_MANIFEST.sha256") -> list[str]:
    root = root.resolve()
    manifest = root / manifest_rel
    if not manifest.is_file():
        return ["source manifest missing"]
    entries, errors = parse_manifest(manifest.read_text(encoding="utf-8"))
    actual = actual_source_hashes(root, manifest_rel)
    missing = sorted(set(actual) - set(entries))
    extra = sorted(set(entries) - set(actual))
    if missing:
        errors.append("source manifest omits shipped files: " + ", ".join(missing))
    if extra:
        errors.append("source manifest lists missing files: " + ", ".join(extra))
    for rel in sorted(set(actual) & set(entries)):
        if entries[rel] != actual[rel]:
            errors.append(f"source manifest hash mismatch: {rel}")
    return errors
