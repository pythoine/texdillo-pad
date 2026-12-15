"""Integration checks; require real QtPdf, not just source assertions."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PyQt6.QtGui import QPdfWriter, QPainter
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtTest import QTest
    from texdillo_pad.app import TexdilloPadWindow
    from texdillo_pad.pdf_preview import PDF_AVAILABLE
    from texdillo_pad.compile_coordinator import RequestKind
except ImportError:
    PDF_AVAILABLE = False


@unittest.skipUnless(PDF_AVAILABLE, "PyQt6/QtPdf unavailable")
class CompileCoordinatorQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = TexdilloPadWindow()
        self.w.live_timer.stop()
        self.w.live_preview_action.setChecked(False)
        self.w.show()
        self.app.processEvents()

    def tearDown(self):
        self.w.editor.document().setModified(False)
        self.w.close()
        self.app.processEvents()
        self.tmp.cleanup()

    def pdf(self):
        path = Path(self.tmp.name) / "fixture.pdf"
        writer = QPdfWriter(str(path))
        painter = QPainter(writer)
        painter.drawText(100, 100, "Fixture")
        painter.end()
        del writer
        return path

    def start(self, full=False):
        with patch.object(self.w.compiler, "compile_snapshot", return_value=True):
            self.w.compile_document(full=full, force=True)
        return self.w.compile_state.active

    def finish(self, req, success, path="", log="error"):
        self.w._compile_finished(req, success, str(path), log, False)
        for _ in range(100):
            self.app.processEvents()
            if self.w.compile_state.active is None:
                break
            QTest.qWait(10)
        self.assertIsNone(self.w.compile_state.active)

    def accepted(self):
        req = self.start()
        self.finish(req, True, self.pdf())
        self.assertTrue(self.w.preview.is_ready())
        self.assertEqual(self.w.compile_state.freshness, "Current")
        return self.w.preview.current_path()

    def test_failed_and_invalid_candidates_keep_last_good(self):
        active = self.accepted()
        self.w.editor.insertPlainText("changed")
        self.assertEqual(self.w.compile_state.freshness, "Stale")
        for _ in range(10):
            self.finish(self.start(), False)
        broken = Path(self.tmp.name) / "bad.pdf"
        broken.write_bytes(b"not a PDF")
        self.finish(self.start(), True, broken)
        self.assertTrue(self.w.preview.is_ready())
        self.assertEqual(self.w.preview.current_path(), active)
        self.assertTrue(active.is_file())
        with patch("texdillo_pad.app.confirm_message", return_value=False) as confirm:
            self.assertFalse(self.w._confirm_preview_output("Export"))
            confirm.assert_called_once()

    def test_switch_rejects_old_result_and_updates_title(self):
        req = self.start()
        self.w.show_diagnostics_action.trigger()
        other = Path(self.tmp.name) / "new.tex"
        other.write_text("new source")
        self.assertTrue(self.w.load_file(other))
        self.w._compile_finished(req, False, "", "old error", False)
        self.assertIsNone(self.w.compile_state.record)
        self.assertEqual(self.w.diagnostics_dialog.windowTitle(), "new.tex — Diagnostics — Texdillo Pad")
        self.assertNotIn("old error", self.w.diagnostics_dialog.output.toPlainText())

    def test_manual_queue_and_closed_diagnostics(self):
        request = self.start()
        self.w.compile_document(full=True, force=True)
        self.assertEqual(self.w.compile_state.pending, RequestKind.FULL)
        self.w.show_diagnostics_action.trigger()
        self.w.diagnostics_dialog.close()
        with patch.object(self.w.compiler, "compile_snapshot", return_value=True) as compiler:
            self.w._compile_finished(request, False, "", "<b>literal</b>", False)
            self.assertFalse(self.w.diagnostics_dialog.isVisible())
            self.assertIn("<b>literal</b>", self.w.diagnostics_dialog.output.toPlainText())
            self.w._dispatch_pending()
            self.assertTrue(compiler.call_args.kwargs["full"])
        self.assertTrue(self.w.compile_state.active.full)
        self.w.stop_compile()
        self.assertIsNone(self.w.compile_state.active)

    def test_diagnostics_cycles_do_not_replace_or_resize_pdf(self):
        path = self.accepted()
        doc = self.w.preview.document
        view = self.w.preview.view
        parent = view.parent()
        pane = self.w.diagnostics_dialog
        size = view.viewport().size()
        for _ in range(100):
            self.w.show_diagnostics_action.trigger()
            self.app.processEvents()
            self.assertIs(self.w.diagnostics_dialog, pane)
            self.assertIs(view.document(), doc)
            self.assertIs(view.parent(), parent)
            self.w.show_diagnostics_action.trigger()
            self.app.processEvents()
        self.assertIs(self.w.preview.document, doc)
        self.assertEqual(self.w.preview.current_path(), path)
        self.assertEqual(self.w.preview.view.viewport().size(), size)
