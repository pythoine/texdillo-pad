from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = (ROOT / "texdillo_pad" / "app.py").read_text(encoding="utf-8")
MENU = APP.split("    def _build_menus(self) -> None:", 1)[1].split("    def _build_ribbon(self) -> None:", 1)[0]


class AppMenuStructureTests(unittest.TestCase):
    def test_top_level_menus_remain_six_established_menus(self):
        for term in (
            'bar.addMenu("&File")',
            'bar.addMenu("&Edit")',
            'bar.addMenu("&Build")',
            'bar.addMenu("&Insert")',
            'bar.addMenu("&View")',
            'bar.addMenu("&Help")',
        ):
            self.assertIn(term, MENU)

    def test_insert_is_semantically_grouped(self):
        for title in ("Structure", "Text && Math", "Lists", "Objects", "References", "Command Library"):
            self.assertIn(f'self.insert_menu.addMenu("{title}")', MENU)
        self.assertIn('self.label_action', MENU)
        self.assertIn('add_grouped(self.insert_references_menu, "Insert", self.cite_action, self.ref_action, self.label_action)', MENU)

    def test_view_is_semantically_grouped(self):
        for title in ("Document View", "Editor", "Print View", "Command Library", "Toolbar"):
            self.assertIn(f'self.view_menu.addMenu("{title}")', MENU)
        self.assertNotIn("self.library_position_action", MENU)

    def test_build_retains_tex_engine_and_detached_diagnostics(self):
        self.assertIn('self.engine_menu = self.build_menu.addMenu("TeX Engine")', MENU)
        self.assertNotIn('diagnostics_dock', MENU)
        self.assertIn('show_diagnostics_action', MENU)

    def test_actions_are_reused_not_recreated_for_menu_commands(self):
        # Dynamic Library-placement actions are the sole menu-local actions.
        self.assertEqual(MENU.count("QAction(label, self, checkable=True)"), 1)
        self.assertNotIn('QAction("Compile"', MENU)
        self.assertNotIn('QAction("Save"', MENU)
        self.assertNotIn('QAction("Documentation"', MENU)


if __name__ == "__main__":
    unittest.main()
