from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from texdillo_pad.runtime_paths import _resource_root, command_icon_path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "texdillo_pad"
SOURCE_ASSETS = PKG / "assets"


class RuntimeResourceResolutionTests(unittest.TestCase):
    def _assert_complete_icon_family(self, package_root: Path) -> None:
        logo = package_root / "assets" / "icons" / "texdillopad.png"
        self.assertTrue(logo.is_file(), f"application logo missing from {package_root}")

        source_light = sorted((SOURCE_ASSETS / "icons" / "commands" / "light").glob("*.png"))
        source_dark = sorted((SOURCE_ASSETS / "icons" / "commands" / "dark").glob("*.png"))
        self.assertEqual(len(source_light), 68)
        self.assertEqual(len(source_dark), 68)
        self.assertEqual({p.name for p in source_light}, {p.name for p in source_dark})

        for variant, source_paths in (("light", source_light), ("dark", source_dark)):
            for source in source_paths:
                resolved = command_icon_path(package_root, variant, source.stem)
                self.assertTrue(resolved.is_file(), f"missing {variant} command icon: {source.name}")

    def test_portable_resources_resolve_from_package_directory(self):
        resolved = _resource_root(PKG / "runtime_paths.py", None)
        self.assertEqual(resolved, PKG.resolve())
        self._assert_complete_icon_family(resolved)

    def test_package_preserving_frozen_layout_resolves_all_application_icons(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "_MEIPASS"
            package = bundle / "texdillo_pad"
            package.mkdir(parents=True)
            (package / "runtime_paths.py").write_text("# simulated frozen module\n", encoding="utf-8")
            shutil.copytree(SOURCE_ASSETS, package / "assets")

            resolved = _resource_root(package / "runtime_paths.py", bundle)
            self.assertEqual(resolved, package.resolve())
            self._assert_complete_icon_family(resolved)

    def test_legacy_flattened_frozen_layout_remains_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "_MEIPASS"
            package = bundle / "texdillo_pad"
            package.mkdir(parents=True)
            (package / "runtime_paths.py").write_text("# simulated frozen module\n", encoding="utf-8")
            shutil.copytree(SOURCE_ASSETS, bundle / "assets")

            resolved = _resource_root(package / "runtime_paths.py", bundle)
            self.assertEqual(resolved, bundle.resolve())
            self._assert_complete_icon_family(resolved)

    def test_package_directory_wins_over_flattened_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "_MEIPASS"
            package = bundle / "texdillo_pad"
            package.mkdir(parents=True)
            (package / "runtime_paths.py").write_text("# simulated frozen module\n", encoding="utf-8")
            shutil.copytree(SOURCE_ASSETS, package / "assets")
            shutil.copytree(SOURCE_ASSETS, bundle / "assets")

            self.assertEqual(_resource_root(package / "runtime_paths.py", bundle), package.resolve())

    def test_command_icon_path_rejects_unknown_variant(self):
        with self.assertRaises(ValueError):
            command_icon_path(PKG, "sepia", "save")


if __name__ == "__main__":
    unittest.main()
