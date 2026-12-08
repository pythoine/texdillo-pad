from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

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
