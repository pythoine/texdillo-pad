from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
APP = (ROOT / "texdillo_pad" / "app.py").read_text(encoding="utf-8")
HELP = (ROOT / "texdillo_pad" / "help_dialogs.py").read_text(encoding="utf-8")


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

    def test_shortcuts_are_discovered_recursively_from_live_menus(self):
        start = HELP.index('def _shortcut_catalog(self)')
        end = HELP.index('def show_about(self)', start)
        region = HELP[start:end]
        self.assertIn('for action in menu.actions()', region)
        self.assertIn('submenu = action.menu()', region)
        self.assertIn('entries.extend(collect(submenu))', region)
        self.assertIn('action.shortcut().toString', region)
        for menu in ('file_menu', 'edit_menu', 'build_menu', 'insert_menu', 'view_menu', 'help_menu'):
            self.assertIn(f'collect(self.{menu})', region)
        self.assertNotIn('("File", self.new_action)', region)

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
        self.assertIn('bar.setVisible(not ribbon_visible or bar.isNativeMenuBar())', APP)

    def test_appmenu_is_grouped_without_new_top_level_menus(self):
        for term in (
            'self.insert_structure_menu = self.insert_menu.addMenu("Structure")',
            'self.insert_text_math_menu = self.insert_menu.addMenu("Text && Math")',
            'self.insert_lists_menu = self.insert_menu.addMenu("Lists")',
            'self.insert_objects_menu = self.insert_menu.addMenu("Objects")',
            'self.insert_references_menu = self.insert_menu.addMenu("References")',
            'self.document_view_menu = self.view_menu.addMenu("Document View")',
            'self.editor_view_menu = self.view_menu.addMenu("Editor")',
            'self.print_view_menu = self.view_menu.addMenu("Print View")',
        ):
            self.assertIn(term, APP)
        menu_region = APP.split('    def _build_menus(self) -> None:', 1)[1].split('    def _build_ribbon(self) -> None:', 1)[0]
        self.assertNotIn('self.library_position_action', menu_region)


if __name__ == "__main__":
    unittest.main()
