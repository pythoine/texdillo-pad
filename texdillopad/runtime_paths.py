"""Runtime path discovery for portable and packaged Texdillo Pad builds."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from texdillopad import APP_ID, ORGANIZATION_NAME


def _program_root() -> Path:
    frozen_root = getattr(sys, "_MEIPASS", None)
    return Path(frozen_root).resolve() if frozen_root else Path(__file__).resolve().parent


def _config_base() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    raw = os.environ.get("XDG_CONFIG_HOME", "").strip()
    return Path(raw).expanduser() if raw and Path(raw).expanduser().is_absolute() else Path.home() / ".config"


def _config_root() -> Path:
    base = _config_base()
    if sys.platform == "win32":
        return base / ORGANIZATION_NAME / "TexdilloPad"
    return base / ORGANIZATION_NAME / APP_ID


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
        package_root / "README.md",
        package_root.parent / "README.md",
        package_root / "docs" / "README.md",
        executable.parent / "README.md",
        executable.parent.parent / "share" / "doc" / APP_ID / "README.md",
        Path(sys.prefix).resolve() / "share" / "doc" / APP_ID / "README.md",
    ]
    if os.name != "nt":
        candidates.append(Path("/usr/share/doc") / APP_ID / "README.md")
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
            config_path=config_root / f"{APP_ID}.json",
            legacy_config_path=_legacy_config_path(),
            icon_path=package_root / "assets" / "icons" / "texdillopad.png",
        )
