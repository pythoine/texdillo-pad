"""Native WP03 integration tests; deliberately not simulated when Qt is absent."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication
    from texdillo_pad.app import TexdilloPadWindow
    from texdillo_pad.pdf_preview import PDF_AVAILABLE
    from texdillo_pad.library_widgets import CommandLibraryDialog
except ImportError:
    PDF_AVAILABLE=False

from texdillo_pad.library_records import spec_from_record


def record(key='custom:a', label='Example', template='x'):
    return dict(key=key, label=label, category='Custom', description='', template=template, languages=['latex'])


@unittest.skipUnless(PDF_AVAILABLE,'PyQt6/QtPdf unavailable')
class WP03QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        env=patch.dict(os.environ, {'XDG_CONFIG_HOME':tmp.name,'APPDATA':tmp.name});env.start();self.addCleanup(env.stop)
        self.w=TexdilloPadWindow();self.w.live_preview_action.setChecked(False);self.w.live_timer.stop()

    def tearDown(self):
        self.w.editor.mark_clean();self.w.close();self.app.processEvents()

    def test_rejected_direct_and_library_insertion_preserves_editor(self):
        w=self.w;w.editor.setPlainText('123456');w.editor.selectAll();w.editor.mark_clean();w.live_timer.stop()
        spec=spec_from_record(record(template='[[selection]][[selection]]'));w.custom_commands=[spec]
        cursor=w.editor.textCursor();before=(w.editor.toPlainText(),cursor.position(),cursor.anchor(),w.editor.document().isModified(),w.editor.document().isUndoAvailable(),w.compile_state.revision)
        with patch('texdillo_pad.latex_commands.MAX_INSERTION_BYTES',10),patch('texdillo_pad.app.show_message'),patch('texdillo_pad.library_controller.show_message'):
            w.insert_template(spec.template);self.assertFalse(w.insert_library_command(spec.key))
        cursor=w.editor.textCursor();self.assertEqual(before,(w.editor.toPlainText(),cursor.position(),cursor.anchor(),w.editor.document().isModified(),w.editor.document().isUndoAvailable(),w.compile_state.revision));self.assertFalse(w.live_timer.isActive())

    def test_recovery_button_and_unrelated_save(self):
        w=self.w;bad=record(label='');state=w.preference_store.update({},custom_baseline=[],custom_current=[bad]);w.apply_committed_library(state)
        dialog=CommandLibraryDialog(w)
        try:
            self.assertFalse(dialog.recovery_button.isHidden());self.assertEqual(w.custom_commands,[])
            w.preferences['source_theme']='dark';self.assertTrue(w._save_preferences());self.assertEqual(w.preference_store.committed_snapshot()['custom_commands'],[bad])
            state=w.preference_store.update({},custom_baseline=[bad],custom_current=[record()]);w.apply_committed_library(state);dialog.refresh();self.assertTrue(dialog.recovery_button.isHidden())
        finally: dialog.close();dialog.deleteLater()

    def test_export_reads_fresh_committed_snapshot(self):
        w=self.w;destination=self.root/'export.json';w.preference_store.update({},custom_baseline=[],custom_current=[record()])
        self.assertEqual(w.custom_commands,[])
        with patch('texdillo_pad.library_controller.QFileDialog.getSaveFileName',return_value=(str(destination),'')):
            self.assertTrue(w.export_commands())
        self.assertEqual(json.loads(destination.read_text())['custom_commands'],[record()])

    def test_invalid_committed_record_blocks_export_without_overwrite(self):
        w=self.w;destination=self.root/'export.json';destination.write_bytes(b'original')
        w.preference_store.update({},custom_baseline=[],custom_current=[record(label='')])
        with patch('texdillo_pad.library_controller.QFileDialog.getSaveFileName',return_value=(str(destination),'')),patch('texdillo_pad.library_controller.confirm_message',return_value=True),patch('texdillo_pad.library_controller.show_message'):
            self.assertFalse(w.export_commands())
        self.assertEqual(destination.read_bytes(),b'original')
