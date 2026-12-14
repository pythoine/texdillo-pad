"""Document lifecycle operations over the originating editor window; no separate state store."""
from __future__ import annotations

import os
from pathlib import Path
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QFileDialog, QInputDialog, QMessageBox
from texdillo_pad.file_io import FileTooLargeError, UnsupportedFileError, atomic_write_text, backing_file_status, disk_signature, read_source_snapshot, validate_source_path, resolved_save_target, SaveVerificationError, UNSPECIFIED_SIGNATURE, same_renamed_content
from texdillo_pad.dialog_helpers import app_dialog_title, confirm_message, show_message


DEFAULT_DOCUMENT = r"""\documentclass{article}

\title{Untitled Document}
\author{}
\date{\today}

\begin{document}

\maketitle

\section{Introduction}

Start writing here.

\end{document}
"""


def _new_document(self, *, mark_modified: bool = True) -> None:
    self._reset_compile_document()
    self._loading = True
    self.file_path = None
    self.file_encoding = "utf-8"
    self.file_bom = b""
    self.file_newline = "\n"
    self.file_disk_signature = None
    self.file_was_backed = False
    self.editor.set_source_language("latex")
    self.editor.setPlainText(DEFAULT_DOCUMENT)
    self._character_count = len(self.editor.toPlainText())
    self.editor.document().setModified(mark_modified)
    self._loading = False
    self._update_all_state()
    self._schedule_live_preview()


def new_document(self) -> None:
    if not self._maybe_save_changes():
        return
    self._new_document(mark_modified=False)


def open_dialog(self) -> None:
    path, _ = QFileDialog.getOpenFileName(self, app_dialog_title("Open"), str(self.file_path.parent if self.file_path else Path.home()), "LaTeX Sources (*.tex *.sty *.cls *.bib);;TeX Documents (*.tex);;All Supported (*.tex *.sty *.cls *.bib)")
    if path:
        self.load_file(path)


def load_file(self, value: str | os.PathLike[str]) -> bool:
    if not self._maybe_save_changes():
        return False
    try:
        snapshot = read_source_snapshot(Path(value))
        path = snapshot.path
    except (OSError, FileTooLargeError, UnsupportedFileError) as error:
        show_message(self, QMessageBox.Icon.Critical, "Open Failed", str(error))
        return False
    self._reset_compile_document()
    self._loading = True
    self.file_path = path
    self.file_encoding, self.file_bom, self.file_newline = snapshot.encoding, snapshot.bom, snapshot.newline
    self.file_disk_signature = snapshot.signature
    self.file_was_backed = True
    self.editor.set_source_language("bib" if path.suffix.lower() == ".bib" else "latex")
    self.editor.setPlainText(snapshot.text)
    self._character_count = len(self.editor.toPlainText())
    self.editor.mark_clean()
    self._loading = False
    self._update_all_state()
    self._schedule_live_preview()
    return True


def save(self) -> bool:
    if self.file_path is None:
        return self.save_as()
    return self._save_to(self.file_path)


def save_as(self) -> bool:
    suggested = str(self.file_path or (Path.home() / "Untitled.tex"))
    path, _ = QFileDialog.getSaveFileName(self, app_dialog_title("Save As"), suggested, "TeX Document (*.tex);;LaTeX Style (*.sty);;LaTeX Class (*.cls);;BibTeX Database (*.bib)")
    if not path:
        return False
    target = Path(path)
    if not target.suffix:
        target = target.with_suffix(".tex")
    try:
        target = validate_source_path(target, must_exist=False)
    except UnsupportedFileError as error:
        show_message(self, QMessageBox.Icon.Warning, "Unsupported File", str(error))
        return False
    try:
        expected = disk_signature(target)
    except OSError as error:
        show_message(self, QMessageBox.Icon.Critical, "Save Failed", str(error))
        return False
    if expected is not None and target != self.file_path and not confirm_message(self, "Replace File", f"Replace the existing file?\n\n{target}"):
        return False
    ok = self._save_to(target, external_check=(target == self.file_path), confirm_symlink=True, expected_signature=expected)
    if ok:
        self.file_path = target
        self.editor.set_source_language("bib" if target.suffix.lower() == ".bib" else "latex")
        self._update_all_state()
    return ok


def _missing_backing_choice(self, original: Path) -> str:
    """Return the user's explicit action for a vanished previously-backed file."""
    box = QMessageBox(self)
    box.setWindowTitle(app_dialog_title("Original File Missing"))
    box.setIcon(QMessageBox.Icon.Warning)
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText("The original file is no longer present.")
    box.setInformativeText(str(original))
    save_version_button = box.addButton("Save Version As…", QMessageBox.ButtonRole.AcceptRole)
    recreate_button = box.addButton("Recreate Original", QMessageBox.ButtonRole.DestructiveRole)
    cancel_button = box.addButton(QMessageBox.StandardButton.Cancel)
    box.setDefaultButton(cancel_button)
    box.exec()
    clicked = box.clickedButton()
    if clicked is save_version_button:
        return "save-version-as"
    if clicked is recreate_button:
        return "recreate-original"
    return "cancel"


def _handle_missing_backing_file(self, original: Path) -> bool:
    choice = self._missing_backing_choice(original)
    if choice == "save-version-as":
        return self._save_missing_version_as(original)
    if choice == "recreate-original":
        return self._save_to(original, external_check=False, expected_signature=None)
    return False


