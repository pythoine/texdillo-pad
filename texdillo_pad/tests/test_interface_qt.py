from __future__ import annotations

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication, QFrame, QScrollArea, QToolButton
    from texdillo_pad.app import TexdilloPadWindow
    QT_AVAILABLE = True
    QT_IMPORT_ERROR = ""
except Exception as error:  # pragma: no cover - depends on release host
    QApplication = None
    QFrame = QScrollArea = QToolButton = None
    TexdilloPadWindow = None
    QT_AVAILABLE = False
    QT_IMPORT_ERROR = str(error)


@unittest.skipUnless(QT_AVAILABLE, f"PyQt6/Qt runtime unavailable: {QT_IMPORT_ERROR}")
class InterfaceQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._temp = tempfile.TemporaryDirectory()
        os.environ["XDG_CONFIG_HOME"] = cls._temp.name
        cls.app = QApplication.instance() or QApplication([])

    @classmethod
    def tearDownClass(cls):
        cls._temp.cleanup()

    def make_window(self):
        window = TexdilloPadWindow()
        window.resize(620, 600)
        window.show()
        self.app.processEvents()
        return window

    def test_engine_menu_combo_and_preference_synchronise(self):
        window = self.make_window()
        try:
            for engine in ("pdflatex", "xelatex", "lualatex"):
                window.set_engine(engine, save=False, schedule=False)
                self.assertEqual(window.preferences["engine"], engine)
                self.assertEqual(window.engine_combo.currentText(), engine)
                self.assertTrue(window.engine_actions[engine].isChecked())
        finally:
            window.close()

    def test_appmenu_only_hides_and_restores_ribbon(self):
        window = self.make_window()
        try:
            window.set_toolbar_mode("appmenu", save=False)
            self.app.processEvents()
            self.assertFalse(window.ribbon.isVisible())
            self.assertTrue(window.menuBar().isEnabled())
            self.assertTrue(window.menuBar().isVisible())
            window.set_toolbar_mode("ribbon", save=False)
            self.app.processEvents()
            self.assertTrue(window.ribbon.isVisible())
            self.assertEqual(window.menuBar().isVisible(), window.menuBar().isNativeMenuBar())
        finally:
            window.close()

    def test_shortcut_registry_is_complete_and_unique(self):
        window = self.make_window()
        try:
            rows = window.shortcut_rows()
            names = [command for _group, command, _shortcut in rows]
            self.assertEqual(len(rows), len(set(rows)))
            for expected in ("New Window", "Rename", "Export Compiled PDF", "Exit", "Cut", "Copy", "Paste", "Select All", "Replace All", "Command Library", "Documentation"):
                self.assertTrue(any(name.replace("…", "") == expected for name in names), expected)
        finally:
            window.close()

    def test_each_ribbon_group_has_one_button_y_coordinate(self):
        window = self.make_window()
        try:
            for frame in window.ribbon.findChildren(QFrame, "ribbonSection"):
                buttons = frame.findChildren(QToolButton)
                if len(buttons) > 1:
                    ys = {button.geometry().y() for button in buttons}
                    self.assertEqual(len(ys), 1, frame.findChild(type(frame)).objectName() if frame.children() else "group")
        finally:
            window.close()


    def test_appmenu_hierarchy_matches_0_1_6_structure(self):
        window = self.make_window()
        try:
            top = [action.text().replace("&", "") for action in window.menuBar().actions()]
            self.assertEqual(top, ["File", "Edit", "Build", "Insert", "View", "Help"])

            insert_submenus = [action.menu().title().replace("&", "") for action in window.insert_menu.actions() if action.menu()]
            self.assertEqual(insert_submenus, ["Structure", "Text & Math", "Lists", "Objects", "References", "Command Library"])

            view_submenus = [action.menu().title().replace("&", "") for action in window.view_menu.actions() if action.menu()]
            self.assertEqual(view_submenus, ["Document View", "Editor", "Print View", "Command Library", "Toolbar"])
            self.assertNotIn(window.library_position_action, window.view_menu.actions())

            reference_actions = [action.text().replace("&", "") for action in window.insert_references_menu.actions() if not action.isSeparator()]
            self.assertEqual(reference_actions, ["Citation", "Reference", "Label"])
        finally:
            window.close()
    def test_narrow_ribbon_has_horizontal_overflow(self):
        window = self.make_window()
        try:
            for index in range(window.ribbon.count()):
                window.ribbon.setCurrentIndex(index)
                self.app.processEvents()
                page = window.ribbon.currentWidget()
                self.assertIsInstance(page, QScrollArea)
                self.assertGreaterEqual(page.horizontalScrollBar().maximum(), 0)
            self.assertTrue(any(window.ribbon.widget(i).horizontalScrollBar().maximum() > 0 for i in range(window.ribbon.count())))
        finally:
            window.close()


if __name__ == "__main__":
    unittest.main()
