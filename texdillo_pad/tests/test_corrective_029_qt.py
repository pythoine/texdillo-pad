"""Exercise the extracted application responsibilities with real Qt objects."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

@unittest.skipUnless(importlib.util.find_spec('PyQt6') is not None, 'PyQt6 unavailable')
class Corrective029QtTests(unittest.TestCase):
    def test_compatibility_exports_and_module_imports(self):
        from texdillo_pad import app, document_controller, library_controller, library_widgets, help_dialogs, dialog_helpers
        for name in ('CustomCommandDialog', 'CommandLibraryPanel', 'CommandLibraryDialog'):
            self.assertIs(getattr(app, name), getattr(library_widgets, name))
        self.assertIs(app.shortcut_tokens, help_dialogs.shortcut_tokens)
        self.assertIs(app.show_message, dialog_helpers.show_message)
        self.assertTrue(callable(document_controller.load_file))
        self.assertTrue(callable(library_controller.import_commands))

    def test_document_library_and_help_use_same_window(self):
        from PyQt6.QtWidgets import QApplication
        from texdillo_pad.app import TexdilloPadWindow
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'XDG_CONFIG_HOME':directory, 'APPDATA':directory}):
            w = TexdilloPadWindow()
            try:
                w.live_preview_action.setChecked(False)
                w.live_timer.stop()
                path = Path(directory)/'document.tex'
                path.write_text('Original\n', encoding='utf-8')
                self.assertTrue(w.load_file(path))
                w.editor.setPlainText('Edited\n')
                self.assertTrue(w.save())
                self.assertEqual(path.read_text(), 'Edited\n')
                self.assertTrue(w.command_specs())
                w.show_command_library()
                self.assertIsNotNone(w.command_library_dialog)
                w.show_shortcuts()
                self.assertIsNotNone(w.shortcuts_dialog)
                self.assertTrue(w.shortcut_rows())
                w.show_about()
                self.assertIsNotNone(w.about_dialog)
            finally:
                w.editor.mark_clean()
                w.close()
                app.processEvents()