def _save_missing_version_as(self, original: Path) -> bool:
    suggested = original.with_name(f"{original.stem}-version{original.suffix}")
    path, _ = QFileDialog.getSaveFileName(
        self,
        app_dialog_title("Save Version As"),
        str(suggested),
        "TeX Document (*.tex);;LaTeX Style (*.sty);;LaTeX Class (*.cls);;BibTeX Database (*.bib)",
    )
    if not path:
        return False
    target = Path(path)
    if not target.suffix:
        target = target.with_suffix(original.suffix or ".tex")
    try:
        target = validate_source_path(target, must_exist=False)
    except UnsupportedFileError as error:
        show_message(self, QMessageBox.Icon.Warning, "Unsupported File", str(error))
        return False
    if target == original:
        show_message(
            self,
            QMessageBox.Icon.Warning,
            "Choose Another File",
            "Save Version As must use a different path. Use Recreate Original to restore the missing file.",
        )
        return False
    try:
        expected = disk_signature(target)
    except OSError as error:
        show_message(self, QMessageBox.Icon.Critical, "Save Failed", str(error))
        return False
    if expected is not None and not confirm_message(self, "Replace File", f"Replace the existing file?\n\n{target}"):
        return False
    return self._save_to(target, external_check=False, expected_signature=expected)


def _save_to(self, target: Path, *, external_check: bool = True, confirm_symlink: bool = False, expected_signature=UNSPECIFIED_SIGNATURE) -> bool:
    try:
        resolved = resolved_save_target(target)
        signature_before_confirmation = disk_signature(target)
        if expected_signature is not UNSPECIFIED_SIGNATURE and signature_before_confirmation != expected_signature:
            raise OSError("Save target changed during confirmation; please retry.")
    except OSError as error:
        show_message(self, QMessageBox.Icon.Critical, "Save Failed", str(error))
        return False
    if resolved != target and (confirm_symlink or not external_check or target != self.file_path or signature_before_confirmation != self.file_disk_signature):
        if not confirm_message(self, "Symbolic Link Target", f"Save through this path?\n\n{target}\n\nActual target: {resolved}"):
            return False
    if external_check and self.file_path == target and self.file_was_backed:
        status = backing_file_status(target, self.file_disk_signature, current_signature=signature_before_confirmation)
        if signature_before_confirmation is None or status == "missing":
            return self._handle_missing_backing_file(target)
        if status == "changed":
            if not confirm_message(
                self,
                "File Changed on Disk",
                "This file changed outside Texdillo Pad after it was opened. Overwrite the newer disk version?",
            ):
                return False
    try:
        if disk_signature(target) != signature_before_confirmation or resolved_save_target(target) != resolved:
            raise OSError("Save target changed during confirmation; please retry.")
        self.file_disk_signature = atomic_write_text(target, self.editor.toPlainText(), self.file_encoding, self.file_bom, self.file_newline, expected_signature=signature_before_confirmation)
    except SaveVerificationError as error:
        self.editor.document().setModified(True)
        show_message(self, QMessageBox.Icon.Critical, "Save Verification Failed", str(error))
        return False
    except (OSError, UnicodeError, FileTooLargeError, UnsupportedFileError) as error:
        show_message(self, QMessageBox.Icon.Critical, "Save Failed", str(error))
        return False
    previous_path = self.file_path
    self.file_path = target
    if previous_path != target:
        self._invalidate_compile_context()
    self.file_was_backed = True
    self.editor.mark_clean()
    self.statusBar().showMessage("Saved.", 2500)
    self._update_all_state()
    return True


def rename_file(self) -> None:
    if self.file_path is None:
        show_message(self, QMessageBox.Icon.Information, "Rename", "Save the document before renaming it.")
        return
    if self.editor.is_modified() and not self.save():
        return
    name, ok = QInputDialog.getText(self, app_dialog_title("Rename"), "New filename:", text=self.file_path.name)
    if not ok or not name.strip() or name.strip() == self.file_path.name:
        return
    target = self.file_path.with_name(name.strip())
    try:
        target = validate_source_path(target, must_exist=False)
    except UnsupportedFileError as error:
        show_message(self, QMessageBox.Icon.Warning, "Unsupported File", str(error))
        return
    if target.exists() or target.is_symlink():
        show_message(self, QMessageBox.Icon.Warning, "Rename", "A file with that name already exists.")
        return
    try:
        before = disk_signature(self.file_path)
        if before is None or before != self.file_disk_signature:
            raise OSError("The backing file changed; reload or save it before renaming.")
        self.file_path.rename(target)
    except OSError as error:
        show_message(self, QMessageBox.Icon.Critical, "Rename Failed", str(error))
        return
    self.file_path = target
    self._invalidate_compile_context()
    try:
        after = disk_signature(target)
        if not same_renamed_content(before, after):
            raise OSError("The renamed file changed during the operation.")
        self.file_disk_signature = after
    except OSError as error:
        # Rename committed: retain old content identity, never adopt unrelated bytes.
        self.editor.document().setModified(True)
        show_message(self, QMessageBox.Icon.Warning, "Rename Verification Failed", str(error))
    self.file_was_backed = True
    self._update_all_state()


def open_containing_folder(self) -> None:
    path = self.file_path.parent if self.file_path else Path.cwd()
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def save_and_exit(self) -> None:
    if self.save():
        self.editor.document().setModified(False)
        self.close()


def _maybe_save_changes(self) -> bool:
    if not self.editor.is_modified():
        return True
    box = QMessageBox(self)
    box.setWindowTitle(app_dialog_title("Unsaved Changes"))
    box.setIcon(QMessageBox.Icon.Warning)
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText("Save changes before continuing?")
    box.setStandardButtons(QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
    box.setDefaultButton(QMessageBox.StandardButton.Save)
    result = box.exec()
    if result == QMessageBox.StandardButton.Save:
        return self.save()
    return result == QMessageBox.StandardButton.Discard
