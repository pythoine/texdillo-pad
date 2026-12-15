"""Native attachment, shortcut, record and teardown tests."""
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
    from texdillo_pad.app import TexdilloPadWindow
    from texdillo_pad.pdf_preview import PDF_AVAILABLE
except ImportError:
    PDF_AVAILABLE = False


@unittest.skipUnless(PDF_AVAILABLE, 'PyQt6/QtPdf unavailable')
class DetachableDiagnosticsQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, {'XDG_CONFIG_HOME': tmp.name, 'APPDATA': tmp.name})
        env.start()
        self.addCleanup(env.stop)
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

    def test_roundtrip_pdf_identity_record_selection_and_theme(self):
        w = self.w
        pane = w.diagnostics_dialog
        view = w.preview.view
        parent = view.parent()
        w.toggle_diagnostics(True)
        with patch.object(w.compiler, 'compile_snapshot', return_value=True):
            w.compile_document(full=False, force=True)
        request = w.compile_state.active
        self.assertIsNotNone(request)
        revision = w.compile_state.revision
        w._compile_finished(request, False, '', '! synthetic error', False)
        cursor = pane.output.textCursor()
        cursor.setPosition(0)
        cursor.setPosition(5, QTextCursor.MoveMode.KeepAnchor)
        pane.output.setTextCursor(cursor)
        for _ in range(25):
            pane.presentation_button.click()
            self.app.processEvents()
            detached = w._detached_diagnostics
            self.assertIsNone(detached.parent())
            self.assertTrue(detached.isWindow())
            self.assertFalse(detached.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
            self.assertFalse(detached.testAttribute(Qt.WidgetAttribute.WA_QuitOnClose))
            self.assertTrue(pane.isHidden())
            self.assertTrue(detached.isVisible())
            self.assertEqual(detached.output.toPlainText(), pane.output.toPlainText())
            self.assertEqual(detached.output.textCursor().selectedText(), pane.output.textCursor().selectedText())
            self.assertIn('synthetic error', detached.output.toPlainText())
            self.assertIn(w.show_diagnostics_action, detached.actions())
            detached.presentation_button.click()
            self.app.processEvents()
            self.assertTrue(detached.isHidden())
            self.assertTrue(pane.isVisible())
            self.assertIs(w.preview.view, view)
            self.assertIs(view.parent(), parent)
            self.assertEqual(w.compile_state.revision, revision)
        w.preferences['source_theme'] = 'light'
        w._apply_source_theme()
        self.assertEqual(pane._scheme, 'light')
        self.assertEqual(detached._scheme, 'light')

    def test_close_reopen_geometry_and_owner_shutdown(self):
        w = self.w
        w.toggle_diagnostics(True)
        w.diagnostics_dialog.presentation_button.click()
        detached = w._detached_diagnostics
        detached.resize(720, 350)
        self.app.processEvents()
        size = detached.size()
        detached.close()
        self.assertFalse(w.show_diagnostics_action.isChecked())
        w.show_diagnostics_action.trigger()
        self.assertIs(w._detached_diagnostics, detached)
        self.assertTrue(detached.isVisible())
        self.assertEqual(detached.size(), size)
        self.assertTrue(w.diagnostics_dialog.isHidden())
        w.editor.mark_clean()
        self.assertTrue(w.close())
        self.assertIsNone(w._detached_diagnostics)
        self.assertTrue(detached.isHidden())

    def test_f4_in_detached_window(self):
        w = self.w
        w.toggle_diagnostics(True)
        w.diagnostics_dialog.presentation_button.click()
        detached = w._detached_diagnostics
        detached.activateWindow()
        detached.output.setFocus()
        self.app.processEvents()
        QTest.keyClick(detached.output, Qt.Key.Key_F4)
        self.app.processEvents()
        self.assertTrue(detached.isHidden())
        self.assertFalse(w.show_diagnostics_action.isChecked())

    def test_active_build_and_other_window_are_independent(self):
        w = self.w
        other = TexdilloPadWindow()
        other.live_preview_action.setChecked(False)
        other.live_timer.stop()
        try:
            other.show()
            other.toggle_diagnostics(True)
            other.diagnostics_dialog.presentation_button.click()
            w.toggle_diagnostics(True)
            with patch.object(w.compiler, 'compile_snapshot', return_value=True):
                w.compile_document(full=False, force=True)
            request = w.compile_state.active
            self.assertIsNotNone(request)
            revision = w.compile_state.revision
            for _ in range(25):
                w.diagnostics_dialog.presentation_button.click()
                w._detached_diagnostics.presentation_button.click()
                self.assertIs(w.compile_state.active, request)
                self.assertEqual(w.compile_state.revision, revision)
                self.assertTrue(other._detached_diagnostics.isVisible())
                self.assertTrue(other._diagnostics_detached)
                self.assertIsNot(w._detached_diagnostics, other._detached_diagnostics)
            w._compile_finished(request, False, '', '! synthetic error', False)
            self.assertNotIn('synthetic error', other._detached_diagnostics.output.toPlainText())
        finally:
            other.editor.mark_clean()
            other.close()
            self.app.processEvents()
