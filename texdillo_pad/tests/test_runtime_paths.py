from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from texdillo_pad.runtime_paths import documentation_candidates, find_documentation


class RuntimeDocumentationTests(unittest.TestCase):
    def test_source_public_root_readme_is_preferred_over_internal_package_readme(self):
        with tempfile.TemporaryDirectory() as temp:
            source_root = Path(temp) / "source"
            package = source_root / "texdillo_pad"
            package.mkdir(parents=True)
            public_readme = source_root / "README.md"
            public_readme.write_text("public docs", encoding="utf-8")
            (package / "README.md").write_text("internal developer docs", encoding="utf-8")
            self.assertEqual(
                find_documentation(package, Path(temp) / "bin" / "texdillopad"),
                public_readme.resolve(),
            )

    def test_package_internal_readme_is_not_an_f1_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            package = base / "texdillo_pad"
            package.mkdir()
            internal = package / "README.md"
            internal.write_text("internal", encoding="utf-8")
            candidates = documentation_candidates(package, base / "bin" / "texdillopad")
            self.assertNotIn(internal.resolve(), candidates)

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

    def test_documentation_precedence_prefers_public_source_root(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source_root = base / "source"
            package = source_root / "texdillo_pad"
            package.mkdir(parents=True)
            executable = base / "usr" / "bin" / "texdillopad"
            executable.parent.mkdir(parents=True)
            public_readme = source_root / "README.md"
            public_readme.write_text("public docs", encoding="utf-8")
            installed_readme = base / "usr" / "share" / "doc" / "texdillopad" / "README.md"
            installed_readme.parent.mkdir(parents=True)
            installed_readme.write_text("installed docs", encoding="utf-8")
            self.assertEqual(find_documentation(package, executable), public_readme.resolve())

    def test_missing_documentation_returns_none(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing" / "README.md"
            with patch("texdillo_pad.runtime_paths.documentation_candidates", return_value=(missing,)):
                self.assertIsNone(find_documentation(Path(temp), Path(temp) / "texdillopad"))


if __name__ == "__main__":
    unittest.main()
