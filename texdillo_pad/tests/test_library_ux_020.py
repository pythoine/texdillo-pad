from __future__ import annotations

import unittest
from pathlib import Path

from texdillo_pad.preferences import normalise_preferences

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "texdillo_pad"
APP = (PKG / "app.py").read_text(encoding="utf-8")
WIDGETS = (PKG / "library_widgets.py").read_text(encoding="utf-8")
HELP = (PKG / "help_dialogs.py").read_text(encoding="utf-8")
CONTROLLERS = "\n".join((PKG / name).read_text(encoding="utf-8") for name in ("document_controller.py", "library_controller.py", "dialog_helpers.py"))
README = (ROOT / "README.md").read_text(encoding="utf-8")


class LibraryUX020SourceTests(unittest.TestCase):
    def test_license_is_root_owned(self):
        self.assertTrue((ROOT / "LICENSE").is_file())
        self.assertFalse((PKG / "LICENSE").exists())

    def test_sidebar_is_compact_and_floating_library_keeps_management(self):
        panel = WIDGETS.split("class CommandLibraryPanel(QWidget):", 1)[1].split("class CommandLibraryDialog(QDialog):", 1)[0]
        self.assertIn("sidebar_mode: bool = False", panel)
        self.assertIn("self.category_combo = QComboBox(self)", panel)
        self.assertIn('self.close_sidebar_button.setText("×")', panel)
        self.assertIn("self.catalogue_list = QListWidget(self)", panel)
        self.assertIn("if not self.sidebar_mode:", panel)
        self.assertIn('self.add_custom_button = QPushButton("Add Custom…", self)', panel)
        self.assertIn('self.import_button = QPushButton("Import…", self)', panel)

    def test_favourites_default_is_context_aware(self):
        self.assertIn("def _has_current_language_favourites(self)", WIDGETS)
        self.assertIn('return "Favourites" if self._has_current_language_favourites() else "All"', WIDGETS)
        self.assertIn('if self._current_category() == "Favourites" and not self._has_current_language_favourites():', WIDGETS)

    def test_ctrl_l_and_sidebar_close_are_placement_aware_and_transient(self):
        self.assertIn('self.command_library_action = self._action("Command Library…", self.toggle_command_library_visibility, "Ctrl+L"', APP)
        self.assertNotIn("Ctrl+Alt+L", APP)
        close = APP.split("def close_command_library_sidebar(self)", 1)[1].split("def set_command_library_sidebar_hidden", 1)[0]
        self.assertIn("self.set_command_library_sidebar_hidden(True)", close)
        self.assertNotIn("_save_preferences", close)
        self.assertNotIn("set_command_library_sidebar_position", close)

    def test_sidebar_width_preference_is_bounded(self):
        self.assertEqual(normalise_preferences({"command_library_sidebar_width": 50})["command_library_sidebar_width"], 220)
        self.assertEqual(normalise_preferences({"command_library_sidebar_width": 444})["command_library_sidebar_width"], 444)
        self.assertEqual(normalise_preferences({"command_library_sidebar_width": 5000})["command_library_sidebar_width"], 800)

    def test_public_readme_paths_match_020_tree(self):
        self.assertIn("Current release: **0.3.2**", README)
        self.assertIn("LICENSE\nmain.py", README)
        self.assertIn("texdillo_pad/", README)
        self.assertIn("texdillo_pad/requirements.txt", README)
        self.assertIn("texdillo_pad/qa/static-qa.sh", README)
        self.assertIn("See `LICENSE` for the complete license text.", README)
        self.assertIn("| Command Library | `Ctrl+L` |", README)


if __name__ == "__main__":
    unittest.main()
