"""Runtime path discovery for portable and packaged Texdillo Pad builds."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from texdillo_pad import ORGANIZATION_NAME, PYTHON_PACKAGE, RUNTIME_ID


def _resource_root(module_file: Path | str | None = None, frozen_root: Path | str | None = None) -> Path:
    """Return the application package root for Portable and frozen layouts.

    PyInstaller preserves package data beneath the package directory in generic
    builds (for example ``_MEIPASS/texdillo_pad/assets``).  Prefer the directory
    that actually contains this module, then support package-preserving and
    legacy flattened frozen layouts as compatibility fallbacks.
    """
    module_dir = Path(module_file or __file__).resolve().parent
    candidates: list[Path] = [module_dir]

    raw_frozen = frozen_root if frozen_root is not None else getattr(sys, "_MEIPASS", None)
    if raw_frozen:
        frozen = Path(raw_frozen).resolve()
        candidates.extend((frozen / PYTHON_PACKAGE, frozen))

    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        if (candidate / "assets").is_dir():
            return candidate

    # Keep source/import semantics deterministic even if assets are missing;
    # callers can then report or fall back for the individual resource.
    return module_dir


def _program_root() -> Path:
    return _resource_root()


def command_icon_path(package_root: Path, variant: str, icon_key: str) -> Path:
    """Return one packaged command-icon path from the canonical package root."""
    if variant not in {"light", "dark"}:
        raise ValueError(f"unsupported command icon variant: {variant}")
    return Path(package_root) / "assets" / "icons" / "commands" / variant / f"{icon_key}.png"


def _config_base() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    raw = os.environ.get("XDG_CONFIG_HOME", "").strip()
    return Path(raw).expanduser() if raw and Path(raw).expanduser().is_absolute() else Path.home() / ".config"


def _config_root() -> Path:
    base = _config_base()
    if sys.platform == "win32":
        return base / ORGANIZATION_NAME / "TexdilloPad"
    return base / ORGANIZATION_NAME / RUNTIME_ID


def _legacy_config_path() -> Path:
    base = _config_base()
    if sys.platform == "win32":
        return base / ORGANIZATION_NAME / "Texypad" / "texypad.json"
    return base / ORGANIZATION_NAME / "texypad" / "texypad.json"


def documentation_candidates(package_root: Path | None = None, executable: Path | None = None) -> tuple[Path, ...]:
    """Return packaging-independent documentation locations in priority order."""
    package_root = Path(package_root or _program_root()).resolve()
    executable = Path(executable or sys.executable).resolve()
    candidates = [
        # F1 documentation is the public source-root README, never the
        # package-internal developer README.
        package_root.parent / "README.md",
        executable.parent / "README.md",
        executable.parent.parent / "share" / "doc" / RUNTIME_ID / "README.md",
        Path(sys.prefix).resolve() / "share" / "doc" / RUNTIME_ID / "README.md",
    ]
    if os.name != "nt":
        candidates.append(Path("/usr/share/doc") / RUNTIME_ID / "README.md")
    unique: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate)
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return tuple(unique)


def find_documentation(package_root: Path | None = None, executable: Path | None = None) -> Path | None:
    for candidate in documentation_candidates(package_root, executable):
        if candidate.is_file():
            return candidate
    return None


@dataclass(frozen=True, slots=True)
class RuntimePaths:
    package_root: Path
    config_root: Path
    config_path: Path
    legacy_config_path: Path
    icon_path: Path

    def documentation_path(self) -> Path | None:
        return find_documentation(self.package_root)

    @classmethod
    def detect(cls) -> "RuntimePaths":
        package_root = _program_root()
        config_root = _config_root()
        return cls(
            package_root=package_root,
            config_root=config_root,
            config_path=config_root / f"{RUNTIME_ID}.json",
            legacy_config_path=_legacy_config_path(),
            icon_path=package_root / "assets" / "icons" / "texdillopad.png",
        )
