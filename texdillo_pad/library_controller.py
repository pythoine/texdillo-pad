"""Command Library operations over the originating editor window and its existing preference store."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from PyQt6.QtWidgets import QDialog, QFileDialog, QMessageBox, QInputDialog
from texdillo_pad.command_io import COMMAND_COLLECTION_FILTER, MAX_COMMAND_COLLECTION_SIZE, CommandCollectionError, parse_command_collection, plan_command_import, serialize_command_collection, check_json_nesting, unique_object, reject_constant
from texdillo_pad.latex_commands import BUILTIN_COMMANDS, COMMAND_BY_KEY, MAX_CUSTOM_COMMANDS, CommandSpec, render_template, utf8_size
from texdillo_pad.utf16_positions import python_index_to_utf16
from texdillo_pad.dialog_helpers import app_dialog_title, confirm_message, show_message
from texdillo_pad.preferences import PreferenceStoreError
from texdillo_pad.library_records import usable_specs, invalid_records, spec_from_record, record_from_spec, committed_collection, projected_records, projected_favourites
from texdillo_pad.library_widgets import CustomCommandDialog, CommandLibraryDialog


def _restore_command_library_preferences(self) -> None:
    restored = usable_specs(self.preferences.get("custom_commands", []))
    self.custom_commands = restored
    available = set(COMMAND_BY_KEY) | {spec.key for spec in restored}
    favourites = self.preferences.get("favourite_commands", [])
    self.favourite_commands = {
        value for value in favourites
        if isinstance(value, str) and value in available
    }


def command_specs(self) -> list[CommandSpec]:
    return sorted(
        [*BUILTIN_COMMANDS, *self.custom_commands],
        key=lambda spec: (spec.label.casefold(), spec.category.casefold(), spec.key.casefold()),
    )


def command_spec_for_key(self, key: str | None) -> CommandSpec | None:
    if not key:
        return None
    builtin = COMMAND_BY_KEY.get(key)
    if builtin is not None:
        return builtin
    return next((spec for spec in self.custom_commands if spec.key == key), None)


def insert_library_command(self, key: str) -> bool:
    spec = self.command_spec_for_key(key)
    if spec is None:
        return False
    language = self.current_source_language()
    if language not in spec.languages:
        show_message(
            self,
            QMessageBox.Icon.Information,
            "Command Not Available",
            f"{spec.label} is not available for this source type.",
        )
        return False
    cursor = self.editor.textCursor()
    selection = cursor.selectedText().replace("\u2029", "\n")
    start = cursor.selectionStart()
    try:
        rendered, caret_python = render_template(spec, selection, remaining_bytes=utf8_size(self.editor.toPlainText()) - utf8_size(selection))
    except ValueError as error:
        show_message(self, QMessageBox.Icon.Warning, "Invalid Custom Command", str(error))
        return False
    caret_utf16 = python_index_to_utf16(rendered, caret_python)
    cursor.beginEditBlock()
    cursor.insertText(rendered)
    cursor.setPosition(start + caret_utf16)
    cursor.endEditBlock()
    self.editor.setTextCursor(cursor)
    self.editor.setFocus()
    self.statusBar().showMessage(f"Inserted {spec.label}.", 2500)
    return True


def apply_committed_library(self, latest) -> None:
    latest_custom = [dict(value) for value in latest.get("custom_commands", [])]
    latest_favourites = list(latest.get("favourite_commands", []))
    self.preferences["custom_commands"] = latest_custom
    self.preferences["favourite_commands"] = latest_favourites
    self._preference_baseline["custom_commands"] = [dict(value) for value in latest_custom]
    self._preference_baseline["favourite_commands"] = list(latest_favourites)
    self._restore_command_library_preferences()


def _sync_command_preferences_from_store(self) -> bool:
    """Refresh only shared Command Library state before mutating it."""
    try:
        latest = self.preference_store.committed_snapshot()
    except PreferenceStoreError as error:
        show_message(self, QMessageBox.Icon.Warning, "Command Library Not Refreshed", str(error))
        return False
    apply_committed_library(self, latest)
    return True


def review_invalid_commands(self) -> None:
    if not self._sync_command_preferences_from_store():
        return
    baseline = list(self._preference_baseline["custom_commands"])
    favourites_baseline = list(self._preference_baseline["favourite_commands"])
    records = invalid_records(baseline)
    if not records:
        self._refresh_command_library_views()
        return
    # ASCII JSON makes even lone surrogates safe to present in Qt.
    labels = [f"{index + 1}. {json.dumps(record.get('key'), ensure_ascii=True)} — {reason}"
              for index, (record, reason) in enumerate(records)]
    choice, accepted = QInputDialog.getItem(self, app_dialog_title("Review Invalid Commands"),
                                           "Select a preserved record:", labels, 0, False)
    if not accepted:
        return
    original, reason = records[labels.index(choice)]
    action = QMessageBox(self)
    action.setWindowTitle(app_dialog_title("Recover Custom Command"))
    action.setText(f"{reason}\nRepair the original JSON record or explicitly remove it.")
    repair = action.addButton("Repair…", QMessageBox.ButtonRole.AcceptRole)
    remove = action.addButton("Remove…", QMessageBox.ButtonRole.DestructiveRole)
    action.addButton(QMessageBox.StandardButton.Cancel)
    action.exec()
    replacement = None
    if action.clickedButton() is repair:
        text, ok = QInputDialog.getMultiLineText(self, app_dialog_title("Repair Custom Command"),
                "Correct the JSON fields (the identifier must remain unchanged):",
                json.dumps(original, indent=2, ensure_ascii=True))
        if not ok:
            return
        try:
            if len(text.encode("utf-8")) > MAX_COMMAND_COLLECTION_SIZE:
                raise ValueError("Recovery record too large.")
            check_json_nesting(text)
            value = json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)
            spec = spec_from_record(value)
            if spec.key != original["key"]:
                raise ValueError("Identifier must remain unchanged.")
            replacement = record_from_spec(spec)
        except (ValueError, RecursionError) as error:
            show_message(self, QMessageBox.Icon.Warning, "Invalid Custom Command", str(error))
            return
    elif action.clickedButton() is remove:
        if not confirm_message(self, "Remove Invalid Command", "Permanently remove this preserved record?"):
            return
    else:
        return
    current = [record if record["key"] != original["key"] else replacement for record in baseline]
    current = [record for record in current if record is not None]
    try:
        latest = self.preference_store.update({}, custom_baseline=baseline, custom_current=current,
            favourites_baseline=favourites_baseline if replacement is None else None,
            favourites_current=[key for key in favourites_baseline if key != original["key"]] if replacement is None else None)
    except PreferenceStoreError as error:
        show_message(self, QMessageBox.Icon.Warning, "Recovery Not Saved", str(error))
        return
    apply_committed_library(self, latest)
    self._refresh_command_library_views()


def toggle_command_favourite(self, key: str) -> None:
    if not self._sync_command_preferences_from_store():
        return
    if self.command_spec_for_key(key) is None:
        return
    previous = set(self.favourite_commands)
    if key in self.favourite_commands:
        self.favourite_commands.remove(key)
    else:
        self.favourite_commands.add(key)
    if not self._save_preferences():
        self.favourite_commands = previous
    self._refresh_command_library_views()


def add_custom_command(self) -> bool:
    if not self._sync_command_preferences_from_store():
        return False
    if len(self.preferences["custom_commands"]) >= MAX_CUSTOM_COMMANDS:
        show_message(
            self,
            QMessageBox.Icon.Warning,
            "Command Library Full",
            f"Texdillo Pad stores at most {MAX_CUSTOM_COMMANDS} custom commands.",
        )
        return False
    dialog = CustomCommandDialog(self)
    if dialog.exec() != QDialog.DialogCode.Accepted or dialog.result_spec is None:
        return False
    previous = list(self.custom_commands)
    self.custom_commands.append(dialog.result_spec)
    self.custom_commands.sort(key=lambda spec: (spec.label.casefold(), spec.category.casefold(), spec.key.casefold()))
    if not self._save_preferences():
        self.custom_commands = previous
        self._refresh_command_library_views()
        return False
    self._refresh_command_library_views()
    self.statusBar().showMessage(f"Added custom command {dialog.result_spec.label}.", 3000)
    return True


def edit_custom_command(self, key: str) -> bool:
    if not self._sync_command_preferences_from_store():
        return False
    current = self.command_spec_for_key(key)
    if current is None or current.builtin:
        return False
    dialog = CustomCommandDialog(self, current)
    if dialog.exec() != QDialog.DialogCode.Accepted or dialog.result_spec is None:
        return False
    previous = list(self.custom_commands)
    self.custom_commands = [dialog.result_spec if spec.key == key else spec for spec in self.custom_commands]
    self.custom_commands.sort(key=lambda spec: (spec.label.casefold(), spec.category.casefold(), spec.key.casefold()))
    if not self._save_preferences():
        self.custom_commands = previous
        self._refresh_command_library_views()
        return False
    self._refresh_command_library_views()
    self.statusBar().showMessage(f"Updated custom command {dialog.result_spec.label}.", 3000)
    return True


def remove_custom_command(self, key: str) -> bool:
    if not self._sync_command_preferences_from_store():
        return False
    spec = self.command_spec_for_key(key)
    if spec is None or spec.builtin:
        return False
    if not confirm_message(self, "Remove Custom Command", f"Remove '{spec.label}' from the Command Library?"):
        return False
    previous_custom = list(self.custom_commands)
    previous_favourites = set(self.favourite_commands)
    self.custom_commands = [item for item in self.custom_commands if item.key != key]
    self.favourite_commands.discard(key)
    if not self._save_preferences():
        self.custom_commands = previous_custom
        self.favourite_commands = previous_favourites
        self._refresh_command_library_views()
        return False
    self._refresh_command_library_views()
    return True


def _refresh_command_library_views(self) -> None:
    if hasattr(self, "command_library_sidebar"):
        self.command_library_sidebar.refresh()
    if self.command_library_dialog is not None:
        self.command_library_dialog.refresh()


def show_command_library(self) -> None:
    """Show the full floating Command Library management surface."""
    self._sync_command_preferences_from_store()
    if self.command_library_dialog is None:
        dialog = CommandLibraryDialog(self)
        dialog.finished.connect(lambda _result: setattr(self, "command_library_dialog", None))
        self.command_library_dialog = dialog
    self.command_library_dialog.refresh()
    self.command_library_dialog.show()
    self.command_library_dialog.raise_()
    self.command_library_dialog.activateWindow()


def import_commands(self) -> bool:
    selected, _selected_filter = QFileDialog.getOpenFileName(
        self,
        app_dialog_title("Import Commands"),
        "",
        COMMAND_COLLECTION_FILTER,
    )
    if not selected:
        return False
    source = Path(selected).expanduser()
    try:
        if not source.is_file():
            raise OSError("The selected path is not a regular file.")
        if source.stat().st_size > MAX_COMMAND_COLLECTION_SIZE:
            raise OSError("The command collection exceeds the 2 MiB import limit.")
        with source.open("rb") as handle:
            imported_custom, imported_favourites = parse_command_collection(handle.read(MAX_COMMAND_COLLECTION_SIZE + 1))
    except (OSError, CommandCollectionError) as error:
        show_message(self, QMessageBox.Icon.Warning, "Import Commands Failed", str(error))
        return False

    if not self._sync_command_preferences_from_store():
        return False
    mode = "merge"
    if self.preferences["custom_commands"] or self.preferences["favourite_commands"]:
        box = QMessageBox(self)
        box.setWindowTitle(app_dialog_title("Import Commands"))
        box.setIcon(QMessageBox.Icon.Question)
        box.setText("How should the imported custom commands and favourites be applied?")
        box.setInformativeText(
            "Merge keeps the current Library and adds imported entries. "
            "Replace makes the imported collection the complete user-defined Library."
        )
        merge_button = box.addButton("Merge", QMessageBox.ButtonRole.AcceptRole)
        replace_button = box.addButton("Replace", QMessageBox.ButtonRole.DestructiveRole)
        cancel_button = box.addButton(QMessageBox.StandardButton.Cancel)
        box.setDefaultButton(merge_button)
        box.exec()
        clicked = box.clickedButton()
        if clicked is cancel_button:
            return False
        if clicked is replace_button:
            if invalid_records(self.preferences["custom_commands"]) and not confirm_message(
                self, "Replace Invalid Commands", "Replace will discard preserved invalid command records. Continue?"):
                return False
            mode = "replace"

    try:
        new_custom, new_favourites, counts = plan_command_import(
            self.custom_commands,
            self.favourite_commands,
            imported_custom,
            imported_favourites,
            mode=mode,
        )
    except CommandCollectionError as error:
        show_message(self, QMessageBox.Icon.Warning, "Import Commands Failed", str(error))
        return False

    previous_custom = list(self.custom_commands)
    previous_favourites = set(self.favourite_commands)
    self.custom_commands = new_custom
    self.favourite_commands = set(new_favourites)
    if not self._save_preferences(replace_library=(mode == "replace")):
        self.custom_commands = previous_custom
        self.favourite_commands = previous_favourites
        self._refresh_command_library_views()
        return False
    self._refresh_command_library_views()
    if mode == "replace":
        message = (
            f"Replaced the user Command Library with {len(new_custom)} custom command(s) "
            f"and {len(new_favourites)} favourite(s)."
        )
    else:
        message = (
            f"Added {counts['added']} custom command(s); skipped {counts['skipped']} duplicate(s); "
            f"kept {counts['conflicts']} current command(s) for key conflict(s); "
            f"added {counts['favourites_added']} favourite(s)."
        )
    self.statusBar().showMessage(message, 5000)
    return True


def export_commands(self) -> bool:
    selected, _selected_filter = QFileDialog.getSaveFileName(
        self,
        app_dialog_title("Export Commands"),
        "texdillopad-commands.texdillopadcommands",
        COMMAND_COLLECTION_FILTER,
    )
    if not selected:
        return False
    destination = Path(selected).expanduser()
    if not destination.suffix:
        destination = destination.with_suffix(".texdillopadcommands")
    if destination.exists() and not confirm_message(
        self,
        "Replace Command Collection",
        f"Replace the existing file?\n\n{destination}",
    ):
        return False
    try:
        baseline = self._preference_baseline
        commands = baseline["custom_commands"]
        favourites = baseline["favourite_commands"]
        if projected_records(commands, self.custom_commands) != commands or set(projected_favourites(
                favourites, self.favourite_commands, usable_specs(commands))) != set(favourites):
            raise CommandCollectionError("Save or discard pending Library changes before export.")
        collection = committed_collection(self.preference_store.committed_snapshot())
        payload = serialize_command_collection(collection)
    except (ValueError, PreferenceStoreError) as error:
        show_message(self, QMessageBox.Icon.Warning, "Export Commands Failed", str(error))
        return False
    descriptor: int | None = None
    temporary: Path | None = None
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        descriptor, raw_path = tempfile.mkstemp(
            prefix=f".{destination.name}.texdillopad-",
            suffix=".tmp",
            dir=destination.parent,
        )
        temporary = Path(raw_path)
        if hasattr(os, "fchmod"):
            os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            descriptor = None
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
        temporary = None
    except OSError as error:
        show_message(self, QMessageBox.Icon.Critical, "Export Commands Failed", str(error))
        return False
    finally:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass
    self.statusBar().showMessage(
        f"Exported {len(collection['custom_commands'])} custom command(s) and "
        f"{len(collection['favourites'])} favourite(s).",
        4000,
    )
    return True
