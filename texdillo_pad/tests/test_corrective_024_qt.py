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
            before = window.preview.size()
            action.trigger()
            self.app.processEvents()
            dialog = window.diagnostics_dialog
            self.assertTrue(dialog.isVisible())
            self.assertTrue(dialog.isWindow())
            self.assertFalse(dialog.isModal())
            self.assertEqual(dialog.windowTitle(), "Untitled — Diagnostics — Texdillo Pad")
            self.assertEqual(window.preview.size(), before)
            dialog.close()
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
