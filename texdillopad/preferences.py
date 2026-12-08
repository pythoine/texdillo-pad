"""Shared, merge-safe preference persistence for Texdillo Pad."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any

from texdillopad.latex_commands import MAX_CUSTOM_COMMANDS

MAX_CONFIG_SIZE = 4 * 1024 * 1024
MAX_FAVOURITES = 500

DEFAULT_PREFERENCES: dict[str, Any] = {
    "view_mode": "split",
    "live_preview": True,
    "engine": "pdflatex",
    "live_delay_ms": 850,
    "line_numbers": True,
    "word_wrap": False,
    "continuous_preview": True,
    "show_outline": False,
    "show_diagnostics": False,
    "source_theme": "system",
    "toolbar_mode": "ribbon",
    "splitter_sizes": [520, 520],
    "command_library_sidebar_position": "disabled",
    "favourite_commands": [],
    "custom_commands": [],
}


class PreferenceStoreError(RuntimeError):
    """Raised when preferences cannot be persisted safely."""


class PreferenceLimitError(PreferenceStoreError):
    """Raised when a merge would exceed a configured collection limit."""


def _copy_defaults() -> dict[str, Any]:
    # JSON round-trip is a compact deep copy for this deliberately JSON-only state.
    return json.loads(json.dumps(DEFAULT_PREFERENCES))


def normalise_preferences(raw: object) -> dict[str, Any]:
    """Return validated Texdillo Pad preferences without trusting arbitrary JSON."""
    result = _copy_defaults()
    if not isinstance(raw, dict):
        return result

    if raw.get("view_mode") in {"source", "split", "preview"}:
        result["view_mode"] = raw["view_mode"]
    if raw.get("engine") in {"pdflatex", "xelatex", "lualatex"}:
        result["engine"] = raw["engine"]
    if raw.get("source_theme") in {"system", "dark", "light"}:
        result["source_theme"] = raw["source_theme"]
    if raw.get("toolbar_mode") in {"ribbon", "appmenu"}:
        result["toolbar_mode"] = raw["toolbar_mode"]

    for key in (
        "live_preview",
        "line_numbers",
        "word_wrap",
        "continuous_preview",
        "show_outline",
        "show_diagnostics",
    ):
        if isinstance(raw.get(key), bool):
            result[key] = raw[key]

    delay = raw.get("live_delay_ms")
    if isinstance(delay, int):
        result["live_delay_ms"] = max(350, min(5000, delay))

    sizes = raw.get("splitter_sizes")
    if isinstance(sizes, list) and len(sizes) == 2 and all(isinstance(value, int) and value >= 0 for value in sizes):
        result["splitter_sizes"] = list(sizes)

    position = raw.get("command_library_sidebar_position")
    if position in {"disabled", "left", "right"}:
        result["command_library_sidebar_position"] = position

    favourites = raw.get("favourite_commands")
    if isinstance(favourites, list):
        result["favourite_commands"] = [value for value in favourites if isinstance(value, str)][:MAX_FAVOURITES]

    custom = raw.get("custom_commands")
    if isinstance(custom, list):
        valid_objects = [value for value in custom if isinstance(value, dict) and isinstance(value.get("key"), str)]
        result["custom_commands"] = valid_objects[:MAX_CUSTOM_COMMANDS]

    return result


def _command_map(values: object) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not isinstance(values, list):
        return result
    for value in values:
        if not isinstance(value, dict):
            continue
        key = value.get("key")
        if not isinstance(key, str) or not key:
            continue
        result[key] = json.loads(json.dumps(value))
    return result


class PreferenceStore:
    """Thread-safe process-shared preference authority backed by one JSON file."""

    def __init__(self, config_path: Path, legacy_path: Path | None = None) -> None:
        self.config_path = Path(config_path)
        self.legacy_path = Path(legacy_path) if legacy_path is not None else None
        self._lock = threading.RLock()

    def _source_path(self) -> Path:
        if self.config_path.is_file():
            return self.config_path
        if self.legacy_path is not None and self.legacy_path.is_file():
            return self.legacy_path
        return self.config_path

    def _read_unlocked(self) -> dict[str, Any]:
        path = self._source_path()
        try:
            if not path.is_file() or path.stat().st_size > MAX_CONFIG_SIZE:
                return _copy_defaults()
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError):
            return _copy_defaults()
        return normalise_preferences(raw)

    def load(self) -> dict[str, Any]:
        with self._lock:
            return self._read_unlocked()

    def update(
        self,
        changes: dict[str, Any],
        *,
        custom_baseline: list[dict[str, Any]] | None = None,
        custom_current: list[dict[str, Any]] | None = None,
        favourites_baseline: list[str] | None = None,
        favourites_current: list[str] | None = None,
    ) -> dict[str, Any]:
        """Merge one window's changed fields into the latest persisted state.

        Custom commands and favourites use baseline/current deltas, so entries created
        by another window after this window opened are preserved rather than replaced
        by a stale snapshot.
        """
        with self._lock:
            latest = self._read_unlocked()
            for key, value in changes.items():
                if key in DEFAULT_PREFERENCES and key not in {"custom_commands", "favourite_commands"}:
                    latest[key] = json.loads(json.dumps(value))

            if custom_baseline is not None and custom_current is not None:
                baseline_map = _command_map(custom_baseline)
                local_map = _command_map(custom_current)
                latest_map = _command_map(latest.get("custom_commands", []))

                removed_keys = set(baseline_map) - set(local_map)
                changed_keys = {
                    key for key, value in local_map.items()
                    if key not in baseline_map or baseline_map[key] != value
                }
                for key in removed_keys:
                    latest_map.pop(key, None)
                for key in changed_keys:
                    latest_map[key] = local_map[key]

                if len(latest_map) > MAX_CUSTOM_COMMANDS:
                    raise PreferenceLimitError(
                        f"Saving these changes would exceed the {MAX_CUSTOM_COMMANDS}-command preference limit."
                    )
                latest["custom_commands"] = sorted(
                    latest_map.values(),
                    key=lambda value: (
                        str(value.get("category", "")).casefold(),
                        str(value.get("label", "")).casefold(),
                        str(value.get("key", "")).casefold(),
                    ),
                )

            if favourites_baseline is not None and favourites_current is not None:
                baseline_set = {value for value in favourites_baseline if isinstance(value, str)}
                local_set = {value for value in favourites_current if isinstance(value, str)}
                latest_set = {
                    value for value in latest.get("favourite_commands", [])
                    if isinstance(value, str)
                }
                latest_set.difference_update(baseline_set - local_set)
                latest_set.update(local_set - baseline_set)
                if len(latest_set) > MAX_FAVOURITES:
                    raise PreferenceLimitError(
                        f"Saving these changes would exceed the {MAX_FAVOURITES}-favourite preference limit."
                    )
                latest["favourite_commands"] = sorted(latest_set, key=str.casefold)

            latest = normalise_preferences(latest)
            try:
                self.config_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                temporary = self.config_path.with_suffix(self.config_path.suffix + ".tmp")
                temporary.write_text(json.dumps(latest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                os.replace(temporary, self.config_path)
            except OSError as error:
                raise PreferenceStoreError(str(error)) from error
            return latest


_STORE_REGISTRY: dict[tuple[str, str], PreferenceStore] = {}
_STORE_REGISTRY_LOCK = threading.RLock()


def get_preference_store(config_path: Path, legacy_path: Path | None = None) -> PreferenceStore:
    """Return one PreferenceStore instance per canonical config path in this process."""
    canonical = str(Path(config_path).expanduser().resolve(strict=False))
    legacy = str(Path(legacy_path).expanduser().resolve(strict=False)) if legacy_path is not None else ""
    key = (canonical, legacy)
    with _STORE_REGISTRY_LOCK:
        store = _STORE_REGISTRY.get(key)
        if store is None:
            store = PreferenceStore(Path(canonical), Path(legacy) if legacy else None)
            _STORE_REGISTRY[key] = store
        return store
