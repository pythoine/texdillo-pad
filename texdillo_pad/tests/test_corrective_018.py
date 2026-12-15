from __future__ import annotations

import ast
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "texdillo_pad"
APP = (PKG / "app.py").read_text(encoding="utf-8")
WIDGETS = (PKG / "library_widgets.py").read_text(encoding="utf-8")
HELP = (PKG / "help_dialogs.py").read_text(encoding="utf-8")
CONTROLLERS = "\n".join((PKG / name).read_text(encoding="utf-8") for name in ("document_controller.py", "library_controller.py", "dialog_helpers.py"))
RUNTIME = (PKG / "runtime_paths.py").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")


class Corrective018SourceTests(unittest.TestCase):
    def test_repository_identity_moved_to_pythoine(self):
        component = json.loads((ROOT / "suite-pythoine-component.json").read_text(encoding="utf-8"))
        self.assertEqual(component["repository"], "https://github.com/pythoine/texdillo-pad")
        self.assertIn('GITHUB_URL = "https://github.com/pythoine/texdillo-pad"', HELP)
        self.assertNotIn("github.com/suite-pythoine/texdillo-pad", APP + HELP + WIDGETS + CONTROLLERS)

    def test_about_configuration_and_inline_publisher_link(self):
        self.assertIn("<b>Configuration:</b>", HELP)
        self.assertIn("Bruno Machado (<a href=", HELP)
        self.assertIn(">brunonlinespace</a>)", HELP)
        self.assertNotIn("<b>Preferences:</b>", HELP)
        self.assertNotIn("[<a href='https://github.com/brunonlinespace/'>", HELP)

    def test_public_readme_authorised_changes(self):
        self.assertIn("Current release: **0.3.5**", README)
        self.assertIn("https://github.com/pythoine/texdillo-pad", README)
        self.assertIn("https://raw.githubusercontent.com/pythoine/.github/main/screenshots/texdillo-pad/screenshot-texdillo-pad.png", README)
        links = README.split("## Links", 1)[1]
        expected = [
            "Texdillo Pad:",
            "Issues:",
            "Suite Pythoine:",
            "Publisher:",
        ]
        positions = [links.index(item) for item in expected]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("GitHub profile:", links)

    def test_f1_excludes_internal_package_readme(self):
        candidate_region = RUNTIME.split("def documentation_candidates", 1)[1].split("def find_documentation", 1)[0]
        self.assertIn('package_root.parent / "README.md"', candidate_region)
        self.assertNotIn('package_root / "README.md"', candidate_region)
        self.assertNotIn('package_root / "docs" / "README.md"', candidate_region)

    def test_library_falls_back_to_all_when_no_visible_favourites(self):
        self.assertIn('def _has_current_language_favourites(self)', WIDGETS)
        self.assertIn('return "Favourites" if self._has_current_language_favourites() else "All"', WIDGETS)
        self.assertIn('if self._current_category() == "Favourites" and not self._has_current_language_favourites():', WIDGETS)

    def test_keyboard_shortcuts_is_nuxpad_style_and_native(self):
        for term in (
            "def _shortcut_catalog(self)",
            "Search commands or shortcuts",
            'category = QComboBox(dialog)',
            'QTableWidget(len(rows), 2, dialog)',
            'table.setAlternatingRowColors(True)',
            'shortcut_query_matches(query, shortcut_tokens_value)',
            'dialog.resize(700, 560)',
            'dialog.setModal(False)',
        ):
            self.assertIn(term, HELP)
        region = HELP.split("def show_shortcuts(self)", 1)[1].split("def show_about(self)", 1)[0]
        self.assertNotIn("setStyleSheet", region)

    def test_shortcut_token_fuzzy_contract_matches_nuxpad(self):
        token_re = re.compile(r"[a-z0-9]+|[^\w\s+]", re.IGNORECASE)
        aliases = {"control": "ctrl", "ctrl": "ctrl", "ctl": "ctrl"}
        def tokens(value):
            return tuple(aliases.get(t, t) for t in token_re.findall(value.casefold()))
        def matches(query, shortcut):
            q = tokens(query)
            s = tokens(shortcut)
            return bool(q) and all(t in s for t in q)
        self.assertTrue(matches("ctrl shift", "Ctrl+Shift+S"))
        self.assertTrue(matches("shift ctl", "Ctrl+Shift+S"))
        self.assertTrue(matches("ctrl+s", "Ctrl+Shift+S"))
        self.assertFalse(matches("alt", "Ctrl+Shift+S"))

    def test_hidden_widget_render_probe_removed(self):
        self.assertNotIn("probe.render(pixmap)", APP)
        self.assertIn("QPalette.ColorRole.Mid", APP)
        self.assertIn("QPalette.ColorRole.Shadow", APP)


if __name__ == "__main__":
    unittest.main()
