"""Derive usable Library records without dropping the persisted originals."""
from __future__ import annotations
from texdillo_pad.latex_commands import COMMAND_BY_KEY, validate_custom_command
from texdillo_pad.command_io import build_command_collection, CommandCollectionError


def spec_from_record(record, *, allow_legacy_markers=False):
    if not isinstance(record, dict) or not isinstance(record.get("key"), str):
        raise ValueError("Custom command requires a string identifier.")
    return validate_custom_command(key=record["key"], label=record.get("label", ""),
        category=record.get("category", "Custom"), description=record.get("description", ""),
        template=record.get("template", ""), languages=record.get("languages", ("latex",)),
        allow_legacy_markers=allow_legacy_markers)


def record_from_spec(spec):
    return dict(key=spec.key, label=spec.label, category=spec.category,
                description=spec.description, template=spec.template, languages=list(spec.languages))


def invalid_records(records):
    result = []
    for record in records:
        try:
            spec_from_record(record)
        except ValueError as error:
            result.append((record, str(error)))
    return result


def usable_specs(records):
    result = {}
    for record in records:
        try:
            spec = spec_from_record(record, allow_legacy_markers=True)
        except ValueError:
            continue
        result.setdefault(spec.key, spec)
    return list(result.values())


def projected_records(baseline, current, *, replace=False):
    """Preserve inaccessible and unchanged raw records; delete only usable removed keys."""
    pending = {spec.key: spec for spec in current}
    result = []
    for record in baseline:
        try:
            old = spec_from_record(record, allow_legacy_markers=True)
        except ValueError:
            if not replace:
                if isinstance(record, dict) and record.get("key") in pending:
                    raise ValueError("Command identifier conflicts with a recovery record.")
                result.append(record)
            continue
        new = pending.pop(old.key, None)
        if new is not None:
            result.append(record if old == new else record_from_spec(new))
    result.extend(record_from_spec(spec) for spec in pending.values())
    return result


def projected_favourites(baseline, current, old_specs, *, replace=False):
    known = set(COMMAND_BY_KEY) | {spec.key for spec in old_specs}
    preserved = set() if replace else {key for key in baseline if key not in known}
    return sorted(preserved | set(current), key=str.casefold)


def committed_collection(snapshot):
    try:
        specs = [spec_from_record(record) for record in snapshot["custom_commands"]]
    except ValueError as error:
        raise CommandCollectionError("Repair or remove invalid stored commands before export.") from error
    return build_command_collection(specs, snapshot["favourite_commands"])
