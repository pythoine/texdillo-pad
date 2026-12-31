#!/usr/bin/env python3
"""Texdillo Pad — lightweight Pad-family LaTeX editor with live PDF print view."""
from __future__ import annotations

import argparse
import html
import os
import sys
from pathlib import Path
from PyQt6.QtCore import QEvent, QSignalBlocker, QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QActionGroup, QColor, QDesktopServices, QIcon, QKeySequence, QPainter, QPalette, QPixmap, QTextCursor, QTextDocument
from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
from PyQt6.QtWidgets import QApplication, QComboBox, QDialog, QDockWidget, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QStyle, QSplitter, QTabWidget, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget
from texdillo_pad import APP_NAME, APP_VERSION, ORGANIZATION_NAME
from texdillo_pad.code_editor import CodeEditor
from texdillo_pad.compiler import ENGINE_NAMES, LatexCompiler
from texdillo_pad.host_dependencies import TOOL_NAMES, TOOL_LABELS, find_tools
from texdillo_pad.dependency_dialog import RuntimeDependenciesDialog
from texdillo_pad.build_warnings import successful_build_label
from texdillo_pad.compile_coordinator import CompileCoordinator, RequestKind
from texdillo_pad.build_cleanup import PreviewStore
from texdillo_pad.diagnostics import DiagnosticsPanel
from texdillo_pad.latex_commands import CommandSpec, render_cursor_template, utf8_size, check_insertion_size
from texdillo_pad.file_io import SUPPORTED_SUFFIXES, UNSPECIFIED_SIGNATURE
from texdillo_pad.output_io import ExportCommittedError, atomic_export_pdf, pdf_destination_identity
from texdillo_pad.pdf_preview import PDF_AVAILABLE, PdfPreview
from texdillo_pad.runtime_paths import RuntimePaths, command_icon_path
from texdillo_pad.preferences import PreferenceLimitError, PreferenceStoreError, get_preference_store
from texdillo_pad.utf16_positions import python_index_to_utf16, utf16_index_to_python
from texdillo_pad import document_controller, library_controller, help_dialogs
from texdillo_pad.library_records import projected_records, projected_favourites, usable_specs
from texdillo_pad.dialog_helpers import app_dialog_title, confirm_message, show_message

# Compatibility exports for callers of the former main-window module.
from texdillo_pad.document_controller import DEFAULT_DOCUMENT
from texdillo_pad.help_dialogs import GITHUB_URL, PUBLISHER_GITHUB_URL, ISSUES_URL, shortcut_tokens, shortcut_query_matches
from texdillo_pad.library_widgets import CustomCommandDialog, CommandLibraryPanel, CommandLibraryDialog

RIBBON_BUTTON_SIZE = 52
RIBBON_ICON_SIZE = 32
OPEN_WINDOWS: set["TexdilloPadWindow"] = set()


def register_window(window: "TexdilloPadWindow") -> None:
    OPEN_WINDOWS.add(window)
    window.destroyed.connect(lambda _obj=None, w=window: OPEN_WINDOWS.discard(w))


def glyph_icon(widget: QWidget, glyph: str) -> QIcon:
    """Small palette-aware fallback used only when a packaged command icon is missing."""
    size = RIBBON_ICON_SIZE
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    painter.setPen(widget.palette().color(widget.foregroundRole()))
    font = widget.font()
    font.setBold(True)
    font.setPointSize(max(8, int(size * 0.42)))
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, glyph)
    painter.end()
    return QIcon(pixmap)


