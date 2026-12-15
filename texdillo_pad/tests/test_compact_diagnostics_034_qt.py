"""Native footer geometry and tooltip behaviour on a Qt-capable host."""
import os
from pathlib import Path
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PyQt6.QtWidgets import QApplication, QWidget
    from texdillo_pad.diagnostics import DiagnosticsPanel
    from texdillo_pad.compile_coordinator import CompileCoordinator, RequestKind, BuildRecord
except ImportError:
    AVAILABLE = False
else:
    AVAILABLE = True


@unittest.skipUnless(AVAILABLE, 'PyQt6 unavailable')
class CompactDiagnosticsQtTests(unittest.TestCase):
    def test_footer_geometry_and_record_metadata(self):
        app = QApplication.instance() or QApplication([])
        parent = QWidget()
        pane = DiagnosticsPanel(parent)
        self.addCleanup(parent.close)
        parent.resize(900, 180)
        pane.resize(900, 150)
        parent.show(); pane.show(); app.processEvents()
        self.assertEqual(pane.layout().count(), 2)
        footer = pane.layout().itemAt(1).layout()
        self.assertEqual(footer.count(), 5)
        self.assertIs(footer.itemAt(0).widget(), pane.path_label)
        self.assertIs(footer.itemAt(1).widget(), pane.status_label)
        self.assertIs(footer.itemAt(2).widget(), pane.presentation_button)
        self.assertIs(footer.itemAt(3).widget(), pane.copy_button)
        self.assertEqual(footer.itemAt(4).widget().text(), 'Close')
        self.assertLess(pane.output.geometry().bottom(), pane.path_label.geometry().top())
        path = Path('/tmp') / ('long-' * 100 + '&source.tex')
        request = CompileCoordinator().start('test', path, 'pdflatex', RequestKind.COMPILE)
        pane.set_record(path, BuildRecord(request, 'Succeeded', 'compiler log'), current=True)
        self.assertEqual(pane.path_label.text(), 'Diagnostics')
        self.assertEqual(pane.status_label.text(), 'pdflatex · Compile · Succeeded')
        self.assertIn('&amp;source.tex', pane.status_label.toolTip())
        self.assertFalse(pane.status_label.wordWrap())
        self.assertEqual(pane.output.toPlainText(), 'compiler log')
        self.assertTrue(pane.output.isReadOnly())
        self.assertTrue(pane.copy_button.isEnabled())
        pane.resize(350, 150); app.processEvents()
        self.assertLessEqual(footer.itemAt(4).widget().geometry().right(), pane.width())
        pane.close()
        self.assertTrue(pane.isHidden())
