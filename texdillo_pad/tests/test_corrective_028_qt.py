"""Native appearance and Library behaviour checks; compositor testing remains manual."""
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication
    from texdillo_pad.app import TexdilloPadWindow, CommandLibraryPanel
    from texdillo_pad.code_editor import EDITOR_SCHEMES, LatexHighlighter
    from texdillo_pad.latex_commands import validate_custom_command
    from texdillo_pad.pdf_preview import PDF_AVAILABLE
except ImportError:
    PDF_AVAILABLE=False

@unittest.skipUnless(PDF_AVAILABLE,'PyQt6/QtPdf unavailable')
class Corrective028QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        env=patch.dict(os.environ,{'XDG_CONFIG_HOME':tmp.name,'APPDATA':tmp.name});env.start();self.addCleanup(env.stop)
        self.w=TexdilloPadWindow();self.w.live_preview_action.setChecked(False);self.w.live_timer.stop()

    def tearDown(self):
        self.w.editor.mark_clean();self.w.close();self.app.processEvents()

    def test_console_inherits_scheme_and_preserves_log(self):
        w=self.w;w.preferences['source_theme']='light';w._apply_source_theme();w.toggle_diagnostics(True)
        d=w.diagnostics_dialog
        self.assertEqual(d._scheme,'light');self.assertIsInstance(d._highlighter,LatexHighlighter)
        self.assertIn(EDITOR_SCHEMES['light']['background'],d.output.styleSheet())
        d.output.setPlainText(r'\section{Test}');d.output.selectAll()
        w.preferences['source_theme']='dark';w._apply_source_theme()
        self.assertEqual(d._scheme,'dark');self.assertEqual(d.output.toPlainText(),r'\section{Test}')
        self.assertTrue(d.output.textCursor().hasSelection());self.assertIs(d.parent(),w.diagnostics_splitter)
        self.assertTrue(d.output.isReadOnly());self.assertGreaterEqual(d.output.font().pointSize(),10)

    def test_dynamic_catalogues_and_plain_text(self):
        w=self.w
        spec=validate_custom_command(key='custom:research',label='<b>Literal</b>',category='Research',description='<img src=x>',template='x',languages=['latex'])
        w.custom_commands=[spec]
        for sidebar in (True,False):
            panel=CommandLibraryPanel(w,sidebar_mode=sidebar)
            panel._set_category_silently('Research');panel.refresh()
            self.assertEqual(panel._current_category(),'Research')
            self.assertEqual(panel._current_list().count(),1)
            self.assertEqual(panel.details.textFormat(),Qt.TextFormat.PlainText)
            self.assertIn('&lt;img',panel._current_list().item(0).toolTip())
            w.custom_commands=[];panel.refresh();self.assertNotIn('Research',panel._categories)
            w.custom_commands=[spec]
            panel.deleteLater()
        self.assertEqual(w.path_label.textFormat(),Qt.TextFormat.PlainText)

    def test_legacy_invalid_command_is_editable_but_not_insertable(self):
        w=self.w;w.preferences['custom_commands']=[dict(key='custom:legacy',label='Legacy',category='Custom',description='',template='[[cursor]]x[[cursor]]',languages=['latex'])]
        w._restore_command_library_preferences();self.assertEqual(len(w.custom_commands),1)
        panel=CommandLibraryPanel(w);panel._set_category_silently('Custom');panel.refresh()
        self.assertFalse(panel.insert_button.isEnabled());self.assertTrue(panel.edit_custom_button.isEnabled())
        panel.deleteLater()
