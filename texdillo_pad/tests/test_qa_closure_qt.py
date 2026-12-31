from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QAction, QKeySequence, QWheelEvent, QTextCursor
    from PyQt6.QtWidgets import QApplication, QFileDialog, QFrame, QToolButton

    from texdillo_pad.app import RibbonScrollArea, TexdilloPadWindow
    from texdillo_pad.code_editor import CodeEditor
    from texdillo_pad.compiler import LatexCompiler
    from texdillo_pad.utf16_positions import python_index_to_utf16

    QT_AVAILABLE = True
    QT_IMPORT_ERROR = ""
except Exception as error:  # pragma: no cover - release-host dependent
    QApplication = None
    QFileDialog = QFrame = QToolButton = None
    QAction = QKeySequence = QWheelEvent = QTextCursor = None
    RibbonScrollArea = TexdilloPadWindow = CodeEditor = LatexCompiler = None
    QT_AVAILABLE = False
    QT_IMPORT_ERROR = str(error)


@unittest.skipUnless(QT_AVAILABLE, f"PyQt6/Qt runtime unavailable: {QT_IMPORT_ERROR}")
class QaClosureQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._temp = tempfile.TemporaryDirectory()
        os.environ["XDG_CONFIG_HOME"] = cls._temp.name
        cls.app = QApplication.instance() or QApplication([])

    @classmethod
    def tearDownClass(cls):
        cls._temp.cleanup()

    def setUp(self):
        root = Path(self._temp.name)
        for child in root.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()

    def make_window(self, width: int = 760) -> TexdilloPadWindow:
        window = TexdilloPadWindow()
        window.setMinimumSize(320, 320)
        window.resize(width, 600)
        window.show()
        window.live_timer.stop()
        window.live_preview_action.setChecked(False)
        self.app.processEvents()
        return window

    def close_window(self, window: TexdilloPadWindow) -> None:
        window.live_timer.stop()
        window.editor.mark_clean()
        window.close()
        window.deleteLater()
        self.app.processEvents()

    def test_missing_backing_cancel_recreate_and_save_version_as(self):
        window = self.make_window()
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                original = root / "source.tex"
                original.write_text("original\n", encoding="utf-8")
                self.assertTrue(window.load_file(original))
                window.editor.setPlainText("edited\n")
                window.editor.document().setModified(True)
                original.unlink()

                with patch.object(window, "_missing_backing_choice", return_value="cancel"):
                    self.assertFalse(window.save())
                self.assertFalse(original.exists())
                self.assertTrue(window.editor.is_modified())
                self.assertEqual(window.file_path, original)

                with patch.object(window, "_missing_backing_choice", return_value="recreate-original"):
                    self.assertTrue(window.save())
                self.assertEqual(original.read_text(encoding="utf-8"), "edited\n")
                self.assertFalse(window.editor.is_modified())
                self.assertEqual(window.file_path, original)

                window.editor.setPlainText("versioned\n")
                window.editor.document().setModified(True)
                original.unlink()
                alternative = root / "source-version.tex"
                with patch.object(window, "_missing_backing_choice", return_value="save-version-as"):
                    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(alternative), "")):
                        self.assertTrue(window.save())
                self.assertFalse(original.exists())
                self.assertEqual(alternative.read_text(encoding="utf-8"), "versioned\n")
                self.assertEqual(window.file_path, alternative)
        finally:
            self.close_window(window)

    def test_external_change_still_requires_confirmation(self):
        window = self.make_window()
        try:
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "source.tex"
                path.write_text("original\n", encoding="utf-8")
                self.assertTrue(window.load_file(path))
                window.editor.setPlainText("editor\n")
                window.editor.document().setModified(True)
                path.write_text("external replacement is longer\n", encoding="utf-8")
                with patch("texdillo_pad.document_controller.confirm_message", return_value=False) as confirm:
                    self.assertFalse(window.save())
                self.assertTrue(confirm.called)
                self.assertEqual(path.read_text(encoding="utf-8"), "external replacement is longer\n")
        finally:
            self.close_window(window)

    def test_replace_and_replace_all_behaviour_and_undo(self):
        window = self.make_window()
        try:
            window.editor.setPlainText("foo foo foo")
            cursor = window.editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            window.editor.setTextCursor(cursor)
            with patch.object(window, "_prompt_replace_terms", return_value=("foo", "bar")):
                window.replace_text()
            self.assertEqual(window.editor.toPlainText(), "bar foo foo")
            self.assertIn("Replaced 1 occurrence", window.statusBar().currentMessage())
            window.editor.undo()
            self.assertEqual(window.editor.toPlainText(), "foo foo foo")

            with patch.object(window, "_prompt_replace_terms", return_value=("foo", "bar")):
                window.replace_all_text()
            self.assertEqual(window.editor.toPlainText(), "bar bar bar")
            self.assertIn("Replaced 3 occurrence", window.statusBar().currentMessage())
            window.editor.undo()
            self.assertEqual(window.editor.toPlainText(), "foo foo foo")

            window.editor.setPlainText("foo foo")
            with patch.object(window, "_prompt_replace_terms", return_value=("foo", "foobar")):
                window.replace_all_text()
            self.assertEqual(window.editor.toPlainText(), "foobar foobar")

            window.editor.setPlainText("😀 foo 😀")
            cursor = window.editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            window.editor.setTextCursor(cursor)
            with patch.object(window, "_prompt_replace_terms", return_value=("foo", "bar")):
                window.replace_text()
            self.assertEqual(window.editor.toPlainText(), "😀 bar 😀")

            window.editor.setPlainText("😀 😀")
            with patch.object(window, "_prompt_replace_terms", return_value=("😀", "🚀")):
                window.replace_all_text()
            self.assertEqual(window.editor.toPlainText(), "🚀 🚀")
        finally:
            self.close_window(window)

    def test_utf16_integration_cursor_find_highlight_and_status(self):
        window = self.make_window()
        try:
            text = "a😀b foo"
            window.editor.setPlainText(text)
            cursor = window.editor.textCursor()
            cursor.setPosition(python_index_to_utf16(text, 2))
            window.editor.setTextCursor(cursor)
            window._update_cursor_status()
            self.assertIn("Col: 3", window.counter_label.text())

            cursor.movePosition(QTextCursor.MoveOperation.Start)
            window.editor.setTextCursor(cursor)
            window.find_edit.setText("foo")
            window.find_next()
            selected = window.editor.textCursor()
            self.assertEqual(selected.selectedText(), "foo")
            self.assertEqual(selected.selectionStart(), python_index_to_utf16(text, text.index("foo")))

            source = "😀 \\section{Title}"
            window.editor.setPlainText(source)
            window.editor.set_source_language("latex")
            window.editor._highlighter.rehighlight()
            self.app.processEvents()
            block = window.editor.document().firstBlock()
            starts = {value.start for value in block.layout().formats()}
            self.assertIn(python_index_to_utf16(source, source.index("\\section")), starts)
        finally:
            self.close_window(window)

    def test_fraction_and_list_actions_place_actual_qtextcursor(self):
        window = self.make_window()
        try:
            window.editor.setPlainText("")
            window.fraction_action.trigger()
            self.assertEqual(window.editor.toPlainText(), r"\frac{}{}")
            self.assertEqual(window.editor.textCursor().position(), len(r"\frac{"))

            window.editor.setPlainText("😀")
            cursor = window.editor.textCursor()
            cursor.select(QTextCursor.SelectionType.Document)
            window.editor.setTextCursor(cursor)
            window.fraction_action.trigger()
            self.assertEqual(window.editor.toPlainText(), r"\frac{😀}{}")
            self.assertEqual(
                window.editor.textCursor().position(),
                python_index_to_utf16(window.editor.toPlainText(), len(r"\frac{😀")),
            )

            window.editor.setPlainText("")
            window.itemize_action.trigger()
            expected = "\\begin{itemize}\n\\item \n\\end{itemize}"
            self.assertEqual(window.editor.toPlainText(), expected)
            self.assertEqual(
                window.editor.textCursor().position(),
                python_index_to_utf16(expected, len("\\begin{itemize}\n\\item ")),
            )

            window.editor.setPlainText("")
            window.enumerate_action.trigger()
            expected = "\\begin{enumerate}\n\\item \n\\end{enumerate}"
            self.assertEqual(window.editor.toPlainText(), expected)
            self.assertEqual(
                window.editor.textCursor().position(),
                python_index_to_utf16(expected, len("\\begin{enumerate}\n\\item ")),
            )
        finally:
            self.close_window(window)

    def test_engine_actions_combo_preference_compile_path_and_restart(self):
        window = self.make_window()
        try:
            for engine in ("pdflatex", "xelatex", "lualatex"):
                window.engine_actions[engine].trigger()
                window.live_timer.stop()
                self.app.processEvents()
                self.assertEqual(window.preferences["engine"], engine)
                self.assertEqual(window.engine_combo.currentText(), engine)
                self.assertTrue(window.engine_actions[engine].isChecked())
                self.assertEqual(sum(action.isChecked() for action in window.engine_actions.values()), 1)
                with patch.object(window.compiler, "compile_snapshot", return_value=True) as compile_snapshot:
                    window.compile_document(full=False, force=True)
                self.assertEqual(compile_snapshot.call_args.kwargs["engine"], engine)
                window._compile_finished(compile_snapshot.call_args.kwargs["request"], False, "", "mock terminal result", False)

            window.engine_combo.setCurrentText("xelatex")
            window.live_timer.stop()
            self.app.processEvents()
            self.assertEqual(window.preferences["engine"], "xelatex")
            self.assertTrue(window.engine_actions["xelatex"].isChecked())
            with patch.object(window.compiler, "compile_snapshot", return_value=True) as compile_snapshot:
                window.compile_document(full=False, force=True)
            self.assertEqual(compile_snapshot.call_args.kwargs["engine"], "xelatex")
            window._compile_finished(compile_snapshot.call_args.kwargs["request"], False, "", "mock terminal result", False)

            window.engine_actions["lualatex"].trigger()
            window.live_timer.stop()
            self.app.processEvents()
            self.assertEqual(window.preferences["engine"], "lualatex")
        finally:
            self.close_window(window)

        restored = self.make_window()
        try:
            self.assertEqual(restored.preferences["engine"], "lualatex")
            self.assertEqual(restored.engine_combo.currentText(), "lualatex")
            self.assertTrue(restored.engine_actions["lualatex"].isChecked())
        finally:
            self.close_window(restored)

    def test_appmenu_actual_action_persists_and_actual_action_restores(self):
        window = self.make_window()
        try:
            window.appmenu_only_action.trigger()
            self.app.processEvents()
            self.assertFalse(window.ribbon.isVisible())
            self.assertTrue(window.menuBar().isVisible())
            self.assertTrue(window.menuBar().isEnabled())
            self.assertEqual(window.preferences["toolbar_mode"], "appmenu")
        finally:
            self.close_window(window)

        restored = self.make_window()
        try:
            self.assertEqual(restored.preferences["toolbar_mode"], "appmenu")
            self.assertFalse(restored.ribbon.isVisible())
            self.assertTrue(restored.ribbon_toolbar_action.isEnabled())
            restored.ribbon_toolbar_action.trigger()
            self.app.processEvents()
            self.assertTrue(restored.ribbon.isVisible())
            self.assertEqual(restored.menuBar().isVisible(), restored.menuBar().isNativeMenuBar())
            self.assertEqual(restored.preferences["toolbar_mode"], "ribbon")
        finally:
            self.close_window(restored)

        final = self.make_window()
        try:
            self.assertEqual(final.preferences["toolbar_mode"], "ribbon")
            self.assertTrue(final.ribbon.isVisible())
            self.assertEqual(final.menuBar().isVisible(), final.menuBar().isNativeMenuBar())
        finally:
            self.close_window(final)

    def test_shortcut_rows_exactly_match_recursive_live_menu_inventory(self):
        window = self.make_window()
        try:
            menus = [
                ("File", window.file_menu),
                ("Edit", window.edit_menu),
                ("Build", window.build_menu),
                ("Insert", window.insert_menu),
                ("View", window.view_menu),
                ("Help", window.help_menu),
            ]

            def collect(menu):
                entries = []
                for action in menu.actions():
                    submenu = action.menu()
                    if submenu is not None:
                        entries.extend(collect(submenu))
                        continue
                    if action.isSeparator():
                        continue
                    shortcut = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
                    clean = action.text().replace("&", "").replace("…", "").strip()
                    if shortcut and clean:
                        entries.append((clean, shortcut))
                return entries

            expected = []
            seen = set()
            for group, menu in menus:
                for clean, shortcut in collect(menu):
                    if (clean, shortcut) in seen:
                        continue
                    seen.add((clean, shortcut))
                    expected.append((group, clean, shortcut))
            expected.sort(key=lambda row: row[1].casefold())
            rows = window.shortcut_rows()
            self.assertEqual(rows, expected)
            self.assertEqual(len(rows), len(set(rows)))
        finally:
            self.close_window(window)

    def test_ribbon_overflow_scrolls_and_wheel_forwards_without_tab_change(self):
        window = self.make_window(width=420)
        try:
            overflowing = None
            for index in range(window.ribbon.count()):
                window.ribbon.setCurrentIndex(index)
                self.app.processEvents()
                page = window.ribbon.currentWidget()
                if page.horizontalScrollBar().maximum() > 0:
                    overflowing = (index, page)
                    break
            self.assertIsNotNone(overflowing)
            index, page = overflowing
            bar = page.horizontalScrollBar()
            bar.setValue(0)
            target = max(1, bar.maximum() // 2)
            bar.setValue(target)
            self.assertEqual(bar.value(), target)
            bar.setValue(0)

            button = page.findChild(QToolButton)
            self.assertIsNotNone(button)
            event = QWheelEvent(
                QPointF(10, 10), QPointF(10, 10), QPoint(0, 0), QPoint(0, -120),
                Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                Qt.ScrollPhase.ScrollUpdate, False,
            )
            QApplication.sendEvent(button, event)
            self.app.processEvents()
            self.assertGreater(bar.value(), 0)
            self.assertEqual(window.ribbon.currentIndex(), index)
        finally:
            self.close_window(window)

    def test_ribbon_touch_policy_and_single_row_contract(self):
        window = self.make_window(width=420)
        try:
            page = window.ribbon.currentWidget()
            self.assertIsInstance(page, RibbonScrollArea)
            self.assertTrue(page.testAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents))
            self.assertTrue(page.viewport().testAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents))
            self.assertFalse(page._touch_pan_active)
            self.assertFalse(page.should_start_touch_pan(5, 0, 12))
            self.assertFalse(page.should_start_touch_pan(15, 20, 12))
            self.assertTrue(page.should_start_touch_pan(15, 2, 12))
            for button in page.findChildren(QToolButton):
                self.assertTrue(button.testAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents))
            for frame in window.ribbon.findChildren(QFrame, "ribbonSection"):
                buttons = frame.findChildren(QToolButton)
                if len(buttons) > 1:
                    self.assertEqual(len({button.geometry().y() for button in buttons}), 1)
        finally:
            self.close_window(window)


