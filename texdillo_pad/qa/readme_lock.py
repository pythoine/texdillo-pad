"""Locked public README verification for Texdillo Pad releases."""
from __future__ import annotations

import hashlib
import re

LOCKED_NORMALIZED_SHA256 = "cf9b240f7f5c6cea3dab54fe428b2a12fb5d2cca0dd7b1b659893a183bab451a"
_VERSION_RE = re.compile(r"Current release: \*\*\d+\.\d+\.\d+\*\*")


def normalize_public_readme(text: str) -> str:
    normalized, count = _VERSION_RE.subn("Current release: **<VERSION>**", text)
    if count != 1:
        raise ValueError(f"public README must contain exactly one authorised current-release version occurrence, found {count}")
    return normalized


def verify_public_readme(text: str) -> list[str]:
    try:
        normalized = normalize_public_readme(text)
    except ValueError as error:
        return [str(error)]
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    if digest != LOCKED_NORMALIZED_SHA256:
        return ["root public README differs from the locked public README authority beyond the authorised version occurrence"]
    return []
