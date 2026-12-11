"""Locked public README verification for Texdillo Pad releases."""
from __future__ import annotations

import hashlib
import re

LOCKED_NORMALIZED_SHA256 = "111101d300e134515dd3b65ae77515999ef618871e3f4461c3e7f4055044aa46"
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
        return ["root public README differs from the locked 0.1.8 authority beyond the authorised version occurrence"]
    return []
