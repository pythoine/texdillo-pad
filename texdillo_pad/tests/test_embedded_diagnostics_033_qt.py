"""Embedded pane identity, layout, focus and request ownership on a Qt host."""
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QKeySequence
    from PyQt6.QtWidgets import QApplication
    from texdillo_pad.app import TexdilloPadWindow
    from texdillo_pad.pdf_preview import PDF_AVAILABLE
except ImportError:
    PDF_AVAILABLE = False


@unittest.skipUnless(PDF_AVAILABLE, 'PyQt6/QtPdf unavailable')
class EmbeddedDiagnosticsQtTests(unittest.TestCase):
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
        self.w.set_view_mode('split', save=False)
        self.w.show()
        self.app.processEvents()

    def tearDown(self):
        self.w.editor.mark_clean()
        self.w.close()
        self.app.processEvents()

    def test_permanent_pane_collapse_resize_and_view_modes(self):
        w = self.w
        pane = w.diagnostics_dialog
        split = w.diagnostics_splitter
        view = w.preview.view
        parent = view.parent()
        self.assertEqual(split.orientation(), Qt.Orientation.Vertical)
        self.assertTrue(pane.isHidden())
        self.assertEqual(w.show_diagnostics_action.shortcut(), QKeySequence('F4'))
        self.assertEqual(split.sizes()[1], 0)
        for mode in ('source', 'preview', 'split') * 17:
            w.set_view_mode(mode, save=False)
            w.show_diagnostics_action.trigger()
            self.app.processEvents()
            self.assertIs(w.diagnostics_dialog, pane)
            self.assertFalse(pane.isHidden())
            self.assertGreater(split.sizes()[1], 0)
            split.setSizes([300, 220])
            self.app.processEvents()
            self.assertIs(w.preview.view, view)
            self.assertIs(view.parent(), parent)
            pane.close()
            self.app.processEvents()
            self.assertEqual(split.sizes()[1], 0)
            self.assertFalse(w.show_diagnostics_action.isChecked())

    def test_toggling_during_build_does_not_change_request_or_revision(self):
        w = self.w
        with patch.object(w.compiler, 'compile_snapshot', return_value=True):
            w.compile_document(full=False, force=True)
        request = w.compile_state.active
        self.assertIsNotNone(request)
        revision = w.compile_state.revision
        for _ in range(50):
            w.show_diagnostics_action.trigger()
            self.app.processEvents()
            self.assertIs(w.compile_state.active, request)
            self.assertEqual(w.compile_state.revision, revision)
        self.assertTrue(w.diagnostics_dialog.isHidden())
        w._compile_finished(request, False, '', '! synthetic error', False)
        self.assertTrue(w.diagnostics_dialog.isHidden())
        self.assertIn('synthetic error', w.diagnostics_dialog.output.toPlainText())
