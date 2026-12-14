from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "texdillo_pad"
APP = (PKG / "app.py").read_text(encoding="utf-8")
WIDGETS = (PKG / "library_widgets.py").read_text(encoding="utf-8")
HELP = (PKG / "help_dialogs.py").read_text(encoding="utf-8")
CONTROLLERS = "\n".join((PKG / name).read_text(encoding="utf-8") for name in ("document_controller.py", "library_controller.py", "dialog_helpers.py"))
LATEX = (PKG / "latex_commands.py").read_text(encoding="utf-8")
PDF = (PKG / "pdf_preview.py").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")


class Corrective021Tests(unittest.TestCase):
    def test_identity_and_detached_diagnostics(self):
        self.assertIn('APP_VERSION = "0.3.2"', (PKG / "__init__.py").read_text(encoding="utf-8"))
        manifest = json.loads((ROOT / "suite-pythoine-component.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "0.3.2")
        self.assertIn("show_diagnostics_action", APP)
        self.assertIn('"F4"', APP)
        self.assertIn("Diagnostics |", README)

    def test_library_categories_and_rows_have_one_alphabetical_contract(self):
        self.assertIn('sorted(("Favourites", "All", *COMMAND_CATEGORIES), key=str.casefold)', WIDGETS)
        self.assertIn('sorted({spec.category for spec in BUILTIN_COMMANDS} | {"Custom"}, key=str.casefold)', LATEX)
        self.assertIn('key=lambda spec: (spec.label.casefold(), spec.category.casefold(), spec.key.casefold())', APP + CONTROLLERS)

    def test_diagnostics_pdf_workarounds_are_removed(self):
        self.assertNotIn("QStackedWidget", PDF)
        self.assertNotIn("setCurrentWidget", PDF)
        self.assertIn("self.view.setDocument(self._empty_document)", PDF)
        self.assertNotIn("suspend_for_layout_change", PDF)
        self.assertNotIn("resume_after_layout_change", PDF)

    def test_public_readme_changes_are_current_and_truthful(self):
        self.assertIn("Current release: **0.3.2**", README)
        self.assertIn('| Diagnostics |', README)


if __name__ == "__main__":
    unittest.main()
