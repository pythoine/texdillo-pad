from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from texdillo_pad import APP_ID, APP_NAME, APP_VERSION, ORGANIZATION_NAME, PYTHON_PACKAGE, RUNTIME_ID
from texdillo_pad.command_io import COMMAND_COLLECTION_FORMAT
from texdillo_pad.runtime_paths import RuntimePaths, _resource_root

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "texdillo_pad"


class IdentityPackage019Tests(unittest.TestCase):
    def test_component_python_and_runtime_identities_are_separated(self):
        self.assertEqual(APP_NAME, "Texdillo Pad")
        self.assertEqual(APP_VERSION, "0.3.5")
        self.assertEqual(APP_ID, "texdillo-pad")
        self.assertEqual(PYTHON_PACKAGE, "texdillo_pad")
        self.assertEqual(RUNTIME_ID, "texdillopad")
        self.assertEqual(ORGANIZATION_NAME, "brunonlinespace")

    def test_source_tree_uses_only_new_python_package_directory(self):
        self.assertTrue(PKG.is_dir())
        self.assertFalse((ROOT / "texdillopad").exists())
        launcher = (ROOT / "main.py").read_text(encoding="utf-8")
        self.assertIn("from texdillo_pad import APP_NAME, APP_VERSION", launcher)
        self.assertIn("from texdillo_pad.app import main as application_main", launcher)
        for path in ROOT.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            self.assertNotIn("from " + "texdillopad", source, path.relative_to(ROOT))
            self.assertNotIn("import " + "texdillopad", source, path.relative_to(ROOT))

    def test_suite_manifest_uses_new_component_id_and_package_icon_path(self):
        component = json.loads((ROOT / "suite-pythoine-component.json").read_text(encoding="utf-8"))
        self.assertEqual(component["id"], "texdillo-pad")
        self.assertEqual(component["version"], "0.3.5")
        self.assertEqual(component["icon"], "texdillo_pad/assets/icons/texdillopad.png")
        self.assertEqual(component["desktop_id"], "texdillopad")
        self.assertEqual(component["portable_command"], ["main.py"])
        self.assertTrue((ROOT / component["icon"]).is_file())

    def test_desktop_and_command_collection_runtime_identity_remain_compatible(self):
        desktop = (PKG / "assets" / "texdillopad.desktop").read_text(encoding="utf-8")
        self.assertIn("Exec=texdillopad %F", desktop)
        self.assertIn("Icon=texdillopad", desktop)
        self.assertEqual(COMMAND_COLLECTION_FORMAT, "texdillopad-command-collection")

    def test_linux_config_identity_remains_texdillopad(self):
        with tempfile.TemporaryDirectory() as temp:
            config_home = Path(temp) / "config"
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(config_home)}, clear=False):
                with patch("texdillo_pad.runtime_paths.sys.platform", "linux"):
                    paths = RuntimePaths.detect()
            self.assertEqual(paths.config_root, config_home / "brunonlinespace" / "texdillopad")
            self.assertEqual(paths.config_path, config_home / "brunonlinespace" / "texdillopad" / "texdillopad.json")

    def test_package_preserving_frozen_layout_uses_texdillo_pad(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle = Path(temp) / "_MEIPASS"
            package = bundle / "texdillo_pad"
            (package / "assets").mkdir(parents=True)
            module_file = package / "runtime_paths.py"
            module_file.write_text("# simulated frozen package\n", encoding="utf-8")
            self.assertEqual(_resource_root(module_file, bundle), package.resolve())


if __name__ == "__main__":
    unittest.main()
