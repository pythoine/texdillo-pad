"""WP01 integration gates; real Qt is required."""
import os
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PyQt6.QtWidgets import QApplication
    from texdillo_pad.app import TexdilloPadWindow
    from texdillo_pad.pdf_preview import PDF_AVAILABLE
    from texdillo_pad.compiler import LatexCompiler
    from texdillo_pad.compile_coordinator import CompileCoordinator, RequestKind
except ImportError:
    PDF_AVAILABLE = False


@unittest.skipUnless(PDF_AVAILABLE, 'PyQt6/QtPdf unavailable')
class WP01QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_failed_open_keeps_document_and_identity(self):
        w = TexdilloPadWindow()
        try:
            w.live_preview_action.setChecked(False)
            w.live_timer.stop()
            path = self.root / 'doc.tex'; path.write_text('Original', encoding='utf-8')
            self.assertTrue(w.load_file(path))
            state = (w.file_path, w.file_disk_signature, w.compile_state.document_id, w.editor.toPlainText())
            with patch('texdillo_pad.document_controller.read_source_snapshot', side_effect=OSError('changed')), patch('texdillo_pad.document_controller.show_message'):
                self.assertFalse(w.load_file(self.root / 'other.tex'))
            self.assertEqual(state, (w.file_path, w.file_disk_signature, w.compile_state.document_id, w.editor.toPlainText()))
        finally:
            w.editor.mark_clean(); w.close(); self.app.processEvents()

    def test_snapshot_failure_emits_one_terminal(self):
        compiler = LatexCompiler()
        c = CompileCoordinator()
        request = c.start('😀', None, 'pdflatex', RequestKind.COMPILE, encoding='latin-1')
        received = []
        compiler.request_finished.connect(lambda *args: received.append(args))
        try:
            with patch.object(compiler, 'available_engines', return_value={'pdflatex':'unused'}):
                self.assertTrue(compiler.compile_snapshot('😀', None, request=request))
            self.assertEqual(len(received), 1)
            self.assertIs(received[0][0], request)
            self.assertFalse(received[0][1])
            self.assertIn('Could not create compiler snapshot', received[0][3])
            self.assertFalse(compiler.is_running())
            compiler.stop()
            self.assertEqual(len(received), 1)
        finally:
            compiler.close()

    def test_compiler_writes_request_encoded_bytes_before_starting(self):
        compiler = LatexCompiler()
        c = CompileCoordinator()
        path = self.root / 'doc.tex'
        text = 'Café\n'
        request = c.start(text, path, 'pdflatex', RequestKind.COMPILE, encoding='latin-1', newline='\r\n')
        try:
            with patch.object(compiler, 'available_engines', return_value={'pdflatex':'unused'}), patch.object(compiler, '_start_next_stage'):
                self.assertTrue(compiler.compile_snapshot(text, path, request=request))
                payload = compiler._snapshot.read_bytes()
                self.assertEqual(payload, b'Caf\xe9\r\n')
                self.assertEqual(hashlib.sha256(payload).hexdigest(), request.source_hash)
                self.assertEqual(compiler._source_dir, path.parent)
            compiler.stop()
        finally:
            compiler.close()
