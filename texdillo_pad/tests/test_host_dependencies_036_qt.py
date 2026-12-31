"""Qt integration for the usability corrective; no real system installation."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
    from texdillo_pad.app import TexdilloPadWindow
    from texdillo_pad.dependency_dialog import RuntimeDependenciesDialog
    from texdillo_pad.host_dependencies import InstallPlan
    from texdillo_pad.pdf_preview import PDF_AVAILABLE
except ImportError:
    PDF_AVAILABLE = False


@unittest.skipUnless(PDF_AVAILABLE, "PyQt6/QtPdf unavailable")
class HostDependencyQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"XDG_CONFIG_HOME": self.temp.name, "APPDATA": self.temp.name})
        self.env.start()
        self.discover = patch("texdillo_pad.app.find_tools", return_value={})
        self.mock_find = self.discover.start()
        self.w = TexdilloPadWindow()
        self.w.show()
        self.app.processEvents()

    def tearDown(self):
        if self.w._runtime_dialog is not None:
            self.w._runtime_dialog.reject()
        self.w.editor.mark_clean()
        self.w.close()
        self.app.processEvents()
        self.discover.stop()
        self.env.stop()
        self.temp.cleanup()

    def test_missing_runtime_visible_before_compile_and_source_remains_editable(self):
        self.assertTrue(self.w.runtime_button.isVisible())
        self.assertIn("not installed", self.w.engine_actions["pdflatex"].text())
        self.assertFalse(self.w.engine_combo.itemIcon(0).isNull())
        self.assertFalse(self.w.live_timer.isActive())
        self.w.editor.insertPlainText("editable")
        self.assertIn("editable", self.w.editor.toPlainText())
        self.assertFalse(self.w.live_timer.isActive())
        with patch.object(self.w, "show_runtime_dependencies") as show, \
                patch.object(self.w.compiler, "compile_snapshot") as compile:
            self.w.quick_compile_action.trigger()
            show.assert_called_once()
            compile.assert_not_called()

    def test_refresh_updates_both_surfaces_and_resumes_live_without_relaunch(self):
        self.mock_find.return_value = {name: "/tools/" + name for name in
                                      ("pdflatex", "xelatex", "lualatex", "bibtex", "biber")}
        self.w.refresh_runtime_dependencies()
        self.assertTrue(self.w.runtime_button.isHidden())
        self.assertEqual(self.w.engine_actions["pdflatex"].text(), "pdfLaTeX")
        self.assertTrue(self.w.engine_combo.itemIcon(0).isNull())
        self.assertTrue(self.w.live_timer.isActive())
        self.w.live_timer.stop()

    def test_shared_shortcuts_work_with_local_menu_hidden(self):
        self.w.set_toolbar_mode("ribbon", save=False)
        self.w.editor.setFocus()
        self.app.processEvents()
        self.assertEqual(self.w.menuBar().isVisible(), self.w.menuBar().isNativeMenuBar())
        self.assertIn(self.w.show_diagnostics_action, self.w.actions())
        QTest.keyClick(self.w.editor, Qt.Key.Key_F4)
        self.app.processEvents()
        self.assertTrue(self.w.show_diagnostics_action.isChecked())
        self.w.appmenu_only_action.trigger()
        self.app.processEvents()
        self.assertTrue(self.w.menuBar().isVisible())
        self.assertFalse(self.w.ribbon.isVisible())
        QTest.keyClick(self.w.editor, Qt.Key.Key_F4)
        self.app.processEvents()
        self.assertFalse(self.w.show_diagnostics_action.isChecked())

    def test_install_is_explicit_and_cancel_does_not_launch_process(self):
        plan = InstallPlan("Test", sys.executable, ("--version",), "Test install", "https://miktex.org/")
        with patch("texdillo_pad.dependency_dialog.installation_plan", return_value=plan), \
                patch("texdillo_pad.dependency_dialog.find_tools", return_value={}):
            dialog = RuntimeDependenciesDialog(self.w)
            with patch.object(dialog, "_launch") as launch, \
                    patch("texdillo_pad.dependency_dialog.confirm_message", return_value=False):
                dialog.install_button.click()
                launch.assert_not_called()
            dialog.reject()

    def test_install_rechecks_build_state_after_confirmation(self):
        plan = InstallPlan("Test", sys.executable, ("--version",), "Test install", "https://miktex.org/")
        with patch("texdillo_pad.dependency_dialog.installation_plan", return_value=plan), \
                patch("texdillo_pad.dependency_dialog.find_tools", return_value={}):
            dialog = RuntimeDependenciesDialog(self.w, can_install=lambda: True)
            with patch.object(dialog, "can_install", side_effect=(True, False)), \
                    patch("texdillo_pad.dependency_dialog.confirm_message", return_value=True), \
                    patch.object(dialog, "_launch") as launch:
                dialog.install()
                launch.assert_not_called()
                self.assertFalse(dialog.busy)
            dialog.reject()

    def test_installer_completion_rechecks_and_verifies_private_sample(self):
        plan = InstallPlan("Test", sys.executable, ("--version",), "Test install", "https://miktex.org/")
        tools = {}
        with patch("texdillo_pad.dependency_dialog.installation_plan", return_value=plan), \
                patch("texdillo_pad.dependency_dialog.find_tools", side_effect=lambda: dict(tools)):
            dialog = RuntimeDependenciesDialog(self.w)
            original_launch = dialog._launch
            def fake_launch(program, args, env, cwd):
                if dialog._stage == "install":
                    tools["pdflatex"] = sys.executable
                    return original_launch(sys.executable, ("--version",), env, cwd)
                self.assertEqual(dialog._stage, "verify")
                self.assertTrue((Path(cwd) / "check.tex").is_file())
                # Exercise real QProcess lifecycle without requiring an installed TeX distribution.
                return original_launch(sys.executable, ("-c", "from pathlib import Path; Path('check.pdf').write_bytes(b'%PDF-1.7')"), env, cwd)
            with patch.object(dialog, "_launch", side_effect=fake_launch), \
                    patch("texdillo_pad.dependency_dialog.confirm_message", return_value=True):
                dialog.install()
                for _ in range(200):
                    if not dialog.busy:
                        break
                    QTest.qWait(10)
                self.assertFalse(dialog.busy)
                self.assertEqual(dialog.table.item(0, 1).text(), "Verified")
                self.assertIn("Installer completed.", dialog.summary.text())
                self.assertIn("missing 4", dialog.summary.text())
                self.assertIsNone(dialog._temp)
            dialog.reject()

    def test_verification_rejects_successful_process_without_pdf(self):
        with patch("texdillo_pad.dependency_dialog.find_tools", return_value={"pdflatex": sys.executable}):
            dialog = RuntimeDependenciesDialog(self.w)
            original_launch = dialog._launch
            with patch.object(dialog, "_launch", side_effect=lambda program, args, env, cwd:
                              original_launch(sys.executable, ("--version",), env, cwd)):
                dialog.verify()
                for _ in range(200):
                    if not dialog.busy:
                        break
                    QTest.qWait(10)
                self.assertFalse(dialog.busy)
                self.assertEqual(dialog.table.item(0, 1).text(), "Failed")
                self.assertIn("failed 1", dialog.summary.text())
            dialog.reject()

    def test_stop_verification_does_not_mark_unverified_tools_as_passed(self):
        with patch("texdillo_pad.dependency_dialog.find_tools", return_value={
                    "pdflatex": sys.executable, "xelatex": sys.executable}):
            dialog = RuntimeDependenciesDialog(self.w)
            original_launch = dialog._launch
            with patch.object(dialog, "_launch", side_effect=lambda program, args, env, cwd:
                              original_launch(sys.executable, ("-c", "import time; time.sleep(30)"), env, cwd)):
                dialog.verify()
                QTest.qWait(40)
                dialog.cancel_verification()
                for _ in range(200):
                    if not dialog.busy:
                        break
                    QTest.qWait(10)
                self.assertFalse(dialog.busy)
                self.assertEqual(dialog.table.item(0, 1).text(), "Not verified")
                self.assertEqual(dialog.table.item(1, 1).text(), "Found")
                self.assertIn("Verification stopped", dialog.summary.text())
                self.assertIsNone(dialog._temp)
            dialog.reject()


if __name__ == "__main__":
    unittest.main()
