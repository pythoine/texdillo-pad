from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtGui import QKeySequence
    from PyQt6.QtWidgets import QApplication, QDockWidget
    from texdillo_pad.app import TexdilloPadWindow
    QT_AVAILABLE = True
except Exception:
    QApplication = None
    QDockWidget = None
    TexdilloPadWindow = None
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PyQt6/QtPdf unavailable")
class Corrective024QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_window_has_detached_diagnostics_action_and_no_dock(self):
        window = TexdilloPadWindow()
        try:
            window.live_timer.stop()
            window.show()
            self.app.processEvents()
            self.assertFalse(hasattr(window, "diagnostics_dock"))
            self.assertFalse(any(dock.windowTitle() == "Diagnostics" for dock in window.findChildren(QDockWidget)))
            action = window.show_diagnostics_action
            self.assertEqual(action.shortcut(), QKeySequence("F4"))
            self.assertTrue(window.diagnostics_dialog.isHidden())
            before = window.preview.size()
            view = window.preview.view
            parent = view.parent()
            action.trigger()
            self.app.processEvents()
            dialog = window.diagnostics_dialog
            self.assertTrue(dialog.isVisible())
            self.assertFalse(dialog.isWindow())
            self.assertIs(dialog.parent(), window.diagnostics_splitter)
            self.assertIs(dialog.window(), window)
            self.assertIs(window.diagnostics_splitter.widget(0), window.workspace_splitter)
            self.assertEqual(dialog.windowTitle(), "Untitled — Diagnostics — Texdillo Pad")
            self.assertIs(window.preview.view, view)
            self.assertIs(view.parent(), parent)
            dialog.close()
            self.app.processEvents()
            self.assertEqual(window.preview.size(), before)
            self.assertFalse(action.isChecked())
            action.trigger()
            self.assertIs(window.diagnostics_dialog, dialog)
            self.assertTrue(dialog.output.isReadOnly())
        finally:
            window.editor.document().setModified(False)
            window.close()
            self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
