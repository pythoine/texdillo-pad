from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication, QComboBox, QLineEdit, QTableWidget
    from texdillo_pad.app import CommandLibraryPanel, TexdilloPadWindow
    QT_AVAILABLE = True
except Exception:
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PyQt6 unavailable")
class Corrective018QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(["texdillopad-test"])

    def make_window(self):
        window = TexdilloPadWindow()
        self.addCleanup(window.close)
        return window

    def test_empty_favourites_library_opens_all(self):
        window = self.make_window()
        window.favourite_commands.clear()
        panel = CommandLibraryPanel(window)
        self.addCleanup(panel.close)
        panel.refresh()
        self.assertEqual(panel.tabs.tabText(panel.tabs.currentIndex()), "All")

    def test_shortcuts_dialog_uses_native_search_combo_and_table(self):
        window = self.make_window()
        window.show_shortcuts()
        dialog = window.shortcuts_dialog
        self.assertIsNotNone(dialog)
        assert dialog is not None
        self.addCleanup(dialog.close)
        self.assertIsNotNone(dialog.findChild(QLineEdit))
        self.assertIsNotNone(dialog.findChild(QComboBox, "keyboardShortcutsMenu"))
        table = dialog.findChild(QTableWidget)
        self.assertIsNotNone(table)
        assert table is not None
        self.assertEqual(table.columnCount(), 2)
        self.assertGreater(table.rowCount(), 0)

    def test_shortcuts_dialog_is_single_instance(self):
        window = self.make_window()
        window.show_shortcuts()
        first = window.shortcuts_dialog
        window.show_shortcuts()
        self.assertIs(window.shortcuts_dialog, first)


if __name__ == "__main__":
    unittest.main()
