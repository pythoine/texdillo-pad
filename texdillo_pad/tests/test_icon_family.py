from __future__ import annotations

import hashlib
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "texdillo_pad"
COMMAND_ROOT = PKG / "assets" / "icons" / "commands"
APP_SOURCE = (PKG / "app.py").read_text(encoding="utf-8")


class IconFamilyTests(unittest.TestCase):
    def test_light_and_dark_families_are_exactly_68_and_match(self):
        sets = {}
        for variant in ("light", "dark"):
            paths = sorted((COMMAND_ROOT / variant).glob("*.png"))
            self.assertEqual(len(paths), 68)
            sets[variant] = {path.stem for path in paths}
        self.assertEqual(sets["light"], sets["dark"])

    def test_all_68_action_mappings_use_distinct_existing_keys(self):
        region = APP_SOURCE.split("for action, icon_key in (", 1)[1].split("):\n            self._set_action_icon_key", 1)[0]
        mappings = re.findall(r'\(self\.([A-Za-z0-9_]+), "([^"]+)"\)', region)
        self.assertEqual(len(mappings), 68)
        keys = [key for _action, key in mappings]
        self.assertEqual(len(set(keys)), 68)
        assets = {path.stem for path in (COMMAND_ROOT / "light").glob("*.png")}
        self.assertEqual(set(keys), assets)

    def test_no_duplicate_glyph_files_within_either_theme(self):
        for variant in ("light", "dark"):
            seen = {}
            for path in sorted((COMMAND_ROOT / variant).glob("*.png")):
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertNotIn(digest, seen, f"duplicate {variant} glyph: {seen.get(digest)} and {path.name}")
                seen[digest] = path.name

    def test_pngs_are_64x64_8bit_rgba(self):
        signature = b"\x89PNG\r\n\x1a\n"
        for variant in ("light", "dark"):
            for path in sorted((COMMAND_ROOT / variant).glob("*.png")):
                data = path.read_bytes()
                self.assertTrue(data.startswith(signature), path)
                self.assertEqual(data[12:16], b"IHDR", path)
                width, height = struct.unpack(">II", data[16:24])
                bit_depth = data[24]
                colour_type = data[25]
                self.assertEqual((width, height), (64, 64), path)
                self.assertEqual(bit_depth, 8, path)
                self.assertEqual(colour_type, 6, path)  # RGBA

    def test_previously_reused_commands_now_have_specific_keys(self):
        expected = {
            "new_window_action": "new-window",
            "rename_action": "rename",
            "save_exit_action": "save-exit",
            "exit_action": "exit",
            "cut_action": "cut",
            "replace_all_action": "replace-all",
            "ribbon_toolbar_action": "ribbon-toolbar",
            "appmenu_only_action": "appmenu-only",
        }
        region = APP_SOURCE.split("for action, icon_key in (", 1)[1].split("):\n            self._set_action_icon_key", 1)[0]
        mappings = dict(re.findall(r'\(self\.([A-Za-z0-9_]+), "([^"]+)"\)', region))
        for action, key in expected.items():
            self.assertEqual(mappings.get(action), key)


if __name__ == "__main__":
    unittest.main()