@unittest.skipUnless(QT_AVAILABLE, f"PyQt6/Qt runtime unavailable: {QT_IMPORT_ERROR}")
class CompilerFinalisationQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make_compiler(self):
        compiler = LatexCompiler()
        for number in range(1, 6):
            (compiler._root / f"build-{number:06d}").mkdir(exist_ok=True)
        compiler._build_dir = compiler._root / "build-000005"
        compiler._snapshot = compiler._build_dir / "texdillopad-preview.tex"
        compiler._source_dir = compiler._root
        compiler._full = False
        compiler._finish_emitted = False
        compiler._cancelled = False
        compiler._pipeline = []
        return compiler

    def assert_pruned_and_once(self, compiler, invoke, expected_success=False):
        results = []
        compiler.compile_finished.connect(lambda success, pdf, log, full: results.append((success, pdf, log, full)))
        invoke()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][0], expected_success)
        self.assertEqual(
            [p.name for p in sorted(compiler._root.glob("build-*"))],
            ["build-000003", "build-000004", "build-000005"],
        )
        compiler._emit_finished(False, "")
        self.assertEqual(len(results), 1)
        compiler.close()

    def test_success_failure_bibliography_cancel_and_process_error_share_finalisation(self):
        compiler = self.make_compiler()
        (compiler._build_dir / "texdillopad-preview.pdf").write_bytes(b"%PDF-1.4\n")
        self.assert_pruned_and_once(compiler, lambda: compiler._process_finished(0, None), expected_success=True)

        compiler = self.make_compiler()
        compiler._current_stage = "LaTeX pass 1"
        self.assert_pruned_and_once(compiler, lambda: compiler._process_finished(1, None))

        compiler = self.make_compiler()
        compiler._current_stage = "Biber"
        self.assert_pruned_and_once(compiler, lambda: compiler._process_finished(2, None))

        compiler = self.make_compiler()
        compiler._cancelled = True
        self.assert_pruned_and_once(compiler, lambda: compiler._process_finished(0, None))

        compiler = self.make_compiler()
        compiler._current_stage = "LaTeX pass 1"
        self.assert_pruned_and_once(compiler, lambda: compiler._process_error(None))


if __name__ == "__main__":
    unittest.main()
