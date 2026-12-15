from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "texdillo_pad"

from texdillo_pad.qa.manifest_contract import parse_manifest, verify_source_manifest
from texdillo_pad.qa.readme_lock import normalize_public_readme, verify_public_readme


class UniversalEntryPointTests(unittest.TestCase):
    def _version_probe_tree(self, base: Path) -> Path:
        source = base / "Té xdillo Source"
        package = source / "texdillo_pad"
        package.mkdir(parents=True)
        shutil.copy2(ROOT / "main.py", source / "main.py")
        shutil.copy2(PKG / "__init__.py", package / "__init__.py")
        # A GUI module that would fail immediately if --version imported it.
        (package / "app.py").write_text('raise AssertionError("GUI module imported during --version")\n', encoding="utf-8")
        return source

    def test_dependency_free_version_probe_foreign_cwd_spaces_unicode_and_no_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = self._version_probe_tree(tmp_path)
            cwd = tmp_path / "foreign cwd"
            cwd.mkdir()
            home = tmp_path / "home"
            config = tmp_path / "config"
            home.mkdir()
            env = os.environ.copy()
            env.update({"HOME": str(home), "XDG_CONFIG_HOME": str(config), "PYTHONDONTWRITEBYTECODE": "1"})
            result = subprocess.run(
                [sys.executable, "-S", str(source / "main.py"), "--version"],
                cwd=cwd,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "Texdillo Pad 0.3.5\n")
            self.assertEqual(result.stderr, "")
            self.assertFalse(config.exists(), "--version created configuration state")

    def test_root_launcher_uses_normal_callable_import_and_forwards_process_arguments(self):
        spec = importlib.util.spec_from_file_location("texdillopad_root_main_test", ROOT / "main.py")
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(module)

        fake = types.ModuleType("texdillo_pad.app")
        observed: list[list[str]] = []

        def fake_main():
            observed.append(list(sys.argv))
            return 23

        fake.main = fake_main
        old_app = sys.modules.get("texdillo_pad.app")
        old_argv = sys.argv[:]
        sys.modules["texdillo_pad.app"] = fake
        try:
            sys.argv = [str(ROOT / "main.py"), "example.tex", "--texdillopad-smoke-test"]
            self.assertEqual(module.main(), 23)
        finally:
            sys.argv = old_argv
            if old_app is None:
                sys.modules.pop("texdillo_pad.app", None)
            else:
                sys.modules["texdillo_pad.app"] = old_app
        self.assertEqual(observed, [[str(ROOT / "main.py"), "example.tex", "--texdillopad-smoke-test"]])


class IdentityMetadataTests(unittest.TestCase):
    def test_component_manifest_matches_desktop_basename_and_common_identity(self):
        component = json.loads((ROOT / "suite-pythoine-component.json").read_text(encoding="utf-8"))
        desktop = PKG / "assets" / "texdillopad.desktop"
        self.assertEqual(component["id"], "texdillo-pad")
        self.assertEqual(component["name"], "Texdillo Pad")
        self.assertEqual(component["version"], "0.3.5")
        self.assertEqual(component["publisher_id"], "brunonlinespace")
        self.assertEqual(component["portable_command"], ["main.py"])
        self.assertEqual(component["desktop_id"], desktop.stem)
        self.assertEqual(component["desktop_id"], "texdillopad")
        self.assertNotIn("appstream_id", component)
        self.assertEqual(component["repository"], "https://github.com/pythoine/texdillo-pad")
        self.assertEqual(component["extensions"], [".tex", ".sty", ".cls", ".bib"])
        self.assertTrue((ROOT / component["icon"]).is_file())


class ReadmeLockTests(unittest.TestCase):
    def test_current_public_readme_matches_locked_authority_after_version_normalisation(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(verify_public_readme(readme), [])
        self.assertIn("Current release: **<VERSION>**", normalize_public_readme(readme))

    def test_unrelated_public_readme_edit_is_rejected(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        altered = readme.replace("Friendly. Fast. Focused.", "Friendly. Fast. Altered.", 1)
        self.assertTrue(verify_public_readme(altered))


class SourceManifestContractTests(unittest.TestCase):
    def test_issued_tree_manifest_is_complete_and_valid(self):
        self.assertEqual(verify_source_manifest(ROOT), [])

    def test_manifest_parser_rejects_duplicate_absolute_escaping_and_ambiguous_paths(self):
        digest = "a" * 64
        samples = {
            "duplicate": f"{digest}  a.txt\n{digest}  a.txt\n",
            "absolute": f"{digest}  /a.txt\n",
            "escaping": f"{digest}  ../a.txt\n",
            "dot": f"{digest}  ./a.txt\n",
            "backslash": f"{digest}  folder\\a.txt\n",
            "bad_digest": f"not-a-digest  a.txt\n",
        }
        for label, content in samples.items():
            with self.subTest(label=label):
                _entries, errors = parse_manifest(content)
                self.assertTrue(errors)

    def test_manifest_verifier_rejects_omission_tamper_and_unexpected_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "texdillo_pad").mkdir()
            manifest = root / "texdillo_pad" / "SOURCE_MANIFEST.sha256"
            data = root / "a.txt"
            data.write_text("one", encoding="utf-8")
            import hashlib
            digest = hashlib.sha256(data.read_bytes()).hexdigest()
            manifest.write_text(f"{digest}  a.txt\n", encoding="utf-8")
            self.assertEqual(verify_source_manifest(root), [])
            data.write_text("two", encoding="utf-8")
            self.assertTrue(any("hash mismatch" in error for error in verify_source_manifest(root)))
            data.write_text("one", encoding="utf-8")
            (root / "extra.txt").write_text("extra", encoding="utf-8")
            self.assertTrue(any("omits shipped files" in error for error in verify_source_manifest(root)))
            manifest.write_text("", encoding="utf-8")
            self.assertTrue(any("omits shipped files" in error for error in verify_source_manifest(root)))


class AppearanceIndependenceTests(unittest.TestCase):
    def test_source_has_no_factory_owned_appearance_or_local_packaging_contract(self):
        forbidden_text = (
            "TEXDILLOPAD_APPIMAGE_THEME",
            "TEXDILLOPAD_APPIMAGE_ICONSET",
            "packaging/appimage/styles",
        )
        for path in ROOT.rglob("*"):
            if path.is_dir():
                self.assertNotIn(path.name, {"packaging", "build", "dist"})
        runtime_files = [ROOT / "main.py", PKG / "app.py", PKG / "runtime_paths.py", PKG / "preferences.py", *(PKG / name for name in ("document_controller.py", "library_controller.py", "library_widgets.py", "help_dialogs.py", "dialog_helpers.py"))]
        for path in runtime_files:
            content = path.read_text(encoding="utf-8", errors="ignore")
            for term in forbidden_text:
                self.assertNotIn(term, content, f"{term} found in runtime source {path.relative_to(ROOT)}")
        self.assertFalse((PKG / "packaging").exists())
        self.assertTrue((PKG / "assets" / "icons" / "texdillopad.png").is_file())
        self.assertTrue((PKG / "assets" / "icons" / "commands" / "light").is_dir())
        self.assertTrue((PKG / "assets" / "icons" / "commands" / "dark").is_dir())


if __name__ == "__main__":
    unittest.main()
