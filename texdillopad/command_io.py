"""Portable import/export format for Texdillo Pad custom command collections."""
from __future__ import annotations

import json
from typing import Any, Iterable

from texdillopad.latex_commands import (
    COMMAND_BY_KEY,
    MAX_CUSTOM_COMMANDS,
    CommandSpec,
    validate_custom_command,
)

COMMAND_COLLECTION_FORMAT = "texdillopad-command-collection"
LEGACY_COMMAND_COLLECTION_FORMAT = "texypad-command-collection"
COMMAND_COLLECTION_VERSION = 1
COMMAND_COLLECTION_FILTER = "Texdillo Pad Command Collections (*.texdillopadcommands *.texypadcommands);;JSON Files (*.json);;All Files (*)"
MAX_COMMAND_COLLECTION_SIZE = 2 * 1024 * 1024
MAX_FAVOURITES = 500


class CommandCollectionError(ValueError):
    """Raised when an imported command collection is malformed or unsupported."""


def _spec_to_dict(spec: CommandSpec) -> dict[str, Any]:
    return {
        "key": spec.key,
        "label": spec.label,
        "category": spec.category,
        "description": spec.description,
        "template": spec.template,
        "languages": list(spec.languages),
    }


def _parse_custom(values: Iterable[Any]) -> list[CommandSpec]:
    parsed: list[CommandSpec] = []
    keys: set[str] = set()
    for value in values:
        if not isinstance(value, dict):
            raise CommandCollectionError("Every custom command must be an object.")
        try:
            spec = validate_custom_command(
                key=value.get("key"),
                label=value.get("label", ""),
                category=value.get("category", "Custom"),
                description=value.get("description", ""),
                template=value.get("template", ""),
                languages=value.get("languages", ("latex",)),
            )
        except (TypeError, ValueError) as error:
            raise CommandCollectionError(f"Invalid custom command: {error}") from error
        if spec.key in keys:
            continue
        keys.add(spec.key)
        parsed.append(spec)
        if len(parsed) > MAX_CUSTOM_COMMANDS:
            raise CommandCollectionError(f"A collection may contain at most {MAX_CUSTOM_COMMANDS} custom commands.")
    return parsed


def _parse_favourites(values: Iterable[Any], custom_keys: set[str]) -> set[str]:
    valid = set(COMMAND_BY_KEY) | custom_keys
    favourites: set[str] = set()
    for value in values:
        if not isinstance(value, str) or len(value) > 160:
            continue
        if value in valid:
            favourites.add(value)
        if len(favourites) > MAX_FAVOURITES:
            raise CommandCollectionError(f"A collection may contain at most {MAX_FAVOURITES} favourites.")
    return favourites


def build_command_collection(custom_commands: Iterable[CommandSpec], favourites: Iterable[str]) -> dict[str, Any]:
    custom = _parse_custom(_spec_to_dict(spec) for spec in custom_commands)
    custom_keys = {spec.key for spec in custom}
    favourite_set = _parse_favourites(favourites, custom_keys)
    return {
        "format": COMMAND_COLLECTION_FORMAT,
        "version": COMMAND_COLLECTION_VERSION,
        "application": "Texdillo Pad",
        "custom_commands": [_spec_to_dict(spec) for spec in custom],
        "favourites": sorted(favourite_set, key=str.casefold),
    }


def parse_command_collection(payload: bytes | str) -> tuple[list[CommandSpec], set[str]]:
    try:
        text = payload.decode("utf-8") if isinstance(payload, bytes) else str(payload)
        data = json.loads(text)
    except (UnicodeError, json.JSONDecodeError, ValueError) as error:
        raise CommandCollectionError("The selected file is not valid UTF-8 JSON.") from error
    if not isinstance(data, dict):
        raise CommandCollectionError("The command collection root must be an object.")
    if data.get("format") not in {COMMAND_COLLECTION_FORMAT, LEGACY_COMMAND_COLLECTION_FORMAT}:
        raise CommandCollectionError("This is not a Texdillo Pad command collection.")
    if data.get("version") != COMMAND_COLLECTION_VERSION:
        raise CommandCollectionError("This Texdillo Pad command collection version is not supported.")
    custom_values = data.get("custom_commands", [])
    favourite_values = data.get("favourites", [])
    if not isinstance(custom_values, list) or not isinstance(favourite_values, list):
        raise CommandCollectionError("The custom_commands and favourites fields must be lists.")
    custom = _parse_custom(custom_values)
    favourites = _parse_favourites(favourite_values, {spec.key for spec in custom})
    return custom, favourites


def plan_command_import(
    current_custom: Iterable[CommandSpec],
    current_favourites: Iterable[str],
    imported_custom: Iterable[CommandSpec],
    imported_favourites: Iterable[str],
    *,
    mode: str,
) -> tuple[list[CommandSpec], set[str], dict[str, int]]:
    """Build an all-or-nothing Command Library import plan.

    Merge keeps existing commands when an imported command uses the same canonical
    key; identical entries count as duplicates and differing entries count as
    conflicts. Replace validates the imported collection before replacing state.
    """
    if mode not in {"merge", "replace"}:
        raise CommandCollectionError("Unsupported import mode.")

    current_list = list(current_custom)
    imported_list = list(imported_custom)
    current_favourites_set = {value for value in current_favourites if isinstance(value, str)}
    imported_favourites_set = {value for value in imported_favourites if isinstance(value, str)}

    if mode == "replace":
        if len(imported_list) > MAX_CUSTOM_COMMANDS:
            raise CommandCollectionError(
                f"Import would exceed the maximum of {MAX_CUSTOM_COMMANDS} custom commands. No commands were imported."
            )
        available = set(COMMAND_BY_KEY) | {spec.key for spec in imported_list}
        favourites = {key for key in imported_favourites_set if key in available}
        return (
            sorted(imported_list, key=lambda spec: (spec.category.casefold(), spec.label.casefold(), spec.key.casefold())),
            favourites,
            {
                "added": len(imported_list),
                "skipped": 0,
                "conflicts": 0,
                "favourites_added": len(favourites),
            },
        )

    merged = {spec.key: spec for spec in current_list}
    added = 0
    skipped = 0
    conflicts = 0
    for spec in imported_list:
        existing = merged.get(spec.key)
        if existing is None:
            merged[spec.key] = spec
            added += 1
        elif existing == spec:
            skipped += 1
        else:
            conflicts += 1

    if len(merged) > MAX_CUSTOM_COMMANDS:
        raise CommandCollectionError(
            f"Import would exceed the maximum of {MAX_CUSTOM_COMMANDS} custom commands. No commands were imported."
        )

    available = set(COMMAND_BY_KEY) | set(merged)
    favourites = {
        key for key in (current_favourites_set | imported_favourites_set)
        if key in available
    }
    favourites_added = len(favourites - current_favourites_set)
    commands = sorted(
        merged.values(),
        key=lambda spec: (spec.category.casefold(), spec.label.casefold(), spec.key.casefold()),
    )
    return commands, favourites, {
        "added": added,
        "skipped": skipped,
        "conflicts": conflicts,
        "favourites_added": favourites_added,
    }
