"""Text-only build diagnostics. No dependency on PDF or workspace layout."""
from __future__ import annotations

import re
from html import escape
from pathlib import Path
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFontDatabase, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QHBoxLayout, QTextEdit, QSizePolicy
from texdillo_pad.compile_coordinator import BuildRecord
from texdillo_pad.code_editor import EDITOR_SCHEMES, LatexHighlighter


def compact_errors(log: str, limit: int = 200) -> list[str]:
    """Return a compact set of TeX file:line/errors for the diagnostics pane."""
    lines: list[str] = []
    seen: set[str] = set()
    patterns = (
        re.compile(r"^(.+?\.tex):(\d+):\s*(.+)$"),
        re.compile(r"^!\s+(.+)$"),
        re.compile(r"^(LaTeX Warning:.*)$"),
        re.compile(r"^(Package .* Warning:.*)$"),
    )
    for raw in log.splitlines():
        text = raw.strip()
        if not text:
            continue
        selected = None
        for pattern in patterns:
            match = pattern.match(text)
            if match:
                selected = text
                break
        if selected and selected not in seen:
            seen.add(selected)
            lines.append(selected)
            if len(lines) >= limit:
                lines.append("… diagnostics truncated …")
                break
    return lines


class DiagnosticsPanel(QWidget):
    closed = pyqtSignal()
    presentation_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None):
        super().__init__(parent)
        self.setObjectName("diagnosticsPanel")
        self._log = ""
        self._display_record = object()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        self.path_label = QLabel(self)
        self.status_label = QLabel(self)
        for label in (self.path_label, self.status_label):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            label.setWordWrap(False)
        self.status_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.output = QPlainTextEdit(self)
        self.output.setReadOnly(True)
        fixed = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        fixed.setPointSize(max(10, fixed.pointSize()))
        self.output.setFont(fixed)
        self.output.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._scheme = None
        self._highlighter = None
        self.output.cursorPositionChanged.connect(self._highlight_current_line)
        self.apply_scheme("dark")
        layout.addWidget(self.output, 1)
        buttons = QHBoxLayout()
        buttons.setSpacing(4)
        buttons.addWidget(self.path_label)
        buttons.addWidget(self.status_label, 1)
        self.presentation_button = QPushButton("Detach", self)
        self.presentation_button.clicked.connect(lambda _checked=False: self.presentation_requested.emit())
        buttons.addWidget(self.presentation_button)
        self.copy_button = QPushButton("Copy Log", self)
        self.copy_button.clicked.connect(self.copy_log)
        close_button = QPushButton("Close", self)
        close_button.clicked.connect(self.close)
        buttons.addWidget(self.copy_button)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)

    def copy_view_from(self, other: DiagnosticsPanel):
        """Transfer selection and scrolling between equivalent presentations."""
        cursor = self.output.textCursor()
        original = other.output.textCursor()
        limit = self.output.document().characterCount() - 1
        cursor.setPosition(min(original.anchor(), limit))
        cursor.setPosition(min(original.position(), limit), QTextCursor.MoveMode.KeepAnchor)
        self.output.setTextCursor(cursor)
        self.output.verticalScrollBar().setValue(other.output.verticalScrollBar().value())
        self.output.horizontalScrollBar().setValue(other.output.horizontalScrollBar().value())

    def closeEvent(self, event):
        # The containing window owns visibility and pane allocation.
        self.closed.emit()
        super().closeEvent(event)

    def apply_scheme(self, scheme: str):
        scheme = "light" if scheme == "light" else "dark"
        if self._scheme == scheme:
            return
        self._scheme = scheme
        c = EDITOR_SCHEMES[scheme]
        scroll = self.output.verticalScrollBar().value(), self.output.horizontalScrollBar().value()
        self.output.setStyleSheet(
            "QPlainTextEdit {"
            f"background:{c['background']}; color:{c['foreground']};"
            f"border:1px solid {c['border']}; selection-background-color:{c['selection']};"
            "}"
        )
        if self._highlighter is not None:
            self._highlighter.setDocument(None)
        self._highlighter = LatexHighlighter(self.output.document(), scheme)
        self._highlighter.rehighlight()
        self._highlight_current_line()
        self.output.verticalScrollBar().setValue(scroll[0])
        self.output.horizontalScrollBar().setValue(scroll[1])

    def _highlight_current_line(self):
        if self._scheme is None:
            return
        selection = QTextEdit.ExtraSelection()
        selection.format.setBackground(QColor(EDITOR_SCHEMES[self._scheme]["current_line"]))
        selection.format.setProperty(QTextCharFormat.Property.FullWidthSelection, True)
        selection.cursor = self.output.textCursor()
        selection.cursor.clearSelection()
        self.output.setExtraSelections([selection])

    def copy_log(self):
        QApplication.clipboard().setText(self._log)

    def set_record(self, path: Path | None, record: BuildRecord | None, *, current: bool):
        self.setWindowTitle(f"{path.name if path else 'Untitled'} — Diagnostics — Texdillo Pad")
        self.path_label.setText("Diagnostics")
        document = str(path) if path else "Untitled"
        self._log = record.log if record else ""
        if record:
            request = record.request
            origin = str(request.source_path) if request.source_path else "Untitled"
            freshness = "" if current else " — earlier revision or context"
            status = f"{request.engine} · {request.build_mode} · {record.state}{freshness}"
            details = f"<qt>Document: {escape(document)}<br>{escape(status)}<br>Build source: {escape(origin)}</qt>"
        else:
            status = "No compilation recorded."
            details = f"<qt>Document: {escape(document)}<br>{escape(status)}</qt>"
        self.status_label.setText(status)
        self.path_label.setToolTip(details)
        self.status_label.setToolTip(details)
        if record is self._display_record:
            return
        self._display_record = record
        summary = compact_errors(self._log)
        display = ("\n".join(summary) + "\n\n--- Full compiler output ---\n" if summary else "") + self._log
        display = display or ("Compilation in progress…" if record and record.state == "Building" else "No compiler messages.")
        self.output.setPlainText(display)
        self.copy_button.setEnabled(bool(self._log))

