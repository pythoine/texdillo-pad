from __future__ import annotations

import json
import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "texdillo_pad"
APP = (PKG / "app.py").read_text(encoding="utf-8")
WIDGETS = (PKG / "library_widgets.py").read_text(encoding="utf-8")
HELP = (PKG / "help_dialogs.py").read_text(encoding="utf-8")
CONTROLLERS = "\n".join((PKG / name).read_text(encoding="utf-8") for name in ("document_controller.py", "library_controller.py", "dialog_helpers.py"))
PREFS = (PKG / "preferences.py").read_text(encoding="utf-8")
PDF = (PKG / "pdf_preview.py").read_text(encoding="utf-8")
COMPILER = (PKG / "compiler.py").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")


class Corrective024Tests(unittest.TestCase):
    def test_version_identity(self):
        self.assertIn('APP_VERSION = "0.3.5"', (PKG / "__init__.py").read_text(encoding="utf-8"))
        component = json.loads((ROOT / "suite-pythoine-component.json").read_text(encoding="utf-8"))
        self.assertEqual(component["version"], "0.3.5")
        self.assertIn("Current release: **0.3.5**", README)

    def test_diagnostics_is_detached(self):
        for token in ("diagnostics_dock", "_request_diagnostics_visibility", "_probe_diagnostics_layout_settle"):
            self.assertNotIn(token, APP + WIDGETS + HELP + CONTROLLERS)
        self.assertNotIn('"show_diagnostics"', PREFS)
        self.assertIn('"F4"', APP)
        self.assertNotIn("compact_errors", COMPILER)
        source = (PKG / "diagnostics.py").read_text()
        for token in ("QtPdf", "QDockWidget", "QPdfView", "splitter", ".exec("):
            self.assertNotIn(token, source)
        self.assertIn("class DiagnosticsPanel(QWidget)", source)
        self.assertIn("super().__init__(parent)", source)
        self.assertIn("self.diagnostics_splitter.addWidget(self.diagnostics_dialog)", APP)
        self.assertIn("setPlainText", source)

    def test_diagnostics_pdf_workaround_is_absent(self):
        self.assertNotIn("suspend_for_layout_change", PDF)
        self.assertNotIn("resume_after_layout_change", PDF)
        self.assertNotIn("_layout_suspend_state", PDF)

    def test_diagnostics_icons_are_original(self):
        expected = {"light": "a514aa8888669e695dd95d24044bda7910deae5d97c268a71aac75ee6100c04b", "dark": "e10c56e5fa1b13c66c3d1ac1d09fcc9016a5cad38c1d1c934785f92a6f993026"}
        for variant, digest in expected.items():
            self.assertEqual(hashlib.sha256((PKG / "assets/icons/commands" / variant / "diagnostics.png").read_bytes()).hexdigest(), digest)

    def test_public_readme_has_detached_diagnostics(self):
        self.assertIn("Compiler diagnostics in a resizable bottom panel or an independent detachable window", README)
        self.assertIn("**Diagnostics**", README)
        self.assertIn("| Diagnostics |", README)
        self.assertNotIn("Diagnostics visibility", README)


if __name__ == "__main__":
    unittest.main()