class RibbonScrollArea(QScrollArea):
    """Horizontally pannable ribbon page without stealing child-button taps.

    A simple tap should still activate the underlying ribbon button or tab.
    Horizontal movement only turns into explicit panning once it exceeds a
    drag-like threshold and is clearly more horizontal than vertical.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._touch_origin: tuple[float, float] | None = None
        self._touch_last: tuple[float, float] | None = None
        self._touch_pan_active = False
        self.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)
        self.viewport().setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)

    @staticmethod
    def should_start_touch_pan(delta_x: float, delta_y: float, threshold: float) -> bool:
        """Return whether a touch move should become horizontal Ribbon panning."""
        threshold = max(0.0, float(threshold))
        return abs(float(delta_x)) >= threshold and abs(float(delta_x)) > abs(float(delta_y))

    def pan_from_wheel_event(self, event) -> bool:
        bar = self.horizontalScrollBar()
        if bar.maximum() <= bar.minimum():
            return False
        pixel_delta = event.pixelDelta()
        angle_delta = event.angleDelta()
        delta = pixel_delta.y() or pixel_delta.x()
        if not delta:
            delta = angle_delta.y() or angle_delta.x()
            if delta:
                notches = int(delta / 120)
                if notches == 0:
                    notches = 1 if delta > 0 else -1
                delta = notches * max(48, bar.singleStep() * 3)
        if not delta:
            return False
        bar.setValue(bar.value() - int(delta))
        event.accept()
        return True

    def wheelEvent(self, event) -> None:  # noqa: N802
        if self.pan_from_wheel_event(event):
            return
        super().wheelEvent(event)

    def viewportEvent(self, event) -> bool:  # noqa: N802
        event_type = event.type()
        if event_type == QEvent.Type.TouchBegin:
            points = event.points()
            if points:
                pos = points[0].position()
                coords = (float(pos.x()), float(pos.y()))
                self._touch_origin = coords
                self._touch_last = coords
                self._touch_pan_active = False
            return super().viewportEvent(event)
        elif event_type == QEvent.Type.TouchUpdate and self._touch_origin is not None:
            points = event.points()
            if points:
                pos = points[0].position()
                current = (float(pos.x()), float(pos.y()))
                if not self._touch_pan_active:
                    delta_x = current[0] - self._touch_origin[0]
                    delta_y = current[1] - self._touch_origin[1]
                    threshold = float(max(12, QApplication.startDragDistance()))
                    if self.should_start_touch_pan(delta_x, delta_y, threshold):
                        self._touch_pan_active = True
                        self._touch_last = current
                    else:
                        self._touch_last = current
                        return super().viewportEvent(event)
                if self._touch_pan_active and self._touch_last is not None:
                    delta = self._touch_last[0] - current[0]
                    self._touch_last = current
                    bar = self.horizontalScrollBar()
                    if bar.maximum() > bar.minimum() and delta:
                        bar.setValue(bar.value() + int(round(delta)))
                    event.accept()
                    return True
        elif event_type in (QEvent.Type.TouchEnd, QEvent.Type.TouchCancel):
            was_panning = self._touch_pan_active
            self._touch_origin = None
            self._touch_last = None
            self._touch_pan_active = False
            if was_panning:
                event.accept()
                return True
        return super().viewportEvent(event)


class TexdilloPadWindow(QMainWindow):
    def __init__(self, initial_file: str | None = None) -> None:
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        register_window(self)
        self.paths = RuntimePaths.detect()
        self.preference_store = get_preference_store(self.paths.config_path, self.paths.legacy_config_path)
        self.file_path: Path | None = None
        self.file_encoding = "utf-8"
        self.file_bom = b""
        self.file_newline = "\n"
        self.file_disk_signature: tuple | None = None
        self.file_was_backed = False
        self._loading = False
        self._closing = False
        self._character_count = 0
        self._applying_source_theme = False
        self.compile_state = CompileCoordinator()
        # The embedded pane stays resident; the detached presentation is lazy.
        self.diagnostics_dialog: DiagnosticsPanel | None = None
        self._detached_diagnostics: DiagnosticsPanel | None = None
        self._diagnostics_detached = False
        self._diagnostics_height = 150
        self._candidate_log = ""
        self.preferences = self._load_preferences()
        self._preference_baseline = {key: value[:] if isinstance(value, list) else value for key, value in self.preferences.items()}
        self._preference_baseline["custom_commands"] = [dict(value) for value in self.preferences.get("custom_commands", [])]
        self.custom_commands: list[CommandSpec] = []
        self.favourite_commands: set[str] = set()
        self.command_library_dialog: CommandLibraryDialog | None = None
        self._command_library_sidebar_shortcut_hidden = False
        self.shortcuts_dialog: QDialog | None = None
        self.about_dialog: QDialog | None = None
        self._runtime_dialog: RuntimeDependenciesDialog | None = None
        self._runtime_tools: dict[str, str] = {}
        self._restore_command_library_preferences()
        self.resize(1120, 760)
        self.setMinimumSize(760, 520)
        self.setAcceptDrops(True)
        if self.paths.icon_path.is_file():
            self.setWindowIcon(QIcon(str(self.paths.icon_path)))

        self.compiler = LatexCompiler(self)
        self.compiler.compile_started.connect(self._compile_started)
        self.compiler.request_finished.connect(self._compile_finished)
        self.preview_store = PreviewStore()

        self.live_timer = QTimer(self)
        self.live_timer.setSingleShot(True)
        self.live_timer.timeout.connect(self._run_live_preview)
        self.pending_timer = QTimer(self)
        self.pending_timer.setSingleShot(True)
        self.pending_timer.timeout.connect(self._dispatch_pending)
        self.outline_timer = QTimer(self)
        self.outline_timer.setSingleShot(True)
        self.outline_timer.setInterval(450)
        self.outline_timer.timeout.connect(self._rebuild_outline)

        self.source_theme_timer = QTimer(self)
        self.source_theme_timer.setSingleShot(True)
        self.source_theme_timer.timeout.connect(self._apply_source_theme)
        self._build_actions()
        self._refresh_action_icons()
        self._build_ui()
        self._build_menus()
        self._build_ribbon()
        self.refresh_runtime_dependencies(resume=False)
        self._apply_preferences()
        self._new_document(mark_modified=False)
        if initial_file:
            self.load_file(initial_file)
        self._update_all_state()
        if self.preference_store.load_warning:
            self.statusBar().showMessage(self.preference_store.load_warning, 10000)
        QApplication.instance().aboutToQuit.connect(self._shutdown_resources)
        scheme_changed = getattr(QApplication.styleHints(), "colorSchemeChanged", None)
        if scheme_changed is not None:
            scheme_changed.connect(self._queue_source_theme)

    # ---------- Preferences ----------
    def _load_preferences(self) -> dict:
        return self.preference_store.load()

    def _restore_command_library_preferences(self) -> None:
        return library_controller._restore_command_library_preferences(self)

    @staticmethod
    def _command_preference_dict(spec: CommandSpec) -> dict:
        return {
            "key": spec.key,
            "label": spec.label,
            "category": spec.category,
            "description": spec.description,
            "template": spec.template,
            "languages": list(spec.languages),
        }

    def _save_preferences(self, *, replace_library: bool = False) -> bool:
        if self._closing:
            return True
        if hasattr(self, "splitter"):
            self.preferences["splitter_sizes"] = self.splitter.sizes()
        baseline = self._preference_baseline
        special = {"custom_commands", "favourite_commands"}
        changes = {
            key: value for key, value in self.preferences.items()
            if key not in special and value != baseline.get(key)
        }
        custom_baseline = baseline.get("custom_commands", [])
        favourites_baseline = baseline.get("favourite_commands", [])
        try:
            custom_current = projected_records(custom_baseline, self.custom_commands, replace=replace_library)
            favourites_current = projected_favourites(favourites_baseline, self.favourite_commands,
                                                      usable_specs(custom_baseline), replace=replace_library)
        except ValueError as error:
            show_message(self, QMessageBox.Icon.Warning, "Preferences Not Saved", str(error))
            return False
        custom_changed = custom_current != custom_baseline
        favourites_changed = favourites_current != favourites_baseline

        if not changes and not custom_changed and not favourites_changed and not replace_library:
            return True
        try:
            committed = self.preference_store.update(
                changes,
                custom_baseline=custom_baseline if custom_changed or replace_library else None,
                custom_current=custom_current if custom_changed or replace_library else None,
                favourites_baseline=favourites_baseline if favourites_changed or replace_library else None,
                favourites_current=favourites_current if favourites_changed or replace_library else None,
                require_library_baseline=replace_library,
            )
        except (PreferenceLimitError, PreferenceStoreError) as error:
            show_message(self, QMessageBox.Icon.Warning, "Preferences Not Saved", str(error))
            return False

        for key in changes:
            value = self.preferences[key]
            baseline[key] = value[:] if isinstance(value, list) else value
        library_controller.apply_committed_library(self, committed)
        self._refresh_command_library_views()
        return True

    # ---------- Actions ----------
    def _action(self, text: str, callback, shortcut: str | None = None, *, checkable: bool = False, glyph: str = "•") -> QAction:
        action = QAction(text, self)
        action.setCheckable(checkable)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(callback)
        # Shortcuts remain window-associated even when both original menu and
        # a Ribbon tab containing the button are hidden.
        if shortcut:
            self.addAction(action)
        action.setProperty("texdillopad_glyph", glyph)
        return action

    def _set_action_icon_key(self, action: QAction, icon_key: str) -> None:
        action.setProperty("texdillopad_icon_key", icon_key)

    def _command_icon_variant(self) -> str:
        """Return the packaged icon family matching the current application theme."""
        window_colour = self.palette().color(QPalette.ColorRole.Window)
        return "dark" if window_colour.lightness() < 128 else "light"

    def _command_icon_path(self, icon_key: str) -> Path:
        return command_icon_path(self.paths.package_root, self._command_icon_variant(), icon_key)

    def _refresh_action_icons(self) -> None:
        """Load the real packaged Texdillo Pad command-icon family onto shared actions."""
        for action in self.findChildren(QAction):
            icon_key = action.property("texdillopad_icon_key")
            if not icon_key:
                continue
            path = self._command_icon_path(str(icon_key))
            if path.is_file():
                action.setIcon(QIcon(str(path)))
            else:
                glyph = str(action.property("texdillopad_glyph") or "•")
                action.setIcon(glyph_icon(self, glyph))


    def _build_actions(self) -> None:
        self.new_action = self._action("New", self.new_document, "Ctrl+N", glyph="+")
        self.open_action = self._action("Open…", self.open_dialog, "Ctrl+O", glyph="O")
        self.new_window_action = self._action("New Window", self.new_window, "Ctrl+Shift+N", glyph="W")
        self.save_action = self._action("Save", self.save, "Ctrl+S", glyph="S")
        self.save_as_action = self._action("Save As…", self.save_as, "Ctrl+Shift+S", glyph="SA")
        self.rename_action = self._action("Rename…", self.rename_file, "Ctrl+Alt+R", glyph="R")
        self.open_folder_action = self._action("Open Containing Folder", self.open_containing_folder, glyph="D")
        self.export_pdf_action = self._action("Export Compiled PDF…", self.export_pdf, "Ctrl+Alt+E", glyph="PDF")
        self.print_action = self._action("Print…", self.print_document, "Ctrl+P", glyph="P")
        self.save_exit_action = self._action("Save and Exit", self.save_and_exit, glyph="SE")
        self.exit_action = self._action("Exit", self.close, "Ctrl+Q", glyph="X")

        self.undo_action = self._action("Undo", self.editor_undo, "Ctrl+Z", glyph="↶")
        self.redo_action = self._action("Redo", self.editor_redo, "Ctrl+Y", glyph="↷")
        self.cut_action = self._action("Cut", self.editor_cut, "Ctrl+X", glyph="✂")
        self.copy_action = self._action("Copy", self.editor_copy, "Ctrl+C", glyph="C")
        self.paste_action = self._action("Paste", self.editor_paste, "Ctrl+V", glyph="V")
        self.select_all_action = self._action("Select All", self.editor_select_all, "Ctrl+A", glyph="A")
        self.find_action = self._action("Find", self.show_find, "Ctrl+F", glyph="F")
        self.replace_action = self._action("Replace…", self.replace_text, "Ctrl+H", glyph="FR")
        self.replace_all_action = self._action("Replace All…", self.replace_all_text, "Ctrl+Shift+H", glyph="FRA")
        self.goto_action = self._action("Go To Line…", self.go_to_line, "Ctrl+G", glyph="#")
        self.duplicate_action = self._action("Duplicate Line / Selection", self.editor_duplicate, "Ctrl+D", glyph="D+")
        self.comment_action = self._action("Toggle Comment", self.editor_toggle_comment, "Ctrl+/", glyph="%")

        self.quick_compile_action = self._action("Compile", lambda: self.request_manual_compile(full=False), "F5", glyph="▶")
        self.full_compile_action = self._action("Full Build", lambda: self.request_manual_compile(full=True), "Ctrl+F5", glyph="B")
        self.stop_compile_action = self._action("Stop Compile", self.stop_compile, "Shift+F5", glyph="■")
        self.show_diagnostics_action = self._action("Diagnostics", self.toggle_diagnostics, "F4", checkable=True, glyph="!")
        self.live_preview_action = self._action("Live Preview", self.toggle_live_preview, checkable=True, glyph="LIVE")
        self.runtime_dependencies_action = self._action("Runtime Dependencies…", self.show_runtime_dependencies, glyph="TeX")

        # 0.1.1: AppMenu-only mode must retain full compiler-engine control.
        self.engine_action_group = QActionGroup(self)
        self.engine_action_group.setExclusive(True)
        self.engine_actions: dict[str, QAction] = {}
        engine_labels = {"pdflatex": "pdfLaTeX", "xelatex": "XeLaTeX", "lualatex": "LuaLaTeX"}
        for engine in ENGINE_NAMES:
            action = self._action(engine_labels[engine], lambda _checked=False, selected=engine: self.set_engine(selected), checkable=True, glyph="E")
            action.setData(engine)
            self.engine_action_group.addAction(action)
            self.engine_actions[engine] = action

        self.section_action = self._action("Section", lambda: self.insert_command("\\section{", "}"), "Ctrl+1", glyph="H1")
        self.subsection_action = self._action("Subsection", lambda: self.insert_command("\\subsection{", "}"), "Ctrl+2", glyph="H2")
        self.subsubsection_action = self._action("Subsubsection", lambda: self.insert_command("\\subsubsection{", "}"), "Ctrl+3", glyph="H3")
        self.bold_action = self._action("Bold", lambda: self.insert_command("\\textbf{", "}"), "Ctrl+B", glyph="B")
        self.italic_action = self._action("Emphasis", lambda: self.insert_command("\\emph{", "}"), "Ctrl+I", glyph="I")
        self.inline_math_action = self._action("Inline Math", lambda: self.insert_command("$", "$"), "Ctrl+M", glyph="$x$")
        self.display_math_action = self._action("Display Math", lambda: self.insert_command("\\[\n", "\n\\]"), "Ctrl+Shift+M", glyph="Σ")
        self.fraction_action = self._action("Fraction", lambda: self.insert_template(r"\frac{[[selection]][[cursor]]}{}"), glyph="a/b")
        self.itemize_action = self._action("Itemized List", lambda: self.insert_template("\\begin{itemize}\n\\item [[selection]][[cursor]]\n\\end{itemize}"), glyph="•")
        self.enumerate_action = self._action("Numbered List", lambda: self.insert_template("\\begin{enumerate}\n\\item [[selection]][[cursor]]\n\\end{enumerate}"), glyph="1.")
        self.figure_action = self._action("Figure", self.insert_figure, glyph="IMG")
        self.table_action = self._action("Table", self.insert_table, glyph="TBL")
        self.cite_action = self._action("Citation", lambda: self.insert_command("\\cite{", "}"), glyph="CIT")
        self.ref_action = self._action("Reference", lambda: self.insert_command("\\ref{", "}"), glyph="REF")
        self.label_action = self._action("Label", lambda: self.insert_command("\\label{", "}"), glyph="LBL")
        self.latex_insert_actions = (
            self.section_action, self.subsection_action, self.subsubsection_action,
            self.bold_action, self.italic_action, self.inline_math_action,
            self.display_math_action, self.fraction_action, self.itemize_action,
            self.enumerate_action, self.figure_action, self.table_action,
            self.cite_action, self.ref_action, self.label_action,
        )
        self.command_library_action = self._action("Command Library…", self.toggle_command_library_visibility, "Ctrl+L", glyph="LIB")
        self.add_custom_command_action = self._action("Add Custom Command…", self.add_custom_command, glyph="+C")
        self.import_commands_action = self._action("Import Commands…", self.import_commands, glyph="IN")
        self.export_commands_action = self._action("Export Commands…", self.export_commands, glyph="OUT")

        self.source_only_action = self._action("Source Only", lambda: self.set_view_mode("source"), checkable=True, glyph="SRC")
        self.split_view_action = self._action("Source + Print View", lambda: self.set_view_mode("split"), checkable=True, glyph="S|P")
        self.preview_only_action = self._action("Print View Only", lambda: self.set_view_mode("preview"), checkable=True, glyph="PDF")
        group = QActionGroup(self)
        group.setExclusive(True)
        for action in (self.source_only_action, self.split_view_action, self.preview_only_action):
            group.addAction(action)
        self.line_numbers_action = self._action("Line Numbers", self.toggle_line_numbers, checkable=True, glyph="#")
        self.word_wrap_action = self._action("Word Wrap", self.toggle_word_wrap, checkable=True, glyph="↵")
        self.continuous_action = self._action("Continuous Pages", self.toggle_continuous, checkable=True, glyph="⇣")
        self.fit_width_action = self._action("Fit Width", self.preview_fit_width, glyph="↔")
        self.fit_page_action = self._action("Fit Page", self.preview_fit_page, glyph="□")
        self.zoom_out_action = self._action("Zoom Out", lambda: self.preview.zoom_by_steps(-1), "Ctrl+-", glyph="−")
        self.zoom_reset_action = self._action("100%", self.preview_actual_size, "Ctrl+0", glyph="100")
        self.zoom_in_action = self._action("Zoom In", lambda: self.preview.zoom_by_steps(1), "Ctrl++", glyph="+")
        self.outline_action = self._action("Document Outline", self.toggle_outline, checkable=True, glyph="OUT")
        self.source_theme_action = self._action("Editing Field Theme…", self.choose_source_theme, glyph="◐")
        self.library_position_action = self._action("Command Library Position…", self.choose_command_library_position, glyph="LIB")
        self.ribbon_toolbar_action = self._action("Ribbon Toolbar", lambda: self.set_toolbar_mode("ribbon"), checkable=True, glyph="TB")
        self.appmenu_only_action = self._action("AppMenu Only", lambda: self.set_toolbar_mode("appmenu"), checkable=True, glyph="AM")
        self.toolbar_mode_group = QActionGroup(self)
        self.toolbar_mode_group.setExclusive(True)
        self.toolbar_mode_group.addAction(self.ribbon_toolbar_action)
        self.toolbar_mode_group.addAction(self.appmenu_only_action)

        self.documentation_action = self._action("Documentation", self.open_documentation, "F1", glyph="?")
        self.shortcuts_action = self._action("Keyboard Shortcuts", self.show_shortcuts, glyph="⌨")
        self.github_action = self._action("GitHub Repository", lambda: QDesktopServices.openUrl(QUrl(GITHUB_URL)), glyph="GH")
        self.issue_action = self._action("Report an Issue", lambda: QDesktopServices.openUrl(QUrl(ISSUES_URL)), glyph="!")
        self.about_action = self._action("About", self.show_about, glyph="i")

        for action, icon_key in (
            (self.new_action, "new"),
            (self.open_action, "open"),
            (self.new_window_action, "new-window"),
            (self.save_action, "save"),
            (self.save_as_action, "save-as"),
            (self.rename_action, "rename"),
            (self.open_folder_action, "open-folder"),
            (self.export_pdf_action, "export-pdf"),
            (self.print_action, "print"),
            (self.save_exit_action, "save-exit"),
            (self.exit_action, "exit"),
            (self.undo_action, "undo"),
            (self.redo_action, "redo"),
            (self.cut_action, "cut"),
            (self.copy_action, "copy"),
            (self.paste_action, "paste"),
            (self.select_all_action, "select-all"),
            (self.find_action, "find"),
            (self.replace_action, "replace"),
            (self.replace_all_action, "replace-all"),
            (self.goto_action, "goto-line"),
            (self.duplicate_action, "duplicate"),
            (self.comment_action, "line-comment"),
            (self.quick_compile_action, "quick-compile"),
            (self.full_compile_action, "full-build"),
            (self.stop_compile_action, "stop-compile"),
            (self.live_preview_action, "live-preview"),
            (self.show_diagnostics_action, "diagnostics"),
            (self.section_action, "section"),
            (self.subsection_action, "subsection"),
            (self.subsubsection_action, "subsubsection"),
            (self.bold_action, "bold"),
            (self.italic_action, "italic"),
            (self.inline_math_action, "inline-math"),
            (self.display_math_action, "display-math"),
            (self.fraction_action, "fraction"),
            (self.itemize_action, "itemize"),
            (self.enumerate_action, "enumerate"),
            (self.figure_action, "figure"),
            (self.table_action, "table"),
            (self.cite_action, "cite"),
            (self.ref_action, "reference"),
            (self.label_action, "label"),
            (self.command_library_action, "command-library"),
            (self.add_custom_command_action, "add-custom-command"),
            (self.import_commands_action, "import-commands"),
            (self.export_commands_action, "export-commands"),
            (self.source_only_action, "source-only"),
            (self.split_view_action, "split-view"),
            (self.preview_only_action, "preview-only"),
            (self.line_numbers_action, "line-numbers"),
            (self.word_wrap_action, "word-wrap"),
            (self.continuous_action, "continuous-pages"),
            (self.fit_width_action, "fit-width"),
            (self.fit_page_action, "fit-page"),
            (self.zoom_out_action, "zoom-out"),
            (self.zoom_reset_action, "zoom-reset"),
            (self.zoom_in_action, "zoom-in"),
            (self.outline_action, "document-outline"),
            (self.source_theme_action, "source-theme"),
            (self.library_position_action, "library-position"),
            (self.ribbon_toolbar_action, "ribbon-toolbar"),
            (self.appmenu_only_action, "appmenu-only"),
            (self.documentation_action, "documentation"),
            (self.shortcuts_action, "shortcuts"),
            (self.github_action, "github"),
            (self.issue_action, "issue"),
            (self.about_action, "about"),
        ):
            self._set_action_icon_key(action, icon_key)

    # ---------- UI ----------
    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        self.main_layout = QVBoxLayout(central)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        self.find_bar = QWidget(central)
        find_layout = QHBoxLayout(self.find_bar)
        find_layout.setContentsMargins(6, 4, 6, 4)
        find_layout.addWidget(QLabel("Find:"))
        self.find_edit = QLineEdit(self.find_bar)
        self.find_edit.setClearButtonEnabled(True)
        self.find_edit.setMaximumWidth(360)
        self.find_edit.returnPressed.connect(self.find_next)
        self.find_edit.textChanged.connect(self._find_text_changed)
        find_layout.addWidget(self.find_edit)
        prev_button = QPushButton("Previous", self.find_bar)
        prev_button.clicked.connect(self.find_previous)
        next_button = QPushButton("Next", self.find_bar)
        next_button.clicked.connect(self.find_next)
        close_button = QPushButton("Close", self.find_bar)
        close_button.clicked.connect(lambda: self.find_bar.hide())
        self.find_counter = QLabel("0/0", self.find_bar)
        find_layout.addWidget(prev_button)
        find_layout.addWidget(next_button)
        find_layout.addWidget(self.find_counter)
        find_layout.addStretch(1)
        find_layout.addWidget(close_button)
        self.find_bar.hide()

        self.editor = CodeEditor(self)
        self.editor.setObjectName("sourceEditor")
        self.editor.textChanged.connect(self._on_text_changed)
        self.editor.cursorPositionChanged.connect(self._update_cursor_status)
        self.editor.document().modificationChanged.connect(lambda _value: self._update_title())
        self.editor.go_to_line_requested.connect(self.go_to_line)

        self.preview = PdfPreview(self, store=self.preview_store)
        self.preview.setObjectName("pdfPreview")
        self.preview.candidate_finished.connect(self._candidate_finished)
        self.preview.ready_changed.connect(lambda _ready: self._update_action_state())
        self.preview.page_changed.connect(self._preview_page_changed)
        self.preview.zoom_changed.connect(lambda value: self.zoom_label.setText(f"Zoom: {value}%"))

        self.source_container = QWidget(self)
        source_layout = QVBoxLayout(self.source_container)
        source_layout.setContentsMargins(0, 0, 0, 0)
        source_header = QLabel("Source", self.source_container)
        source_header.setObjectName("paneHeader")
        source_header.setContentsMargins(8, 4, 8, 4)
        source_layout.addWidget(source_header)
        source_layout.addWidget(self.editor, 1)

        self.preview_container = QWidget(self)
        preview_layout = QVBoxLayout(self.preview_container)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        preview_header = QLabel("Print View", self.preview_container)
        preview_header.setObjectName("paneHeader")
        preview_header.setContentsMargins(8, 4, 8, 4)
        preview_layout.addWidget(preview_header)
        preview_layout.addWidget(self.preview, 1)

        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.addWidget(self.source_container)
        self.splitter.addWidget(self.preview_container)

        # As in Timblee Pad, the reusable Library can be a left/right resizable
        # sidebar or remain floating-only.  Nest it outside the source/print
        # splitter so enabling the Library never changes the document split.
        self.command_library_sidebar = CommandLibraryPanel(self, sidebar_mode=True)
        self.command_library_sidebar.setMinimumWidth(220)
        self.workspace_splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.workspace_splitter.setChildrenCollapsible(False)
        self.workspace_splitter.addWidget(self.splitter)
        self.workspace_splitter.addWidget(self.command_library_sidebar)
        self.workspace_splitter.splitterMoved.connect(self._command_library_splitter_moved)
        self.command_library_sidebar.hide()

        self.main_layout.addWidget(self.find_bar)
        # Construct the full-height workspace and its bottom pane once.
        self.diagnostics_splitter = QSplitter(Qt.Orientation.Vertical, central)
        self.diagnostics_splitter.setChildrenCollapsible(False)
        self.diagnostics_splitter.setOpaqueResize(False)
        self.diagnostics_splitter.addWidget(self.workspace_splitter)
        self.diagnostics_dialog = DiagnosticsPanel(self.diagnostics_splitter)
        self.diagnostics_splitter.addWidget(self.diagnostics_dialog)
        self.diagnostics_splitter.setStretchFactor(0, 1)
        self.diagnostics_splitter.setStretchFactor(1, 0)
        self.diagnostics_dialog.closed.connect(self._diagnostics_closed)
        self.diagnostics_dialog.presentation_requested.connect(self._switch_diagnostics_presentation)
        self.diagnostics_dialog.hide()
        self.main_layout.addWidget(self.diagnostics_splitter, 1)


        self.outline_dock = QDockWidget("Document Outline", self)
        self.outline_dock.setObjectName("outlineDock")
        self.outline_tree = QTreeWidget(self.outline_dock)
        self.outline_tree.setHeaderHidden(True)
        self.outline_tree.itemActivated.connect(self._outline_activated)
        self.outline_tree.itemClicked.connect(self._outline_activated)
        self.outline_dock.setWidget(self.outline_tree)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.outline_dock)
        self.outline_dock.visibilityChanged.connect(self._outline_visibility_changed)

        status = self.statusBar()
        self.path_label = QLabel("Untitled.tex", status)
        self.path_label.setTextFormat(Qt.TextFormat.PlainText)
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.compile_label = QLabel("Idle", status)
        self.counter_label = QLabel("Ln: 1/1, Col: 1, Char: 0", status)
        self.encoding_label = QLabel("UTF-8", status)
        self.page_label = QLabel("Page: —", status)
        self.zoom_label = QLabel("Zoom: —", status)
        status.addWidget(self.path_label, 1)
        self.runtime_button = QPushButton("Install TeX Tools…", status)
        self.runtime_button.clicked.connect(self.show_runtime_dependencies)
        self.runtime_button.hide()
        status.addPermanentWidget(self.runtime_button)
        status.addPermanentWidget(self.compile_label)
        status.addPermanentWidget(self.counter_label)
        status.addPermanentWidget(self.encoding_label)
        status.addPermanentWidget(self.page_label)
        status.addPermanentWidget(self.zoom_label)

    def _build_menus(self) -> None:
        bar = self.menuBar()
        bar.clear()
        bar.setVisible(True)
        bar.setEnabled(True)

        def add_grouped(menu: QMenu, group: str, *actions: QAction) -> None:
            for action in actions:
                action.setProperty("texdillopad_menu_group", group)
                menu.addAction(action)

        # File — document lifecycle, filesystem helpers, output and exit.
        self.file_menu = bar.addMenu("&File")
        add_grouped(self.file_menu, "File", self.new_action, self.new_window_action, self.open_action)
        self.file_menu.addSeparator()
        add_grouped(self.file_menu, "File", self.save_action, self.save_as_action, self.rename_action)
        self.file_menu.addSeparator()
        add_grouped(self.file_menu, "File", self.open_folder_action)
        self.file_menu.addSeparator()
        add_grouped(self.file_menu, "File", self.export_pdf_action, self.print_action)
        self.file_menu.addSeparator()
        add_grouped(self.file_menu, "File", self.save_exit_action, self.exit_action)

        # Edit — history, clipboard/selection, line editing, then search/navigation.
        self.edit_menu = bar.addMenu("&Edit")
        add_grouped(self.edit_menu, "Edit", self.undo_action, self.redo_action)
        self.edit_menu.addSeparator()
        add_grouped(self.edit_menu, "Edit", self.cut_action, self.copy_action, self.paste_action)
        self.edit_menu.addSeparator()
        add_grouped(self.edit_menu, "Edit", self.select_all_action, self.duplicate_action, self.comment_action)
        self.edit_menu.addSeparator()
        add_grouped(self.edit_menu, "Edit", self.find_action, self.replace_action, self.replace_all_action, self.goto_action)

        # Build — compile lifecycle, live preview and engine choice.
        self.build_menu = bar.addMenu("&Build")
        add_grouped(self.build_menu, "Build", self.quick_compile_action, self.full_compile_action, self.stop_compile_action)
        self.build_menu.addSeparator()
        add_grouped(self.build_menu, "Build", self.live_preview_action)
        self.engine_menu = self.build_menu.addMenu("TeX Engine")
        for engine in ENGINE_NAMES:
            self.engine_menu.addAction(self.engine_actions[engine])
        self.build_menu.addSeparator()
        add_grouped(self.build_menu, "Build", self.show_diagnostics_action, self.runtime_dependencies_action)

        # Insert — semantic submenus keep the large insertion catalogue readable.
        self.insert_menu = bar.addMenu("&Insert")
        self.insert_structure_menu = self.insert_menu.addMenu("Structure")
        add_grouped(self.insert_structure_menu, "Insert", self.section_action, self.subsection_action, self.subsubsection_action)

        self.insert_text_math_menu = self.insert_menu.addMenu("Text && Math")
        add_grouped(
            self.insert_text_math_menu,
            "Insert",
            self.bold_action,
            self.italic_action,
            self.inline_math_action,
            self.display_math_action,
            self.fraction_action,
        )

        self.insert_lists_menu = self.insert_menu.addMenu("Lists")
        add_grouped(self.insert_lists_menu, "Insert", self.itemize_action, self.enumerate_action)

        self.insert_objects_menu = self.insert_menu.addMenu("Objects")
        add_grouped(self.insert_objects_menu, "Insert", self.figure_action, self.table_action)

        self.insert_references_menu = self.insert_menu.addMenu("References")
        add_grouped(self.insert_references_menu, "Insert", self.cite_action, self.ref_action, self.label_action)

        self.insert_library_menu = self.insert_menu.addMenu("Command Library")
        add_grouped(self.insert_library_menu, "Insert", self.command_library_action, self.add_custom_command_action)
        self.insert_library_menu.addSeparator()
        add_grouped(self.insert_library_menu, "Insert", self.import_commands_action, self.export_commands_action)

        # View — document layout, editor, compiled print view, Library placement and toolbar mode.
        self.view_menu = bar.addMenu("&View")
        self.document_view_menu = self.view_menu.addMenu("Document View")
        add_grouped(self.document_view_menu, "View", self.source_only_action, self.split_view_action, self.preview_only_action)

        self.editor_view_menu = self.view_menu.addMenu("Editor")
        add_grouped(self.editor_view_menu, "View", self.line_numbers_action, self.word_wrap_action, self.outline_action, self.source_theme_action)

        self.print_view_menu = self.view_menu.addMenu("Print View")
        add_grouped(self.print_view_menu, "View", self.continuous_action)
        self.print_view_menu.addSeparator()
        add_grouped(self.print_view_menu, "View", self.fit_width_action, self.fit_page_action)
        self.print_view_menu.addSeparator()
        add_grouped(self.print_view_menu, "View", self.zoom_out_action, self.zoom_reset_action, self.zoom_in_action)

        self.library_sidebar_menu = self.view_menu.addMenu("Command Library")
        self.library_sidebar_group = QActionGroup(self)
        self.library_sidebar_group.setExclusive(True)
        self.command_library_sidebar_actions: dict[str, QAction] = {}
        for position, label in (("left", "Left Sidebar"), ("right", "Right Sidebar"), ("disabled", "Floating Only")):
            action = QAction(label, self, checkable=True)
            action.triggered.connect(lambda _checked=False, selected=position: self.set_command_library_sidebar_position(selected))
            self.library_sidebar_group.addAction(action)
            self.library_sidebar_menu.addAction(action)
            self.command_library_sidebar_actions[position] = action

        self.toolbar_menu = self.view_menu.addMenu("Toolbar")
        self.toolbar_menu.addAction(self.ribbon_toolbar_action)
        self.toolbar_menu.addAction(self.appmenu_only_action)

        # Help — local help first, external support links second, About last.
        self.help_menu = bar.addMenu("&Help")
        add_grouped(self.help_menu, "Help", self.documentation_action, self.shortcuts_action, self.runtime_dependencies_action)
        self.help_menu.addSeparator()
        add_grouped(self.help_menu, "Help", self.github_action, self.issue_action)
        self.help_menu.addSeparator()
        add_grouped(self.help_menu, "Help", self.about_action)
        bar.setVisible(True)

    def _build_ribbon(self) -> None:
        self.ribbon = QTabWidget(self.centralWidget())
        self.ribbon.setObjectName("texdillopadRibbon")
        self.ribbon.setDocumentMode(True)
        self.ribbon.setMovable(False)
        self.ribbon.setTabsClosable(False)
        self.ribbon.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)
        self.ribbon.tabBar().setExpanding(False)
        self.ribbon.tabBar().setUsesScrollButtons(True)
        self.ribbon.tabBar().setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)
        self.ribbon.tabBar().installEventFilter(self)
        self._ribbon_expanded_height = 116
        self.main_layout.insertWidget(0, self.ribbon)
        self.ribbon_buttons: list[QToolButton] = []
        self.ribbon_height_sources: list[QWidget] = []

        def register_ribbon_height_source(widget: QWidget) -> QWidget:
            widget.installEventFilter(self)
            self.ribbon_height_sources.append(widget)
            return widget

        def register_ribbon_surface(widget: QWidget) -> QWidget:
            widget.setProperty("texdillopad_ribbon_surface", True)
            widget.installEventFilter(self)
            return widget

        def new_page(label: str) -> QHBoxLayout:
            scroll = RibbonScrollArea(self.ribbon)
            scroll.setObjectName(f"ribbon{label}Page")
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            register_ribbon_height_source(scroll)
            register_ribbon_surface(scroll.viewport())
            body = QWidget(scroll)
            row = QHBoxLayout(body)
            row.setContentsMargins(6, 4, 6, 4)
            row.setSpacing(6)
            row.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            register_ribbon_height_source(body)
            scroll.setWidget(body)
            self.ribbon.addTab(scroll, label)
            return row

        def button_border_colour() -> str:
            # Use the native palette directly. Rendering an unshown QToolButton
            # into a QPixmap during startup is unnecessary and can exercise
            # platform/style internals differently in frozen Wayland builds.
            colour = self.palette().color(QPalette.ColorRole.Mid)
            if not colour.isValid() or colour.alpha() == 0:
                colour = self.palette().color(QPalette.ColorRole.Shadow)
            return colour.name(QColor.NameFormat.HexRgb)

        section_border_colour = button_border_colour()

        def new_group(page: QHBoxLayout, title: str) -> QGridLayout:
            frame = QFrame(self.ribbon)
            register_ribbon_height_source(frame)
            frame.setObjectName("ribbonSection")
            frame.setFrameShape(QFrame.Shape.NoFrame)
            frame.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
            frame.setStyleSheet(
                "QFrame#ribbonSection {"
                " background-color: palette(button);"
                f" border: 1px solid {section_border_colour};"
                " border-radius: 6px;"
                " }"
                "QFrame#ribbonSection QLabel#ribbonSectionCaption {"
                " background: transparent; border: none; margin-bottom: 2px;"
                " }"
            )
            outer = QVBoxLayout(frame)
            outer.setContentsMargins(8, 5, 8, 6)
            outer.setSpacing(4)
            caption = QLabel(title, frame)
            caption.setObjectName("ribbonSectionCaption")
            caption.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
            caption.setAccessibleName(f"{title} section")
            outer.addWidget(caption)
            grid = QGridLayout()
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(4)
            grid.setVerticalSpacing(0)
            grid.setProperty("texdillopad_next_column", 0)
            outer.addLayout(grid)
            page.addWidget(frame)
            return grid

        def button(grid: QGridLayout, action: QAction, row: int, col: int) -> QToolButton:
            control = QToolButton(self.ribbon)
            control.setDefaultAction(action)
            control.setFixedSize(RIBBON_BUTTON_SIZE, RIBBON_BUTTON_SIZE)
            control.setIconSize(QSize(RIBBON_ICON_SIZE, RIBBON_ICON_SIZE))
            control.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            control.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)
            if not action.icon().isNull():
                control.setIcon(action.icon())
            else:
                glyph = str(action.property("texdillopad_glyph") or "•")
                control.setIcon(glyph_icon(control, glyph))
            clean_label = action.text().replace("&", "").replace("…", "").strip()
            shortcut = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
            control.setText("")
            control.setToolTip(clean_label + (f" ({shortcut})" if shortcut else ""))
            control.setStatusTip(clean_label)
            control.setAccessibleName(clean_label)
            control.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            register_ribbon_surface(control)
            # 0.0.6: each Ribbon group is deliberately a single horizontal row.
            # The original row/column arguments are retained at call sites only to
            # preserve action ordering; overflow is handled by RibbonScrollArea.
            target_column = int(grid.property("texdillopad_next_column") or 0)
            grid.addWidget(control, 0, target_column, 1, 1, Qt.AlignmentFlag.AlignCenter)
            grid.setProperty("texdillopad_next_column", target_column + 1)
            self.ribbon_buttons.append(control)
            return control

        file_page = new_page("File")
        grid = new_group(file_page, "Create File")
        button(grid, self.new_action, 0, 0); button(grid, self.open_action, 0, 1); button(grid, self.new_window_action, 1, 0)
        grid = new_group(file_page, "This File")
        button(grid, self.save_action, 0, 0); button(grid, self.save_as_action, 0, 1); button(grid, self.rename_action, 1, 0); button(grid, self.open_folder_action, 1, 1)
        grid = new_group(file_page, "Output")
        button(grid, self.quick_compile_action, 0, 0); button(grid, self.full_compile_action, 0, 1); button(grid, self.export_pdf_action, 1, 0); button(grid, self.print_action, 1, 1)
        grid = new_group(file_page, "Close File")
        button(grid, self.save_exit_action, 0, 0); button(grid, self.exit_action, 1, 0)

        home = new_page("Home")
        grid = new_group(home, "Clipboard")
        button(grid, self.undo_action, 0, 0); button(grid, self.redo_action, 1, 0); button(grid, self.cut_action, 0, 1); button(grid, self.copy_action, 0, 2); button(grid, self.paste_action, 1, 1); button(grid, self.select_all_action, 1, 2)
        grid = new_group(home, "Navigation")
        button(grid, self.find_action, 0, 0); button(grid, self.replace_action, 1, 0); button(grid, self.replace_all_action, 0, 1); button(grid, self.goto_action, 0, 2); button(grid, self.comment_action, 1, 1); button(grid, self.duplicate_action, 0, 2)
        grid = new_group(home, "Build")
        button(grid, self.quick_compile_action, 0, 0); button(grid, self.full_compile_action, 0, 1); button(grid, self.stop_compile_action, 1, 0); button(grid, self.show_diagnostics_action, 1, 1)
        button(grid, self.runtime_dependencies_action, 0, 2)

        insert_page = new_page("Insert")
        grid = new_group(insert_page, "Structure")
        button(grid, self.section_action, 0, 0); button(grid, self.subsection_action, 0, 1); button(grid, self.subsubsection_action, 1, 0); button(grid, self.label_action, 1, 1)
        grid = new_group(insert_page, "Text & Math")
        button(grid, self.bold_action, 0, 0); button(grid, self.italic_action, 1, 0); button(grid, self.inline_math_action, 0, 1); button(grid, self.display_math_action, 1, 1); button(grid, self.fraction_action, 0, 2)
        grid = new_group(insert_page, "Objects")
        button(grid, self.itemize_action, 0, 0); button(grid, self.enumerate_action, 1, 0); button(grid, self.figure_action, 0, 1); button(grid, self.table_action, 1, 1); button(grid, self.cite_action, 0, 2); button(grid, self.ref_action, 1, 2)
        grid = new_group(insert_page, "Command Library")
        button(grid, self.command_library_action, 0, 0); button(grid, self.add_custom_command_action, 1, 0); button(grid, self.import_commands_action, 0, 1); button(grid, self.export_commands_action, 1, 1)

        view = new_page("View")
        grid = new_group(view, "Document View")
        button(grid, self.source_only_action, 0, 0); button(grid, self.split_view_action, 0, 1); button(grid, self.preview_only_action, 0, 2); button(grid, self.live_preview_action, 1, 0); button(grid, self.outline_action, 1, 1); button(grid, self.show_diagnostics_action, 1, 2)
        grid = new_group(view, "Print View")
        button(grid, self.fit_width_action, 0, 0); button(grid, self.fit_page_action, 0, 1); button(grid, self.zoom_out_action, 1, 0); button(grid, self.zoom_reset_action, 1, 1); button(grid, self.zoom_in_action, 1, 2); button(grid, self.continuous_action, 0, 2)
        grid = new_group(view, "Preferences")
        button(grid, self.line_numbers_action, 0, 0); button(grid, self.word_wrap_action, 1, 0); button(grid, self.source_theme_action, 0, 1); button(grid, self.library_position_action, 0, 2); button(grid, self.appmenu_only_action, 1, 2)
        self.engine_combo = QComboBox(self.ribbon)
        self.engine_combo.setMinimumWidth(110)
        self.engine_combo.setFixedHeight(RIBBON_BUTTON_SIZE)
        self.engine_combo.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)
        for engine in ENGINE_NAMES:
            self.engine_combo.addItem(engine)
        self.engine_combo.setToolTip("LaTeX compiler used by live preview and builds")
        self.engine_combo.currentTextChanged.connect(self._engine_changed)
        register_ribbon_surface(self.engine_combo)
        register_ribbon_height_source(self.engine_combo)
        engine_column = int(grid.property("texdillopad_next_column") or 0)
        grid.addWidget(self.engine_combo, 0, engine_column, 1, 1)
        grid.setProperty("texdillopad_next_column", engine_column + 1)

        help_page = new_page("Help")
        grid = new_group(help_page, "Help")
        button(grid, self.documentation_action, 0, 0); button(grid, self.shortcuts_action, 1, 0); button(grid, self.about_action, 0, 1)
        button(grid, self.runtime_dependencies_action, 0, 2)
        grid = new_group(help_page, "GitHub")
        button(grid, self.github_action, 0, 0); button(grid, self.issue_action, 1, 0)

        self.ribbon.currentChanged.connect(self._update_ribbon_height)
        self.ribbon.setCurrentIndex(1)
        QTimer.singleShot(0, self._update_ribbon_height)

    def _measure_ribbon_height(self) -> int:
        if not hasattr(self, "ribbon"):
            return 116
        tab_bar = self.ribbon.tabBar()
        tab_height = max(tab_bar.height(), tab_bar.sizeHint().height(), tab_bar.minimumSizeHint().height(), 1)
        current = self.ribbon.currentWidget()
        page_height = 0
        if isinstance(current, QScrollArea):
            body = current.widget()
            if body is not None:
                page_height = max(page_height, body.sizeHint().height(), body.minimumSizeHint().height())
            viewport = current.viewport()
            if viewport is not None:
                page_height = max(page_height, viewport.sizeHint().height(), viewport.minimumSizeHint().height())
            page_height += current.frameWidth() * 2
            hbar = current.horizontalScrollBar()
            if hbar is not None and hbar.isVisible():
                page_height += hbar.sizeHint().height()
        elif current is not None:
            page_height = max(page_height, current.sizeHint().height(), current.minimumSizeHint().height())
        margins = self.ribbon.contentsMargins()
        total = tab_height + page_height + margins.top() + margins.bottom() + 8
        return max(104, int(total))

    def _update_ribbon_height(self, _index: int | None = None) -> None:
        if not hasattr(self, "ribbon"):
            return
        height = self._measure_ribbon_height()
        self._ribbon_expanded_height = height
        self.ribbon.setMinimumHeight(height)
        self.ribbon.setMaximumHeight(height)
        self.ribbon.updateGeometry()

    def eventFilter(self, watched, event):
        ribbon = getattr(self, "ribbon", None)
        if ribbon is not None and watched is ribbon.tabBar():
            if event.type() == QEvent.Type.Wheel:
                delta = event.angleDelta().y() or event.angleDelta().x()
                if delta:
                    count = ribbon.count()
                    if count:
                        ribbon.setCurrentIndex((ribbon.currentIndex() + (-1 if delta > 0 else 1)) % count)
                        return True
            if event.type() in (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.LayoutRequest):
                QTimer.singleShot(0, self._update_ribbon_height)
        if bool(getattr(watched, 'property', lambda _name: False)("texdillopad_ribbon_surface")):
            if event.type() == QEvent.Type.Wheel and ribbon is not None:
                scroll = ribbon.currentWidget()
                if isinstance(scroll, RibbonScrollArea) and scroll.pan_from_wheel_event(event):
                    return True
        if watched in getattr(self, "ribbon_height_sources", []):
            if event.type() in (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.LayoutRequest):
                QTimer.singleShot(0, self._update_ribbon_height)
        return super().eventFilter(watched, event)

    def _apply_preferences(self) -> None:
        self.live_preview_action.setChecked(bool(self.preferences["live_preview"]))
        self.line_numbers_action.setChecked(bool(self.preferences["line_numbers"]))
        self.word_wrap_action.setChecked(bool(self.preferences["word_wrap"]))
        self.continuous_action.setChecked(bool(self.preferences["continuous_preview"]))
        self.outline_action.setChecked(bool(self.preferences["show_outline"]))
        self.editor.set_line_numbers_visible(self.line_numbers_action.isChecked())
        self.editor.set_word_wrap_enabled(self.word_wrap_action.isChecked())
        self.preview.set_continuous(self.continuous_action.isChecked())
        self.outline_dock.setVisible(self.outline_action.isChecked())
        self.splitter.setSizes(self.preferences.get("splitter_sizes", [520, 520]))
        self.set_engine(self.preferences.get("engine", "pdflatex"), save=False, schedule=False)
        self._apply_source_theme()
        self.set_view_mode(self.preferences.get("view_mode", "split"), save=False)
        position = self.preferences.get("command_library_sidebar_position", "disabled")
        for value, action in self.command_library_sidebar_actions.items():
            action.setChecked(value == position)
        self._apply_command_library_sidebar_position()
        self.set_toolbar_mode(self.preferences.get("toolbar_mode", "ribbon"), save=False)

    def set_toolbar_mode(self, mode: str, *, save: bool = True) -> None:
        """Switch between the normal tabbed Ribbon and AppMenu-only mode."""
        mode = "appmenu" if mode == "appmenu" else "ribbon"
        self.preferences["toolbar_mode"] = mode
        ribbon_visible = mode == "ribbon"
        self.ribbon_toolbar_action.setChecked(ribbon_visible)
        self.appmenu_only_action.setChecked(not ribbon_visible)
        if hasattr(self, "ribbon"):
            self.ribbon.setVisible(ribbon_visible)
            if ribbon_visible:
                QTimer.singleShot(0, self._update_ribbon_height)
        self._sync_menu_surface()
        if save:
            self._save_preferences()

    def _sync_menu_surface(self) -> None:
        # Qt reports whether the menu is exported to a native/global menu.
        # Hide only the local bar; never disable or force non-native menus.
        bar = self.menuBar()
        ribbon_visible = self.preferences.get("toolbar_mode") == "ribbon"
        bar.setVisible(not ribbon_visible or bar.isNativeMenuBar())
        bar.setEnabled(True)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        QTimer.singleShot(0, self._sync_menu_surface)

    # ---------- Document lifecycle ----------
    def _new_document(self, *, mark_modified: bool = True) -> None:
        return document_controller._new_document(self, mark_modified=mark_modified)

    def new_document(self) -> None:
        return document_controller.new_document(self)

    def new_window(self) -> None:
        window = TexdilloPadWindow()
        window.show()

    def open_dialog(self) -> None:
        return document_controller.open_dialog(self)

    def load_file(self, value: str | os.PathLike[str]) -> bool:
        return document_controller.load_file(self, value)

    def save(self) -> bool:
        return document_controller.save(self)

    def save_as(self) -> bool:
        return document_controller.save_as(self)

    def _missing_backing_choice(self, original: Path) -> str:
        return document_controller._missing_backing_choice(self, original)

    def _handle_missing_backing_file(self, original: Path) -> bool:
        return document_controller._handle_missing_backing_file(self, original)

    def _save_missing_version_as(self, original: Path) -> bool:
        return document_controller._save_missing_version_as(self, original)

    def _save_to(self, target: Path, *, external_check: bool = True, confirm_symlink: bool = False, expected_signature=UNSPECIFIED_SIGNATURE) -> bool:
        return document_controller._save_to(self, target, external_check=external_check, confirm_symlink=confirm_symlink, expected_signature=expected_signature)

    def rename_file(self) -> None:
        return document_controller.rename_file(self)

    def open_containing_folder(self) -> None:
        return document_controller.open_containing_folder(self)

    def save_and_exit(self) -> None:
        return document_controller.save_and_exit(self)

    def _maybe_save_changes(self) -> bool:
        return document_controller._maybe_save_changes(self)

    # ---------- Editing ----------
    def _on_text_changed(self) -> None:
        if self._loading or self._applying_source_theme:
            return
        self._character_count = len(self.editor.toPlainText())
        self.compile_state.edit()
        self._refresh_compile_ui()
        self._update_cursor_status()
        self._update_action_state()
        self.outline_timer.start()
        self._schedule_live_preview()

    def editor_undo(self): self.editor.undo()
    def editor_redo(self): self.editor.redo()
    def editor_cut(self): self.editor.cut()
    def editor_copy(self): self.editor.copy()
    def editor_paste(self): self.editor.paste()
    def editor_select_all(self): self.editor.selectAll()
    def editor_duplicate(self): self.editor.duplicate_current_line_or_selection()
    def editor_toggle_comment(self): self.editor.toggle_comment()

    def insert_template(self, template: str) -> None:
        """Insert a marker-based snippet and place the Qt cursor exactly."""
        cursor = self.editor.textCursor()
        selected = cursor.selectedText().replace("\u2029", "\n")
        start = cursor.selectionStart()
        try:
            rendered, caret_python = render_cursor_template(template, selected, remaining_bytes=utf8_size(self.editor.toPlainText()) - utf8_size(selected))
        except ValueError as error:
            show_message(self, QMessageBox.Icon.Warning, "Insertion Rejected", str(error))
            return
        caret_utf16 = python_index_to_utf16(rendered, caret_python)
        cursor.beginEditBlock()
        cursor.insertText(rendered)
        cursor.setPosition(start + caret_utf16)
        cursor.endEditBlock()
        self.editor.setTextCursor(cursor)
        self.editor.setFocus()

    def insert_command(self, before: str, after: str, *, cursor_back: int = 0) -> None:
        cursor = self.editor.textCursor()
        selected = cursor.selectedText().replace("\u2029", "\n")
        if not self._check_literal_insertion(cursor, utf8_size(before) + utf8_size(selected) + utf8_size(after)):
            return
        cursor.beginEditBlock()
        cursor.insertText(before + selected + after)
        if not selected:
            steps = len(after) + int(cursor_back)
            if steps:
                cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.MoveAnchor, steps)
        cursor.endEditBlock()
        self.editor.setTextCursor(cursor)
        self.editor.setFocus()

    def _check_literal_insertion(self, cursor, size: int) -> bool:
        try:
            selected = cursor.selectedText().replace("\u2029", "\n")
            check_insertion_size(size, utf8_size(self.editor.toPlainText()) - utf8_size(selected))
        except ValueError as error:
            show_message(self, QMessageBox.Icon.Warning, "Insertion Rejected", str(error))
            return False
        return True

    def insert_environment(self, name: str, body: str = "") -> None:
        cursor = self.editor.textCursor()
        selected = cursor.selectedText().replace("\u2029", "\n") or body
        before, after = f"\\begin{{{name}}}\n", f"\n\\end{{{name}}}"
        if not self._check_literal_insertion(cursor, utf8_size(before) + utf8_size(selected) + utf8_size(after)):
            return
        cursor.insertText(before + selected + after)
        if not selected.strip():
            cursor.movePosition(QTextCursor.MoveOperation.Up)
        self.editor.setTextCursor(cursor)

    def insert_figure(self) -> None:
        text = "\\begin{figure}[htbp]\n    \\centering\n    \\includegraphics[width=0.8\\linewidth]{image-file}\n    \\caption{Caption}\n    \\label{fig:label}\n\\end{figure}\n"
        cursor = self.editor.textCursor()
        if self._check_literal_insertion(cursor, utf8_size(text)):
            cursor.insertText(text)

    def insert_table(self) -> None:
        text = "\\begin{table}[htbp]\n    \\centering\n    \\begin{tabular}{ll}\n        A & B \\\\\n        C & D \\\\\n    \\end{tabular}\n    \\caption{Caption}\n    \\label{tab:label}\n\\end{table}\n"
        cursor = self.editor.textCursor()
        if self._check_literal_insertion(cursor, utf8_size(text)):
            cursor.insertText(text)


    # ---------- Command Library ----------
    def current_source_language(self) -> str:
        return "bib" if self.file_path is not None and self.file_path.suffix.lower() == ".bib" else "latex"

    def command_specs(self) -> list[CommandSpec]:
        return library_controller.command_specs(self)

    def command_spec_for_key(self, key: str | None) -> CommandSpec | None:
        return library_controller.command_spec_for_key(self, key)

    def insert_library_command(self, key: str) -> bool:
        return library_controller.insert_library_command(self, key)

    def _sync_command_preferences_from_store(self) -> bool:
        return library_controller._sync_command_preferences_from_store(self)

    def apply_committed_library(self, latest) -> None:
        return library_controller.apply_committed_library(self, latest)

    def review_invalid_commands(self) -> None:
        return library_controller.review_invalid_commands(self)

    def toggle_command_favourite(self, key: str) -> None:
        return library_controller.toggle_command_favourite(self, key)

    def add_custom_command(self) -> bool:
        return library_controller.add_custom_command(self)

    def edit_custom_command(self, key: str) -> bool:
        return library_controller.edit_custom_command(self, key)

    def remove_custom_command(self, key: str) -> bool:
        return library_controller.remove_custom_command(self, key)

    def _refresh_command_library_views(self) -> None:
        return library_controller._refresh_command_library_views(self)

    def show_command_library(self) -> None:
        return library_controller.show_command_library(self)

    def toggle_command_library_visibility(self) -> None:
        """Toggle the Library according to the saved Left/Right/Floating placement."""
        position = self.preferences.get("command_library_sidebar_position", "disabled")
        if position == "disabled":
            if self.command_library_dialog is not None and self.command_library_dialog.isVisible():
                self.command_library_dialog.close()
            else:
                self.show_command_library()
            return
        self.set_command_library_sidebar_hidden(not self._command_library_sidebar_shortcut_hidden)

    def set_command_library_sidebar_position(self, position: str) -> None:
        if position not in {"disabled", "left", "right"}:
            return
        self.preferences["command_library_sidebar_position"] = position
        self._command_library_sidebar_shortcut_hidden = False
        for value, action in self.command_library_sidebar_actions.items():
            action.blockSignals(True)
            action.setChecked(value == position)
            action.blockSignals(False)
        self._apply_command_library_sidebar_position()
        self._save_preferences()

    def close_command_library_sidebar(self) -> None:
        """Transiently hide a configured sidebar without changing its saved placement."""
        self.set_command_library_sidebar_hidden(True)

    def set_command_library_sidebar_hidden(self, hidden: bool) -> None:
        position = self.preferences.get("command_library_sidebar_position", "disabled")
        if position == "disabled":
            return
        self._command_library_sidebar_shortcut_hidden = bool(hidden)
        self._apply_command_library_sidebar_position()

    def _command_library_splitter_moved(self, _position: int, _index: int) -> None:
        position = self.preferences.get("command_library_sidebar_position", "disabled")
        if position not in {"left", "right"} or self._command_library_sidebar_shortcut_hidden:
            return
        sizes = self.workspace_splitter.sizes()
        if len(sizes) != 2:
            return
        sidebar_index = 0 if position == "left" else 1
        width = sizes[sidebar_index]
        if width >= 220:
            self.preferences["command_library_sidebar_width"] = min(800, width)

    def _apply_command_library_sidebar_position(self) -> None:
        position = self.preferences.get("command_library_sidebar_position", "disabled")
        sidebar = self.command_library_sidebar
        document = self.splitter
        if position == "disabled" or self._command_library_sidebar_shortcut_hidden:
            sidebar.hide()
            return

        width = self.preferences.get("command_library_sidebar_width", 300)
        width = max(220, min(800, int(width) if isinstance(width, int) else 300))
        total = max(self.workspace_splitter.width(), width + 360)
        sidebar_width = min(width, max(220, total - 360))
        document_width = max(360, total - sidebar_width)

        if position == "left":
            self.workspace_splitter.insertWidget(0, sidebar)
            self.workspace_splitter.insertWidget(1, document)
            self.workspace_splitter.setStretchFactor(0, 0)
            self.workspace_splitter.setStretchFactor(1, 1)
            self.workspace_splitter.setSizes([sidebar_width, document_width])
        else:
            self.workspace_splitter.insertWidget(0, document)
            self.workspace_splitter.insertWidget(1, sidebar)
            self.workspace_splitter.setStretchFactor(0, 1)
            self.workspace_splitter.setStretchFactor(1, 0)
            self.workspace_splitter.setSizes([document_width, sidebar_width])
        sidebar.show()
        sidebar.refresh()

    def import_commands(self) -> bool:
        return library_controller.import_commands(self)

    def export_commands(self) -> bool:
        return library_controller.export_commands(self)

    # ---------- Search ----------
    def show_find(self) -> None:
        self.find_bar.show()
        if self.editor.textCursor().hasSelection():
            selected = self.editor.textCursor().selectedText()
            if "\u2029" not in selected and len(selected) <= 1024:
                self.find_edit.setText(selected)
        self.find_edit.setFocus()
        self.find_edit.selectAll()

    def _find_text_changed(self, text: str) -> None:
        self.find_counter.setText("—" if text[:1024] else "0/0")

    def _find(self, backward: bool = False) -> None:
        query = self.find_edit.text()
        if not query:
            return
        flags = QTextDocument.FindFlag.FindBackward if backward else QTextDocument.FindFlag(0)
        found = self.editor.find(query, flags)
        if not found:
            cursor = self.editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End if backward else QTextCursor.MoveOperation.Start)
            self.editor.setTextCursor(cursor)
            found = self.editor.find(query, flags)
        self.find_counter.setText("Found" if found else "0/0")

    def find_next(self): self._find(False)
    def find_previous(self): self._find(True)

    def _prompt_replace_terms(self, title: str) -> tuple[str, str] | None:
        find, ok = QInputDialog.getText(self, app_dialog_title(title), "Find:", text=self.find_edit.text())
        if not ok or not find:
            return None
        replacement, ok = QInputDialog.getText(self, app_dialog_title(title), "Replace with:")
        if not ok:
            return None
        self.find_edit.setText(find)
        return find, replacement

    def _next_replace_match(self, query: str) -> QTextCursor:
        document = self.editor.document()
        current = self.editor.textCursor()
        if current.hasSelection() and current.selectedText().replace("\u2029", "\n") == query:
            return current
        match = document.find(query, current)
        if match.isNull():
            start = QTextCursor(document)
            start.movePosition(QTextCursor.MoveOperation.Start)
            match = document.find(query, start)
        return match

    def replace_text(self) -> None:
        terms = self._prompt_replace_terms("Replace")
        if terms is None:
            return
        find, replacement = terms
        match = self._next_replace_match(find)
        if match.isNull():
            self.statusBar().showMessage("No matching text found.", 2500)
            return
        match.beginEditBlock()
        match.insertText(replacement)
        match.endEditBlock()
        next_match = self.editor.document().find(find, match)
        self.editor.setTextCursor(next_match if not next_match.isNull() else match)
        self.editor.setFocus()
        self.statusBar().showMessage("Replaced 1 occurrence.", 2500)

    def replace_all_text(self) -> None:
        terms = self._prompt_replace_terms("Replace All")
        if terms is None:
            return
        find, replacement = terms
        document = self.editor.document()
        search_from = QTextCursor(document)
        edit_group = QTextCursor(document)
        edit_group.beginEditBlock()
        count = 0
        last_cursor: QTextCursor | None = None
        while True:
            match = document.find(find, search_from)
            if match.isNull():
                break
            match.insertText(replacement)
            last_cursor = QTextCursor(match)
            search_from = QTextCursor(match)
            count += 1
        edit_group.endEditBlock()
        if last_cursor is not None:
            self.editor.setTextCursor(last_cursor)
            self.editor.setFocus()
        self.statusBar().showMessage(f"Replaced {count} occurrence(s).", 3000)

    def go_to_line(self) -> None:
        line, ok = QInputDialog.getInt(self, app_dialog_title("Go To Line"), "Line number:", self.editor.textCursor().blockNumber() + 1, 1, max(1, self.editor.blockCount()))
        if ok:
            self.editor.go_to_line(line)

    # ---------- Outline ----------
    def _rebuild_outline(self) -> None:
        import re
        self.outline_tree.clear()
        pattern = re.compile(r"^\s*\\(part|chapter|section|subsection|subsubsection)\*?\s*\{([^{}]*)\}")
        levels = {"part": 0, "chapter": 0, "section": 1, "subsection": 2, "subsubsection": 3}
        parents: dict[int, QTreeWidgetItem] = {}
        for index, line in enumerate(self.editor.toPlainText().splitlines(), start=1):
            match = pattern.match(line)
            if not match:
                continue
            kind, title = match.groups()
            level = levels[kind]
            item = QTreeWidgetItem([title.strip() or f"({kind})"])
            item.setData(0, Qt.ItemDataRole.UserRole, index)
            parent = None
            for parent_level in range(level - 1, -1, -1):
                if parent_level in parents:
                    parent = parents[parent_level]
                    break
            if parent is None:
                self.outline_tree.addTopLevelItem(item)
            else:
                parent.addChild(item)
            parents[level] = item
            for deeper in [key for key in parents if key > level]:
                parents.pop(deeper, None)
        self.outline_tree.expandAll()

    def _outline_activated(self, item: QTreeWidgetItem, _column: int = 0) -> None:
        line = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(line, int):
            self.editor.go_to_line(line)
            if self.preferences["view_mode"] == "preview":
                self.set_view_mode("split")
            self.editor.setFocus()

    # ---------- Build / live preview ----------
    def refresh_runtime_dependencies(self, *, resume: bool = True) -> None:
        selected = self.preferences.get("engine", "pdflatex")
        was_found = selected in self._runtime_tools
        self._runtime_tools = find_tools()
        warning = self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxWarning)
        for engine, action in self.engine_actions.items():
            path = self._runtime_tools.get(engine)
            label = TOOL_LABELS[engine]
            action.setText(label if path else f"{label} (not installed)")
            action.setToolTip(path or "Not installed — open Runtime Dependencies to install.")
            action.setIcon(QIcon() if path else warning)
            index = self.engine_combo.findText(engine)
            if index >= 0:
                self.engine_combo.setItemIcon(index, QIcon() if path else warning)
                self.engine_combo.setItemData(index, path or "Not installed", Qt.ItemDataRole.ToolTipRole)
        self._update_runtime_indicator()
        if resume and not was_found and selected in self._runtime_tools:
            self._schedule_live_preview(force=True)

    def _update_runtime_indicator(self) -> None:
        missing = [TOOL_LABELS[name] for name in TOOL_NAMES if name not in self._runtime_tools]
        selected = self.preferences.get("engine", "pdflatex")
        self.runtime_button.setVisible(bool(missing))
        self.runtime_button.setText("Install TeX Tools…" if selected not in self._runtime_tools else "Missing TeX Tools…")
        self.runtime_button.setToolTip("Missing: " + ", ".join(missing) if missing else "")
        path = self._runtime_tools.get(selected)
        self.engine_combo.setToolTip(path or "Selected TeX engine is not installed. Open Runtime Dependencies.")

    @staticmethod
    def _runtime_setup_busy() -> bool:
        return any(w._runtime_dialog is not None and w._runtime_dialog.busy for w in OPEN_WINDOWS)

    @staticmethod
    def _can_install_runtime() -> bool:
        return not any(w.compiler.is_running() or w.compile_state.active is not None
                       or w.compile_state.pending is not None
                       for w in OPEN_WINDOWS if not w._closing)

    def _runtime_setup_changed(self, busy: bool) -> None:
        for window in tuple(OPEN_WINDOWS):
            if window._closing:
                continue
            if busy:
                window.live_timer.stop()
            else:
                window.refresh_runtime_dependencies()
                window._schedule_live_preview(force=True)

    def _runtime_refreshed(self) -> None:
        for window in tuple(OPEN_WINDOWS):
            if not window._closing:
                window.refresh_runtime_dependencies()

    def show_runtime_dependencies(self) -> None:
        if self._runtime_dialog is None:
            self._runtime_dialog = RuntimeDependenciesDialog(self, can_install=self._can_install_runtime)
            self._runtime_dialog.refreshed.connect(self._runtime_refreshed)
            self._runtime_dialog.busy_changed.connect(self._runtime_setup_changed)
        if not self._runtime_dialog.busy:
            self._runtime_dialog.refresh()
        self._runtime_dialog.show()
        self._runtime_dialog.raise_()
        self._runtime_dialog.activateWindow()

    def _engine_changed(self, engine: str) -> None:
        self.set_engine(engine)

    def set_engine(self, engine: str, *, save: bool = True, schedule: bool = True) -> None:
        """Set the canonical TeX engine and keep menu/Ribbon controls in sync."""
        if engine not in ENGINE_NAMES:
            return
        changed = self.preferences.get("engine") != engine
        self.preferences["engine"] = engine

        action = self.engine_actions.get(engine) if hasattr(self, "engine_actions") else None
        if action is not None and not action.isChecked():
            action.setChecked(True)

        if hasattr(self, "engine_combo") and self.engine_combo.currentText() != engine:
            blocker = QSignalBlocker(self.engine_combo)
            index = self.engine_combo.findText(engine)
            if index >= 0:
                self.engine_combo.setCurrentIndex(index)
            del blocker

        self._update_runtime_indicator()
        if save and changed:
            self._save_preferences()
        if schedule and changed:
            self._invalidate_compile_context()

    def _schedule_live_preview(self, *, force: bool = False) -> None:
        if self._closing or self._loading or not self.live_preview_action.isChecked() or self.preferences.get("view_mode") == "source":
            return
        if self.file_path and self.file_path.suffix.lower() != ".tex":
            return
        if self.preferences.get("engine", "pdflatex") not in self._runtime_tools or self._runtime_setup_busy():
            return
        self.live_timer.start(150 if force else int(self.preferences.get("live_delay_ms", 850)))

    def _live_allowed(self) -> bool:
        return (not self._closing and not self._loading and self.live_preview_action.isChecked()
                and self.preferences.get("view_mode") != "source" and self._is_compilable()
                and self.preferences.get("engine", "pdflatex") in self._runtime_tools
                and not self._runtime_setup_busy())

    def _is_compilable(self) -> bool:
        return self.file_path is None or self.file_path.suffix.lower() == ".tex"

    def _cleanup_preview_store(self) -> None:
        self.preview_store.retain(self.preview.current_path(), protected=self.preview.protected_paths())

    def _reset_compile_document(self) -> None:
        self.live_timer.stop()
        self.pending_timer.stop()
        self._candidate_log = ""
        self.compile_state.replace_document()
        self.preview.clear()
        self.compiler.stop()
        self._cleanup_preview_store()
        self._refresh_compile_ui()

    def _invalidate_compile_context(self) -> None:
        self.live_timer.stop()
        compilable = self._is_compilable()
        self.compile_state.change_context(compilable=compilable)
        self._candidate_log = ""
        self.preview.cancel_candidate()
        if not compilable:
            self.preview.clear()
        self.compiler.stop()
        self._cleanup_preview_store()
        self._refresh_compile_ui()
        self._schedule_live_preview(force=True)
        self._schedule_pending()

    def _run_live_preview(self) -> None:
        if self._live_allowed():
            self.compile_document(full=False, force=False)

    def request_manual_compile(self, *, full: bool) -> None:
        if self._is_compilable() and not self._closing and not self._runtime_setup_busy():
            self.refresh_runtime_dependencies(resume=False)
            if self.preferences.get("engine", "pdflatex") not in self._runtime_tools:
                self.show_runtime_dependencies()
                return
        self.compile_document(full=full, force=True)

    def compile_document(self, *, full: bool, force: bool) -> None:
        if self._closing:
            return
        if not self._is_compilable():
            if force:
                show_message(self, QMessageBox.Icon.Information, "Compile", "Only .tex documents can be compiled. .sty, .cls and .bib files remain editable source files.")
            return
        if self._runtime_setup_busy():
            return
        if force:
            self.refresh_runtime_dependencies(resume=False)
        kind = RequestKind.FULL if full else RequestKind.COMPILE if force else RequestKind.LIVE
        if kind == RequestKind.LIVE and not self._live_allowed():
            return
        if self.compile_state.active is not None or self.compiler.is_running():
            self.compile_state.queue(kind)
            self.statusBar().showMessage("Compilation queued.", 2500)
            return
        if self.compile_state.pending is not None:
            self.compile_state.queue(kind)
            kind = self.compile_state.take_pending(live_allowed=self._live_allowed())
            if kind is None:
                return
            full, force = kind == RequestKind.FULL, kind != RequestKind.LIVE
        if kind == RequestKind.LIVE and self.compile_state.freshness == "Current" and self.compile_state.build_state == "Succeeded" and self.preview.is_ready():
            return
        self.live_timer.stop()
        text = self.editor.toPlainText()
        engine = self.preferences.get("engine", "pdflatex")
        request = self.compile_state.start(text, self.file_path, engine, kind, encoding=self.file_encoding, bom=self.file_bom, newline=self.file_newline)
        self._refresh_compile_ui()
        started = self.compiler.compile_snapshot(text, self.file_path, engine=engine, full=full, force=force, request=request)
        if not started:
            self.compile_state.finish(request, "Failed", "Compiler could not start.")
            self._refresh_compile_ui()
            self._schedule_pending()

    def _compile_started(self, engine: str, full: bool) -> None:
        self._refresh_compile_ui()

    def _compile_finished(self, request, success: bool, pdf_path: str, log: str, cancelled: bool) -> None:
        if self._closing:
            return
        if not self.compile_state.owns(request):
            self._schedule_pending()
            return
        if cancelled or not success:
            self._finish_build(request, "Stopped" if cancelled else "Failed", log)
            return
        if not self.compile_state.matches(request):
            self._finish_build(request, "Obsolete", log)
            return
        try:
            candidate = self.preview_store.stage(Path(pdf_path), request.request_id)
        except OSError as error:
            self._finish_build(request, "PDF load failed", log + f"\n{error}")
            return
        self._candidate_log = log
        loaded, error = self.preview.load_pdf(candidate, token=request,
            validator=lambda token: self.compile_state.owns(token) and self.compile_state.matches(token) and not self._closing)
        if not loaded:
            self._finish_build(request, "PDF load failed", log + f"\n{error}")

    def _candidate_finished(self, request, success: bool, error: str) -> None:
        if self._closing or not self.compile_state.owns(request):
            return
        log = self._candidate_log
        self._candidate_log = ""
        state = "Succeeded" if success else "Obsolete" if not self.compile_state.matches(request) else "PDF load failed"
        self._finish_build(request, state, log + (f"\n{error}" if error else ""), accepted=success,
                           warning=self.compiler.warning_for(request) if success else "")

    def _finish_build(self, request, state: str, log: str, *, accepted: bool = False, warning: str = "") -> None:
        if self.compile_state.finish(request, state, log, accepted=accepted, warning=warning):
            self._cleanup_preview_store()
            self._refresh_compile_ui()
            self._schedule_pending()

    def _schedule_pending(self) -> None:
        if not self._closing and self.compile_state.pending is not None:
            self.pending_timer.start(0)

    def _dispatch_pending(self) -> None:
        if self._closing or self.compiler.is_running() or self.compile_state.active is not None:
            return
        kind = self.compile_state.take_pending(live_allowed=self._live_allowed())
        if kind is not None:
            self.compile_document(full=kind == RequestKind.FULL, force=kind != RequestKind.LIVE)

    def stop_compile(self) -> None:
        self.live_timer.stop()
        self.compile_state.pending = None
        request = self.compile_state.active
        if self.compiler.is_running():
            self.compiler.stop()
        elif request is not None:
            self.preview.cancel_candidate()
            self._finish_build(request, "Stopped", self._candidate_log + "\nCompilation stopped.")
            self._candidate_log = ""
        self._refresh_compile_ui()

    def _refresh_compile_ui(self) -> None:
        state = self.compile_state
        freshness = state.freshness
        labels = {"Idle": f"Preview {freshness.lower()}",
                  "Building": "Full build…" if state.active and state.active.full else "Compiling…",
                  "Succeeded": successful_build_label(state.record.warning if state.record else "") if state.accepted and state.accepted.full else "Preview current",
                  "Failed": "Build failed", "Stopped": "Compilation stopped",
                  "Obsolete": "Build obsolete", "PDF load failed": "PDF load failed"}
        label = labels[state.build_state]
        if state.build_state in {"Failed", "PDF load failed"}:
            label += " — previous preview retained" if state.accepted else " — no preview available"
        if freshness == "Stale" and label != "Preview stale":
            label = ("Preview stale" if state.build_state == "Succeeded" else label + " · Preview stale")
        self._set_compile_status(label)
        self._refresh_diagnostics()
        self._update_action_state()

    def _set_compile_status(self, text: str) -> None:
        self.compile_label.setText(text)

    def _refresh_diagnostics(self) -> None:
        record = self.compile_state.record
        current = bool(record and self.compile_state.matches(record.request))
        for pane in (self.diagnostics_dialog, self._detached_diagnostics):
            if pane is not None:
                pane.set_record(self.file_path, record, current=current)

    def _diagnostics_closed(self) -> None:
        self.toggle_diagnostics(False)

    def _ensure_detached_diagnostics(self) -> DiagnosticsPanel:
        if self._detached_diagnostics is None:
            pane = DiagnosticsPanel(None)
            pane.setWindowFlag(Qt.WindowType.Window, True)
            pane.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
            pane.setWindowIcon(self.windowIcon())
            pane.resize(800, 420)
            pane.presentation_button.setText("Attach")
            pane.closed.connect(self._diagnostics_closed)
            pane.presentation_requested.connect(self._switch_diagnostics_presentation)
            # Reuse the same window-scoped action; no second F4 in either window.
            pane.addAction(self.show_diagnostics_action)
            pane.apply_scheme(self.editor._scheme)
            self._detached_diagnostics = pane
        return self._detached_diagnostics

    def _switch_diagnostics_presentation(self) -> None:
        if self._closing or self.diagnostics_dialog is None or not self.show_diagnostics_action.isChecked():
            return
        source = self._detached_diagnostics if self._diagnostics_detached else self.diagnostics_dialog
        destination = self.diagnostics_dialog if self._diagnostics_detached else self._ensure_detached_diagnostics()
        self._refresh_diagnostics()
        self.toggle_diagnostics(False)
        self._diagnostics_detached = not self._diagnostics_detached
        self.toggle_diagnostics(True)
        if source is not None:
            destination.copy_view_from(source)

    def toggle_diagnostics(self, checked: bool) -> None:
        pane = self.diagnostics_dialog
        if self._closing or pane is None:
            return
        self.show_diagnostics_action.setChecked(checked)
        if checked:
            self._refresh_diagnostics()
            if self._diagnostics_detached:
                if self._detached_diagnostics is not None:
                    self._detached_diagnostics.show()
            elif pane.isHidden():
                pane.show()
                available = max(1, self.diagnostics_splitter.height() - self.diagnostics_splitter.handleWidth())
                bottom = min(self._diagnostics_height, max(1, available - 1))
                self.diagnostics_splitter.setSizes([max(1, available - bottom), bottom])
        else:
            if not pane.isHidden():
                sizes = self.diagnostics_splitter.sizes()
                if len(sizes) == 2 and sizes[1] > 0:
                    self._diagnostics_height = sizes[1]
                pane.hide()
            if self._detached_diagnostics is not None:
                self._detached_diagnostics.hide()

    def toggle_live_preview(self, checked: bool) -> None:
        self.preferences["live_preview"] = bool(checked)
        self._save_preferences()
        if checked:
            self._schedule_live_preview(force=True)
        else:
            self.live_timer.stop()
            if self.compile_state.pending == RequestKind.LIVE:
                self.compile_state.pending = None

    # ---------- Preview / printing ----------
    def _confirm_preview_output(self, action: str) -> bool:
        if not self.preview.is_ready():
            return False
        if self.compile_state.freshness != "Stale":
            return True
        return confirm_message(self, "Preview Out of Date", f"The displayed PDF was generated from an earlier source revision or compilation context.\n\n{action} the last successfully compiled PDF anyway?")

    def _preview_output_stamp(self):
        state = self.compile_state
        return state.document_id, state.context, state.revision

    def _output_still_valid(self, source: Path, stamp) -> bool:
        return (not self._closing and self.preview.current_path() == source
                and self.preview.is_ready() and source.is_file()
                and self._preview_output_stamp() == stamp)

    def export_pdf(self) -> None:
        source = self.preview.current_path()
        if not self.preview.is_ready() or source is None or not source.is_file():
            show_message(self, QMessageBox.Icon.Information, "Export PDF", "Compile the document successfully before exporting its PDF.")
            return
        stamp = self._preview_output_stamp()
        with self.preview_store.lease(source):
            self._export_leased_pdf(source, stamp)

    def _export_leased_pdf(self, source: Path, stamp) -> None:
        if not self._confirm_preview_output("Export"):
            return
        if not self._output_still_valid(source, stamp):
            if not self._closing:
                show_message(self, QMessageBox.Icon.Information, "Export PDF", "The preview changed during export. Please retry.")
            return
        suggested = (self.file_path.with_suffix(".pdf") if self.file_path else Path.home() / "Untitled.pdf")
        path, _ = QFileDialog.getSaveFileName(self, app_dialog_title("Export Compiled PDF"), str(suggested), "PDF Document (*.pdf)")
        if not path:
            return
        if self._closing:
            return
        target = Path(path)
        if target.suffix.lower() != ".pdf": target = target.with_suffix(".pdf")
        try:
            destination_identity = pdf_destination_identity(target, protected_root=self.preview_store.root)
        except OSError as error:
            show_message(self, QMessageBox.Icon.Critical, "Export Failed", str(error))
            return
        if destination_identity.file_identity is not None and not confirm_message(self, "Replace PDF", f"Replace the existing PDF?\n\n{target}"):
            return
        if not self._output_still_valid(source, stamp):
            if not self._closing:
                show_message(self, QMessageBox.Icon.Information, "Export PDF", "The preview changed during export. Please retry.")
            return
        try:
            atomic_export_pdf(source, target, expected=destination_identity, protected_root=self.preview_store.root,
                              still_valid=lambda: self._output_still_valid(source, stamp))
        except ExportCommittedError as error:
            show_message(self, QMessageBox.Icon.Warning, "Export Durability Warning", str(error))
            return
        except OSError as error:
            show_message(self, QMessageBox.Icon.Critical, "Export Failed", str(error))
            return
        self.statusBar().showMessage(f"Exported {target.name}", 3000)

    def print_document(self) -> None:
        if not self.preview.is_ready():
            show_message(self, QMessageBox.Icon.Information, "Print", "Compile the document successfully before printing.")
            return
        source = self.preview.current_path()
        if source is None:
            return
        stamp = self._preview_output_stamp()
        with self.preview_store.lease(source):
            self._print_leased_pdf(source, stamp)

    def _print_leased_pdf(self, source: Path, stamp) -> None:
        if not self._confirm_preview_output("Print"):
            return
        if not self._output_still_valid(source, stamp):
            if not self._closing:
                show_message(self, QMessageBox.Icon.Information, "Print", "The preview changed during printing. Please retry.")
            return
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        if self.preview.document is not None:
            printer.setFromTo(1, self.preview.document.pageCount())
        dialog = QPrintDialog(printer, self)
        dialog.setWindowTitle(app_dialog_title("Print"))
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if not self._output_still_valid(source, stamp):
            if not self._closing:
                show_message(self, QMessageBox.Icon.Information, "Print", "The preview changed during printing. Please retry.")
            return
        ok, error = self.preview.render_to_printer(printer)
        if not ok:
            output = printer.outputFileName()
            try:
                if output and os.path.isfile(output) and os.path.getsize(output) == 0:
                    os.remove(output)
            except OSError:
                pass
            if not self._closing:
                show_message(self, QMessageBox.Icon.Critical, "Print Failed", error)

    def preview_fit_width(self): self.preview.fit_width()
    def preview_fit_page(self): self.preview.fit_page()
    def preview_actual_size(self): self.preview.actual_size()
    def preview_page_step(self, amount: int): self.preview.page_step(amount)

    # ---------- View ----------
    def set_view_mode(self, mode: str, *, save: bool = True) -> None:
        if mode not in {"source", "split", "preview"}: mode = "split"
        self.preferences["view_mode"] = mode
        source_visible = mode in {"source", "split"}
        preview_visible = mode in {"preview", "split"}
        if self.source_container.isHidden() == source_visible:
            self.source_container.setVisible(source_visible)
        if self.preview_container.isHidden() == preview_visible:
            self.preview_container.setVisible(preview_visible)
        self.source_only_action.setChecked(mode == "source")
        self.split_view_action.setChecked(mode == "split")
        self.preview_only_action.setChecked(mode == "preview")
        if mode != "source":
            self._schedule_live_preview(force=True)
        else:
            self.live_timer.stop()
        if save: self._save_preferences()

    def toggle_line_numbers(self, checked: bool) -> None:
        self.preferences["line_numbers"] = bool(checked); self.editor.set_line_numbers_visible(checked); self._save_preferences()

    def toggle_word_wrap(self, checked: bool) -> None:
        self.preferences["word_wrap"] = bool(checked); self.editor.set_word_wrap_enabled(checked); self._save_preferences()

    def toggle_continuous(self, checked: bool) -> None:
        self.preferences["continuous_preview"] = bool(checked); self.preview.set_continuous(checked); self._save_preferences()

    def toggle_outline(self, checked: bool) -> None:
        self.preferences["show_outline"] = bool(checked); self.outline_dock.setVisible(checked); self._save_preferences()
        if checked: self._rebuild_outline()

    def _outline_visibility_changed(self, visible: bool) -> None:
        self.outline_action.setChecked(visible)
        self.preferences["show_outline"] = bool(visible)

    def choose_source_theme(self) -> None:
        options = ["System", "Dark", "Light"]
        current = self.preferences.get("source_theme", "system").capitalize()
        choice, ok = QInputDialog.getItem(self, app_dialog_title("Editing Field Theme"), "Source editing field:", options, max(0, options.index(current) if current in options else 0), False)
        if ok:
            self.preferences["source_theme"] = choice.lower(); self._apply_source_theme(); self._save_preferences()

    def choose_command_library_position(self) -> None:
        labels = {
            "left": "Left Sidebar",
            "right": "Right Sidebar",
            "disabled": "Floating Only",
        }
        values = ["left", "right", "disabled"]
        options = [labels[value] for value in values]
        current_value = self.preferences.get("command_library_sidebar_position", "disabled")
        current_index = values.index(current_value) if current_value in values else 2
        choice, ok = QInputDialog.getItem(
            self,
            app_dialog_title("Command Library Position"),
            "Command Library:",
            options,
            current_index,
            False,
        )
        if ok:
            self.set_command_library_sidebar_position(values[options.index(choice)])

    def _queue_source_theme(self, *_args) -> None:
        if (not self._closing and not self._applying_source_theme
                and hasattr(self, "editor")
                and self.preferences.get("source_theme", "system") == "system"):
            self.source_theme_timer.start(0)

    def _apply_source_theme(self) -> None:
        if self._closing or self._applying_source_theme:
            return
        theme = self.preferences.get("source_theme", "system")
        if theme == "system":
            base = self.palette().color(self.backgroundRole())
            theme = "dark" if base.lightness() < 128 else "light"
        self._applying_source_theme = True
        try:
            if theme != self.editor._scheme:
                self.editor.apply_scheme(theme)
            if self.diagnostics_dialog is not None:
                self.diagnostics_dialog.apply_scheme(theme)
            if self._detached_diagnostics is not None:
                self._detached_diagnostics.apply_scheme(theme)
        finally:
            self._applying_source_theme = False

    def changeEvent(self, event) -> None:  # noqa: N802
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.StyleChange, QEvent.Type.ApplicationPaletteChange):
            if hasattr(self, "source_theme_timer"):
                self._queue_source_theme()
            self._refresh_action_icons()
            if hasattr(self, "ribbon_buttons"):
                for button in self.ribbon_buttons:
                    default = button.defaultAction()
                    if default is not None and not default.icon().isNull():
                        button.setIcon(default.icon())
        super().changeEvent(event)

    # ---------- Status / state ----------
    def _update_cursor_status(self) -> None:
        cursor = self.editor.textCursor()
        total_lines = max(1, self.editor.blockCount())
        block_text = cursor.block().text()
        python_column = utf16_index_to_python(block_text, cursor.positionInBlock())
        self.counter_label.setText(f"Ln: {cursor.blockNumber()+1}/{total_lines}, Col: {python_column+1}, Char: {self._character_count}")

    def _preview_page_changed(self, current: int, total: int) -> None:
        self.page_label.setText(f"Page: {current}/{total}" if total else "Page: —")

    def _update_title(self) -> None:
        name = self.file_path.name if self.file_path else "Untitled.tex"
        marker = "*" if self.editor.is_modified() else ""
        self.setWindowTitle(f"{marker}{name} — {APP_NAME}")
        self.path_label.setText(str(self.file_path) if self.file_path else "Untitled.tex")
        self.path_label.setToolTip("<qt>" + html.escape(str(self.file_path) if self.file_path else "Untitled.tex") + "</qt>")
        self._refresh_diagnostics()

    def _update_action_state(self) -> None:
        latex = self.current_source_language() == "latex"
        for action in self.latex_insert_actions:
            action.setEnabled(latex)
        is_tex = self.file_path is None or self.file_path.suffix.lower() == ".tex"
        running = self.compiler.is_running() or self.compile_state.active is not None
        self.quick_compile_action.setEnabled(is_tex)
        self.full_compile_action.setEnabled(is_tex)
        self.stop_compile_action.setEnabled(running)
        ready = self.preview.is_ready()
        self.print_action.setEnabled(ready)
        self.export_pdf_action.setEnabled(ready)
        for action in (self.fit_width_action, self.fit_page_action, self.zoom_out_action, self.zoom_reset_action, self.zoom_in_action, self.continuous_action):
            action.setEnabled(PDF_AVAILABLE)

    def _update_all_state(self) -> None:
        self.editor.set_source_language(self.current_source_language())
        self._update_title(); self._update_cursor_status(); self._update_action_state()
        self.encoding_label.setText(self.file_encoding.upper())
        self._rebuild_outline()
        self._refresh_command_library_views()

    # ---------- Help ----------
    def open_documentation(self) -> None:
        return help_dialogs.open_documentation(self)

    def _shortcut_catalog(self) -> dict[str, list[tuple[str, QAction]]]:
        return help_dialogs._shortcut_catalog(self)

    def shortcut_rows(self) -> list[tuple[str, str, str]]:
        return help_dialogs.shortcut_rows(self)

    def show_shortcuts(self) -> None:
        return help_dialogs.show_shortcuts(self)

    def show_about(self) -> None:
        return help_dialogs.show_about(self)

    # ---------- Drag/drop and close ----------
    def dragEnterEvent(self, event) -> None:  # noqa: N802
        if event.mimeData().hasUrls() and any(url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in SUPPORTED_SUFFIXES for url in event.mimeData().urls()):
            event.acceptProposedAction(); return
        event.ignore()

    def dropEvent(self, event) -> None:  # noqa: N802
        paths = [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in SUPPORTED_SUFFIXES]
        if not paths: event.ignore(); return
        first, rest = paths[0], paths[1:]
        if self.load_file(first):
            for path in rest[:63]:
                window = TexdilloPadWindow(str(path)); window.show()
        event.acceptProposedAction()

    def _shutdown_resources(self) -> None:
        if self._closing:
            return
        self._closing = True
        self.live_timer.stop(); self.outline_timer.stop(); self.pending_timer.stop()
        self.source_theme_timer.stop()
        self.compile_state.replace_document()
        if self.diagnostics_dialog is not None:
            dialog = self.diagnostics_dialog
            self.diagnostics_dialog = None
            dialog.closed.disconnect(self._diagnostics_closed)
            dialog.presentation_requested.disconnect(self._switch_diagnostics_presentation)
            self.show_diagnostics_action.setChecked(False)
            dialog.hide()
            # The embedded child is destroyed with the main window.
        if self._detached_diagnostics is not None:
            detached = self._detached_diagnostics
            self._detached_diagnostics = None
            detached.closed.disconnect(self._diagnostics_closed)
            detached.presentation_requested.disconnect(self._switch_diagnostics_presentation)
            detached.removeAction(self.show_diagnostics_action)
            detached.hide()
            detached.deleteLater()
        self.preview.shutdown()
        self.compiler.close()

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._closing:
            event.accept(); return
        if self._runtime_dialog is not None and self._runtime_dialog.busy:
            event.ignore(); return
        if not self._maybe_save_changes():
            event.ignore(); return
        # Preserve settings before marking the window as closing.
        self._save_preferences()
        self._shutdown_resources()
        event.accept()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Texdillo Pad lightweight LaTeX editor")
    parser.add_argument("files", nargs="*", help="Optional .tex/.sty/.cls/.bib files to open")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {APP_VERSION}")
    parser.add_argument("--texdillopad-smoke-test", action="store_true", help=argparse.SUPPRESS)
    args, qt_args = parser.parse_known_args(argv)
    application = QApplication([sys.argv[0], *qt_args])
    application.setApplicationName(APP_NAME)
    application.setApplicationVersion(APP_VERSION)
    application.setOrganizationName(ORGANIZATION_NAME)
    application.setOrganizationDomain("brunonlinespace")
    paths = RuntimePaths.detect()
    if paths.icon_path.is_file(): application.setWindowIcon(QIcon(str(paths.icon_path)))
    initial = args.files[0] if args.files else None
    window = TexdilloPadWindow(initial)
    window.show()
    for extra in args.files[1:64]:
        additional = TexdilloPadWindow(extra)
        additional.show()
    if args.texdillopad_smoke_test:
        QTimer.singleShot(250, application.quit)
    status = application.exec()
    if args.texdillopad_smoke_test and status == 0:
        print("GUI smoke test passed.", flush=True)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
