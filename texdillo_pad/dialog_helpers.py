"""Shared application dialog titles and plain-text prompts."""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox
from texdillo_pad import APP_NAME


def app_dialog_title(subject: str) -> str:
    subject = str(subject).strip()
    suffix = f" — {APP_NAME}"
    return subject if subject.endswith(suffix) else f"{subject}{suffix}"

def show_message(parent, icon: QMessageBox.Icon, title: str, text: str) -> int:
    box = QMessageBox(parent)
    box.setIcon(icon)
    box.setWindowTitle(app_dialog_title(title))
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(str(text))
    box.setStandardButtons(QMessageBox.StandardButton.Ok)
    return box.exec()

def confirm_message(parent, title: str, text: str) -> bool:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(app_dialog_title(title))
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(str(text))
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
    box.setDefaultButton(QMessageBox.StandardButton.Cancel)
    return box.exec() == QMessageBox.StandardButton.Yes
