from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
    from texdillo_pad.app import TexdilloPadWindow
    QT_AVAILABLE = True
except Exception:
    QApplication = None
    TexdilloPadWindow = None
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PyQt6/Qt runtime unavailable")
class LibraryUX020QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.config = Path(self.temp.name) / "config"
        self.env = patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.config)}, clear=False)
        self.env.start()
        self.window = TexdilloPadWindow()
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window.close()
        self.env.stop()
        self.temp.cleanup()

    def test_sidebar_compact_and_floating_full(self):
        sidebar = self.window.command_library_sidebar
        self.assertTrue(sidebar.sidebar_mode)
        self.assertTrue(hasattr(sidebar, "category_combo"))
        self.assertTrue(hasattr(sidebar, "close_sidebar_button"))
        self.assertIsNone(sidebar.add_custom_button)
        self.assertIsNone(sidebar.edit_custom_button)
        self.assertIsNone(sidebar.remove_custom_button)
        self.assertIsNone(sidebar.import_button)
        self.assertIsNone(sidebar.export_button)
        self.assertEqual(sidebar._current_category(), "All")

        self.window.show_command_library()
        panel = self.window.command_library_dialog.panel
        self.assertFalse(panel.sidebar_mode)
        self.assertTrue(hasattr(panel, "tabs"))
        self.assertIsNotNone(panel.add_custom_button)
        self.assertIsNotNone(panel.import_button)
        self.assertEqual(panel._current_category(), "All")

    def test_close_and_ctrl_l_preserve_left_placement(self):
        self.window.set_command_library_sidebar_position("left")
        self.assertEqual(self.window.preferences["command_library_sidebar_position"], "left")
        self.assertFalse(self.window._command_library_sidebar_shortcut_hidden)
        self.assertTrue(self.window.command_library_sidebar.isVisible())

        self.window.close_command_library_sidebar()
        self.assertEqual(self.window.preferences["command_library_sidebar_position"], "left")
        self.assertTrue(self.window._command_library_sidebar_shortcut_hidden)
        self.assertFalse(self.window.command_library_sidebar.isVisible())

        self.window.command_library_action.trigger()
        self.assertEqual(self.window.preferences["command_library_sidebar_position"], "left")
        self.assertFalse(self.window._command_library_sidebar_shortcut_hidden)
        self.assertTrue(self.window.command_library_sidebar.isVisible())

    def test_floating_only_ctrl_l_toggles_dialog(self):
        self.window.set_command_library_sidebar_position("disabled")
        self.window.command_library_action.trigger()
        self.assertIsNotNone(self.window.command_library_dialog)
        self.assertTrue(self.window.command_library_dialog.isVisible())
        self.window.command_library_action.trigger()
        self.assertTrue(self.window.command_library_dialog is None or not self.window.command_library_dialog.isVisible())


if __name__ == "__main__":
    unittest.main()
