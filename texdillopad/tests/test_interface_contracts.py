from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
APP = (ROOT / "texdillopad" / "app.py").read_text(encoding="utf-8")


class InterfaceContractTests(unittest.TestCase):
    def test_appmenu_exposes_all_tex_engines(self):
        self.assertIn('self.engine_menu = self.build_menu.addMenu("TeX Engine")', APP)
        self.assertIn('for engine in ENGINE_NAMES:', APP)
        self.assertIn('self.engine_menu.addAction(self.engine_actions[engine])', APP)
        self.assertIn('self.engine_action_group.setExclusive(True)', APP)

    def test_engine_controls_share_one_canonical_setter(self):
        self.assertIn('def set_engine(self, engine: str, *, save: bool = True, schedule: bool = True)', APP)
        self.assertIn('self.set_engine(self.preferences.get("engine", "pdflatex"), save=False, schedule=False)', APP)
        self.assertIn('self.set_engine(engine)', APP)
        self.assertIn('engine = self.preferences.get("engine", "pdflatex")', APP)

    def test_shortcuts_are_discovered_from_live_actions(self):
        start = APP.index('    def shortcut_rows(self)')
        end = APP.index('    def show_about(self)', start)
        region = APP[start:end]
        self.assertIn('self.findChildren(QAction)', region)
        self.assertIn('action.shortcut().toString', region)
        self.assertIn('texdillopad_menu_group', region)
        self.assertNotIn('("File", self.new_action)', region)
        self.assertNotIn('rows = [', region)

    def test_ribbon_is_single_row_with_horizontal_overflow(self):
        self.assertIn('grid.addWidget(control, 0, target_column', APP)
        self.assertNotIn('grid.addWidget(control, row, col', APP)
        self.assertIn('ScrollBarAsNeeded', APP)
        self.assertIn('ScrollBarAlwaysOff', APP)
        self.assertIn('pan_from_wheel_event', APP)

    def test_appmenu_only_remains_recoverable(self):
        self.assertIn('self.toolbar_menu = self.view_menu.addMenu("Toolbar")', APP)
        self.assertIn('self.ribbon_toolbar_action', APP)
        self.assertIn('self.appmenu_only_action', APP)
        self.assertIn('self.ribbon.setVisible(ribbon_visible)', APP)
        self.assertIn('self.menuBar().setVisible(True)', APP)


if __name__ == "__main__":
    unittest.main()
