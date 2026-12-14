from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
    from texdillo_pad.app import TexdilloPadWindow
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PyQt6/QtPdf runtime unavailable")
class Corrective021QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = TexdilloPadWindow()

    def tearDown(self):
        self.window.close()
        self.app.processEvents()

    def test_sidebar_categories_are_alphabetical(self):
        panel = self.window.command_library_sidebar
        labels = [panel.category_combo.itemText(i) for i in range(panel.category_combo.count())]
        self.assertEqual(labels, sorted(labels, key=str.casefold))

    def test_floating_categories_are_alphabetical(self):
        self.window.show_command_library()
        panel = self.window.command_library_dialog.panel
        labels = [panel.tabs.tabText(i) for i in range(panel.tabs.count())]
        self.assertEqual(labels, sorted(labels, key=str.casefold))

    def test_all_catalogue_rows_are_alphabetical(self):
        panel = self.window.command_library_sidebar
        panel._set_category_silently("All")
        panel.refresh()
        labels = []
        for i in range(panel.catalogue_list.count()):
            text = panel.catalogue_list.item(i).text()
            labels.append(text.split("  ", 1)[-1].split(" — ", 1)[0])
        self.assertEqual(labels, sorted(labels, key=str.casefold))


if __name__ == "__main__":
    unittest.main()
