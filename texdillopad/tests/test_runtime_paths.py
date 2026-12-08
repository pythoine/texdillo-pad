from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from texdillopad.runtime_paths import documentation_candidates, find_documentation


class RuntimeDocumentationTests(unittest.TestCase):
    def test_source_package_readme_is_preferred(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "texdillopad"
            root.mkdir()
            readme = root / "README.md"
            readme.write_text("docs", encoding="utf-8")
            self.assertEqual(find_documentation(root, Path(temp) / "bin" / "texdillopad"), readme.resolve())

    def test_executable_adjacent_readme_is_supported(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            package = base / "resources"
            package.mkdir()
            exe_dir = base / "bin"
            exe_dir.mkdir()
            exe = exe_dir / "texdillopad"
            readme = exe_dir / "README.md"
            readme.write_text("docs", encoding="utf-8")
            self.assertEqual(find_documentation(package, exe), readme.resolve())

    def test_candidates_include_share_doc_layout(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            package = base / "resources"
            package.mkdir()
            exe = base / "usr" / "bin" / "texdillopad"
            exe.parent.mkdir(parents=True)
            candidates = documentation_candidates(package, exe)
            self.assertIn((base / "usr" / "share" / "doc" / "texdillopad" / "README.md").resolve(), candidates)

    def test_installed_share_doc_is_resolved(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            package = base / "resources"
            package.mkdir()
            executable = base / "usr" / "bin" / "texdillopad"
            executable.parent.mkdir(parents=True)
            readme = base / "usr" / "share" / "doc" / "texdillopad" / "README.md"
            readme.parent.mkdir(parents=True)
            readme.write_text("installed docs", encoding="utf-8")
            self.assertEqual(find_documentation(package, executable), readme.resolve())

    def test_documentation_precedence_prefers_package_resource(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            package = base / "resources"
            package.mkdir()
            executable = base / "usr" / "bin" / "texdillopad"
            executable.parent.mkdir(parents=True)
            package_readme = package / "README.md"
            package_readme.write_text("resource docs", encoding="utf-8")
            installed_readme = base / "usr" / "share" / "doc" / "texdillopad" / "README.md"
            installed_readme.parent.mkdir(parents=True)
            installed_readme.write_text("installed docs", encoding="utf-8")
            self.assertEqual(find_documentation(package, executable), package_readme.resolve())

    def test_missing_documentation_returns_none(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing" / "README.md"
            with patch("texdillopad.runtime_paths.documentation_candidates", return_value=(missing,)):
                self.assertIsNone(find_documentation(Path(temp), Path(temp) / "texdillopad"))


if __name__ == "__main__":
    unittest.main()
