"""Portable import/export format for Texdillo Pad custom command collections."""
from __future__ import annotations

import json
from typing import Any, Iterable

from texdillo_pad.latex_commands import (
    COMMAND_BY_KEY,
    MAX_CUSTOM_COMMANDS,
    CommandSpec,
    validate_custom_command,
    validate_unicode_text,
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
            if not isinstance(value.get("key"), str):
                raise ValueError("Custom command identifier must be a string.")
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
            raise CommandCollectionError(f"Duplicate custom command identifier: {spec.key}")
        keys.add(spec.key)
        parsed.append(spec)
        if len(parsed) > MAX_CUSTOM_COMMANDS:
            raise CommandCollectionError(f"A collection may contain at most {MAX_CUSTOM_COMMANDS} custom commands.")
    return parsed


def _parse_favourites(values: Iterable[Any], custom_keys: set[str]) -> set[str]:
    valid = set(COMMAND_BY_KEY) | custom_keys
    favourites: set[str] = set()
    for index, value in enumerate(values, 1):
        if index > MAX_FAVOURITES:
            raise CommandCollectionError("Too many favourite records.")
        try:
            validate_unicode_text(value, "Favourite identifier")
            if not value or len(value) > 160:
                raise ValueError("Invalid favourite identifier.")
        except ValueError as error:
            raise CommandCollectionError(str(error)) from error
        if value in valid:
            favourites.add(value)
        if len(favourites) > MAX_FAVOURITES:
            raise CommandCollectionError(f"A collection may contain at most {MAX_FAVOURITES} favourites.")
    return favourites


def build_command_collection(custom_commands: Iterable[CommandSpec], favourites: Iterable[str]) -> dict[str, Any]:
    custom = sorted(
        _parse_custom(_spec_to_dict(spec) for spec in custom_commands),
        key=lambda spec: (spec.label.casefold(), spec.category.casefold(), spec.key.casefold()),
    )
    custom_keys = {spec.key for spec in custom}
    favourite_set = _parse_favourites(favourites, custom_keys)
    return {
        "format": COMMAND_COLLECTION_FORMAT,
        "version": COMMAND_COLLECTION_VERSION,
        "application": "Texdillo Pad",
        "custom_commands": [_spec_to_dict(spec) for spec in custom],
        "favourites": sorted(favourite_set, key=str.casefold),
    }


def check_json_nesting(text: str, limit: int = 32) -> None:
    depth = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            depth += 1
            if depth > limit:
                raise ValueError("JSON nesting limit exceeded.")
        elif char in "]}":
            depth -= 1


def reject_constant(value: str):
    raise ValueError(f"Invalid JSON constant: {value}")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field.")
        result[key] = value
    return result


def parse_command_collection(payload: bytes | str) -> tuple[list[CommandSpec], set[str]]:
    try:
        if not isinstance(payload, (bytes, str)):
            raise ValueError("Collection must be UTF-8 JSON text.")
        if len(payload) > MAX_COMMAND_COLLECTION_SIZE:
            raise ValueError("Collection exceeds 2 MiB.")
        text = payload.decode("utf-8") if isinstance(payload, bytes) else payload
        if len(text.encode("utf-8")) > MAX_COMMAND_COLLECTION_SIZE:
            raise ValueError("Collection exceeds 2 MiB.")
        check_json_nesting(text)
        data = json.loads(text, parse_constant=reject_constant, object_pairs_hook=unique_object)
    except (UnicodeError, ValueError, RecursionError) as error:
        raise CommandCollectionError("The selected file is not valid UTF-8 JSON.") from error
    if not isinstance(data, dict):
        raise CommandCollectionError("The command collection root must be an object.")
    if not isinstance(data.get("format"), str) or data.get("format") not in {COMMAND_COLLECTION_FORMAT, LEGACY_COMMAND_COLLECTION_FORMAT}:
        raise CommandCollectionError("This is not a Texdillo Pad command collection.")
    if type(data.get("version")) is not int or data.get("version") != COMMAND_COLLECTION_VERSION:
        raise CommandCollectionError("This Texdillo Pad command collection version is not supported.")
    if "application" in data:
        try:
            validate_unicode_text(data["application"], "Application")
        except ValueError as error:
            raise CommandCollectionError(str(error)) from error
    custom_values = data.get("custom_commands", [])
    favourite_values = data.get("favourites", [])
    if not isinstance(custom_values, list) or not isinstance(favourite_values, list):
        raise CommandCollectionError("The custom_commands and favourites fields must be lists.")
    if len(custom_values) > MAX_CUSTOM_COMMANDS or len(favourite_values) > MAX_FAVOURITES:
        raise CommandCollectionError("Collection exceeds record limits.")
    custom = _parse_custom(custom_values)
    favourites = _parse_favourites(favourite_values, {spec.key for spec in custom})
    return custom, favourites


def serialize_command_collection(collection: dict[str, Any]) -> bytes:
    try:
        payload = (json.dumps(collection, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
        parse_command_collection(payload)
        return payload
    except (UnicodeError, ValueError, TypeError, RecursionError) as error:
        raise CommandCollectionError(f"Cannot serialize command collection: {error}") from error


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
            sorted(imported_list, key=lambda spec: (spec.label.casefold(), spec.category.casefold(), spec.key.casefold())),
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
        key=lambda spec: (spec.label.casefold(), spec.category.casefold(), spec.key.casefold()),
    )
    return commands, favourites, {
        "added": added,
        "skipped": skipped,
        "conflicts": conflicts,
        "favourites_added": favourites_added,
    }
