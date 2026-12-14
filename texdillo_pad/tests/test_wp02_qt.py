"""WP02 Qt integration tests; compositor acceptance remains separate."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PyQt6.QtCore import QProcess
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtTest import QTest
    from PyQt6.QtGui import QPdfWriter, QPainter
    from texdillo_pad.compiler import LatexCompiler
    from texdillo_pad.app import TexdilloPadWindow
    from texdillo_pad.pdf_preview import PDF_AVAILABLE
    from texdillo_pad.compile_coordinator import CompileCoordinator, RequestKind
    from texdillo_pad.build_warnings import UNRESOLVED, CLEAR
except ImportError:
    PDF_AVAILABLE = False


@unittest.skipUnless(PDF_AVAILABLE, 'PyQt6/QtPdf unavailable')
class WP02QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def prepare(self):
        compiler = LatexCompiler()
        self.addCleanup(compiler.close)
        compiler._build_dir = compiler._root / 'build-000001'
        compiler._build_dir.mkdir()
        compiler._full = True
        compiler._busy = True
        compiler._pipeline = [('LaTeX pass 2', ['unused'], compiler._build_dir)]
        (compiler._build_dir / f'{compiler._jobname}.aux').write_text(r'\@input{chapter.aux}')
        (compiler._build_dir / 'chapter.aux').write_text(r'\bibdata{refs}')
        return compiler

    def test_child_requirement_inserts_primary_bibtex_job(self):
        compiler = self.prepare()
        with patch.object(compiler, 'available_bibliography_tools', return_value={'bibtex': '/fake/bibtex'}):
            self.assertTrue(compiler._insert_bibliography_stage())
        self.assertEqual(compiler._pipeline[0], ('BibTeX', ['/fake/bibtex', compiler._jobname], compiler._build_dir))
        self.assertIn('chapter.aux', compiler._log.text())
        compiler.stop()

    def test_missing_child_tool_and_control_emit_once(self):
        for missing_child in (False, True):
            compiler = self.prepare()
            if missing_child:
                (compiler._build_dir / 'chapter.aux').unlink()
            received = []
            compiler.request_finished.connect(lambda *args: received.append(args))
            with patch.object(compiler, 'available_bibliography_tools', return_value={'biber': '/fake/biber'}):
                self.assertFalse(compiler._insert_bibliography_stage())
            self.assertEqual(len(received), 1)
            self.assertFalse(received[0][1])
            self.assertIn('chapter.aux', received[0][3])
            compiler._emit_finished(False, '')
            self.assertEqual(len(received), 1)

    def test_warning_survives_native_candidate_acceptance(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = TexdilloPadWindow()
            try:
                w.live_preview_action.setChecked(False)
                w.live_timer.stop()
                with patch.object(w.compiler, 'compile_snapshot', return_value=True):
                    w.compile_document(full=True, force=True)
                req = w.compile_state.active
                pdf = Path(tmp) / 'fixture.pdf'
                writer = QPdfWriter(str(pdf))
                painter = QPainter(writer)
                painter.drawText(100, 100, 'Fixture')
                painter.end(); del writer
                w.compiler._warning_result = (req, UNRESOLVED)
                w._compile_finished(req, True, str(pdf), 'LaTeX Warning: unresolved references', False)
                for _ in range(100):
                    self.app.processEvents()
                    if w.compile_state.active is None:
                        break
                    QTest.qWait(10)
                self.assertIsNone(w.compile_state.active)
                self.assertEqual(w.compile_state.freshness, 'Current')
                self.assertEqual(w.compile_state.record.warning, UNRESOLVED)
                self.assertEqual(w.compile_label.text(), 'Build OK — unresolved references')
                self.assertTrue(w.preview.is_ready())
            finally:
                w.editor.mark_clean(); w.close(); self.app.processEvents()

    @unittest.skipUnless(shutil.which('pdflatex'), 'pdfLaTeX unavailable')
    def test_real_qprocess_final_pass_warning(self):
        compiler = LatexCompiler()
        self.addCleanup(compiler.close)
        c = CompileCoordinator()
        text = r'\documentclass{article}\begin{document}\ref{missing}\end{document}'
        req = c.start(text, None, 'pdflatex', RequestKind.FULL)
        received = []
        compiler.request_finished.connect(lambda *args: received.append(args))
        self.assertTrue(compiler.compile_snapshot(text, None, full=True, force=True, request=req))
        for _ in range(3000):
            self.app.processEvents()
            if received:
                break
            QTest.qWait(10)
        self.assertEqual(len(received), 1)
        self.assertTrue(received[0][1], received[0][3])
        self.assertEqual(compiler.warning_for(req), UNRESOLVED)
        self.assertIn('remain after the final pass', received[0][3])
