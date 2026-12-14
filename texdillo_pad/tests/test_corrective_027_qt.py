"""Behavioural checks; compositor stacking itself requires a desktop session."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QPalette, QTextCursor
    from PyQt6.QtWidgets import QApplication, QFileDialog, QInputDialog
    from texdillo_pad.app import TexdilloPadWindow
    from texdillo_pad.compiler import LatexCompiler
    from texdillo_pad.pdf_preview import PDF_AVAILABLE
except ImportError:
    PDF_AVAILABLE = False


@unittest.skipUnless(PDF_AVAILABLE, "PyQt6/QtPdf unavailable")
class Corrective027QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.w = TexdilloPadWindow()
        self.w.live_preview_action.setChecked(False)
        self.w.live_timer.stop()
        self.w.show()
        self.app.processEvents()

    def tearDown(self):
        if not self.w._closing:
            self.w.editor.mark_clean()
            self.w.close()
        self.app.processEvents()

    def test_independent_diagnostics_and_f4_lifecycle(self):
        w = self.w
        w.show_diagnostics_action.trigger()
        self.app.processEvents()
        d = w.diagnostics_dialog
        self.assertIsNone(d.parent())
        self.assertIsNone(d.windowHandle().transientParent())
        self.assertEqual(d.windowType(), Qt.WindowType.Window)
        self.assertFalse(d.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        self.assertFalse(d.testAttribute(Qt.WidgetAttribute.WA_QuitOnClose))
        self.assertEqual(d.windowTitle(), "Untitled — Diagnostics — Texdillo Pad")
        d.f4.activated.emit()
        self.assertFalse(d.isVisible())
        self.assertFalse(w.show_diagnostics_action.isChecked())
        w.show_diagnostics_action.trigger()
        self.assertIs(w.diagnostics_dialog, d)
        with patch.object(w, "_maybe_save_changes", return_value=False):
            self.assertFalse(w.close())
        self.assertTrue(d.isVisible())
        w.editor.mark_clean()
        self.assertTrue(w.close())
        self.assertIsNone(w.diagnostics_dialog)
        self.assertFalse(d.isVisible())

    def test_multiple_editors_own_independent_diagnostics(self):
        other = TexdilloPadWindow()
        other.live_preview_action.setChecked(False)
        other.live_timer.stop()
        try:
            other.show()
            self.w.show_diagnostics_action.trigger()
            other.show_diagnostics_action.trigger()
            first, second = self.w.diagnostics_dialog, other.diagnostics_dialog
            self.assertIsNot(first, second)
            other.editor.mark_clean()
            other.close()
            self.assertIsNone(other.diagnostics_dialog)
            self.assertFalse(second.isVisible())
            self.assertTrue(first.isVisible())
        finally:
            if not other._closing:
                other.editor.mark_clean()
                other.close()

    def test_log_update_does_not_activate_diagnostics(self):
        w = self.w
        w.show_diagnostics_action.trigger()
        d = w.diagnostics_dialog
        with patch.object(d, "raise_") as raise_window, patch.object(d, "activateWindow") as activate:
            w._refresh_diagnostics()
            raise_window.assert_not_called()
            activate.assert_not_called()
        d.close()
        w._refresh_diagnostics()
        self.assertFalse(d.isVisible())

    def test_language_actions_follow_open_save_as_rename(self):
        w = self.w
        root = Path(self.tmp.name)
        self.assertEqual(len(w.latex_insert_actions), 15)
        self.assertTrue(all(a.isEnabled() for a in w.latex_insert_actions))
        path = root / "source.bib"
        path.write_text("@article{test}")
        self.assertTrue(w.load_file(path))
        self.assertTrue(all(not a.isEnabled() for a in w.latex_insert_actions))
        self.assertTrue(w.command_library_action.isEnabled())
        self.assertTrue(w.comment_action.isEnabled())
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(root / "source.tex"), "")):
            self.assertTrue(w.save_as())
        self.assertTrue(all(a.isEnabled() for a in w.latex_insert_actions))
        with patch.object(QInputDialog, "getText", return_value=("renamed.bib", True)):
            w.rename_file()
        self.assertTrue(all(not a.isEnabled() for a in w.latex_insert_actions))
        w.new_document()
        self.assertTrue(all(a.isEnabled() for a in w.latex_insert_actions))

    def test_system_theme_and_fixed_theme(self):
        w = self.w
        w.editor.setPlainText("abc")
        w.editor.insertPlainText("😀")
        self.app.processEvents()
        before = (w.editor.toPlainText(), w.editor.textCursor().position(),
                  w.editor.document().isUndoAvailable(), w.compile_state.revision)
        w.preferences["source_theme"] = "system"
        for colour, scheme in (("#ffffff", "light"), ("#111111", "dark")):
            palette = QPalette(w.palette())
            palette.setColor(w.backgroundRole(), QColor(colour))
            w.setPalette(palette)
            self.app.processEvents()
            self.assertEqual(w.editor._scheme, scheme)
            self.assertEqual(w.preferences["source_theme"], "system")
            self.assertEqual((w.editor.toPlainText(), w.editor.textCursor().position(),
                              w.editor.document().isUndoAvailable(), w.compile_state.revision), before)
        for explicit, opposite in (("light", "#111111"), ("dark", "#ffffff")):
            w.preferences["source_theme"] = explicit
            w._apply_source_theme()
            palette = QPalette(w.palette())
            palette.setColor(w.backgroundRole(), QColor(opposite))
            w.setPalette(palette)
            self.app.processEvents()
            self.assertEqual(w.editor._scheme, explicit)

    def test_cached_character_count_unicode_and_cursor_movement(self):
        w = self.w
        text = "a😀\nβ\n"
        path = Path(self.tmp.name) / "unicode.tex"
        path.write_text(text, encoding="utf-8")
        self.assertTrue(w.load_file(path))
        self.assertEqual(w._character_count, len(text))
        with patch.object(w.editor, "toPlainText", wraps=w.editor.toPlainText) as extract:
            for _ in range(20):
                w.editor.moveCursor(QTextCursor.MoveOperation.Start)
                w.editor.moveCursor(QTextCursor.MoveOperation.End)
            extract.assert_not_called()
        w.editor.insertPlainText("😀")
        self.assertEqual(w._character_count, len(text) + 1)
        w.editor.undo()
        self.assertEqual(w._character_count, len(text))
        self.assertIn(f"Char: {len(text)}", w.counter_label.text())

    def test_blank_comment_and_undo(self):
        editor = self.w.editor
        for text in ("", "  ", " \n\t"):
            editor.setPlainText(text)
            editor.selectAll()
            editor.toggle_comment()
            self.assertEqual(editor.toPlainText(), "\n".join("% " + line for line in text.split("\n")))
            editor.undo()
            self.assertEqual(editor.toPlainText(), text)

    def test_bibliography_stage_missing_tools_and_terminal_dedup(self):
        for filename, content, missing, tools in (
            ("job.bcf", "control", "Biber", {"bibtex": "/fake/bibtex"}),
            ("job.aux", r"\bibdata{refs}", "BibTeX", {"biber": "/fake/biber"}),
        ):
            with self.subTest(missing=missing):
                compiler = LatexCompiler()
                try:
                    compiler._build_dir = compiler._root / "build-000001"
                    compiler._build_dir.mkdir()
                    compiler._jobname = "job"
                    (compiler._build_dir / filename).write_text(content)
                    compiler._busy = True
                    compiler._full = True
                    compiler._pipeline = [("__bibliography__", [], compiler._build_dir),
                                          ("LaTeX pass 2", ["fake"], compiler._build_dir)]
                    terminal = []
                    compiler.request_finished.connect(lambda *args: terminal.append(args))
                    with patch.object(compiler, "available_bibliography_tools", return_value=tools), patch.object(compiler.process, "start") as start:
                        compiler._start_next_stage()
                        start.assert_not_called()
                    compiler._emit_finished(True, "wrong.pdf")
                    self.assertEqual(len(terminal), 1)
                    self.assertFalse(terminal[0][1])
                    self.assertEqual(terminal[0][2], "")
                    self.assertIn(f"requires {missing}", terminal[0][3])
                    self.assertFalse(compiler.is_running())
                    self.assertEqual(compiler._pipeline, [])
                finally:
                    compiler.close()

    def test_bibliography_stage_available_and_no_requirement(self):
        compiler = LatexCompiler()
        try:
            compiler._build_dir = compiler._root / "build-000001"
            compiler._build_dir.mkdir()
            compiler._jobname = "job"
            self.assertTrue(compiler._insert_bibliography_stage())
            self.assertEqual(compiler._pipeline, [])
            for file, content, executable, label in (("job.aux", r"\bibdata{refs}", "bibtex", "BibTeX"), ("job.bcf", "control", "biber", "Biber")):
                (compiler._build_dir / file).write_text(content)
                with patch.object(compiler, "available_bibliography_tools", return_value={executable: f"/fake/{executable}"}):
                    self.assertTrue(compiler._insert_bibliography_stage())
                self.assertEqual(compiler._pipeline.pop(0), (label, [f"/fake/{executable}", "job"], compiler._build_dir))
        finally:
            compiler.close()

    def test_unreadable_bibliography_control_fails_pipeline(self):
        compiler = LatexCompiler()
        try:
            compiler._build_dir = compiler._root / "build-000001"
            compiler._build_dir.mkdir()
            compiler._jobname = "job"
            (compiler._build_dir / "job.aux").mkdir()
            compiler._busy = True
            compiler._full = True
            compiler._pipeline = [("__bibliography__", [], compiler._build_dir),
                                  ("LaTeX pass 2", ["fake"], compiler._build_dir)]
            terminal = []
            compiler.request_finished.connect(lambda *args: terminal.append(args))
            with patch.object(compiler.process, "start") as start:
                compiler._start_next_stage()
                start.assert_not_called()
            self.assertEqual(len(terminal), 1)
            self.assertFalse(terminal[0][1])
            self.assertIn("could not read bibliography control files", terminal[0][3])
            self.assertEqual(compiler._pipeline, [])
        finally:
            compiler.close()
