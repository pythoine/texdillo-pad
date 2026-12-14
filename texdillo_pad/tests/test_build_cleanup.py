from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from texdillo_pad.build_cleanup import prune_build_generations


class BuildCleanupTests(unittest.TestCase):
    def test_failed_build_style_generations_are_bounded(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for number in range(1, 6):
                (root / f"build-{number:06d}").mkdir()
            prune_build_generations(root, keep=3)
            self.assertEqual(
                [p.name for p in sorted(root.glob("build-*"))],
                ["build-000003", "build-000004", "build-000005"],
            )

    def test_non_build_directories_are_untouched(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "other").mkdir()
            for number in range(1, 4):
                (root / f"build-{number:06d}").mkdir()
            prune_build_generations(root, keep=1)
            self.assertTrue((root / "other").is_dir())
            self.assertTrue((root / "build-000003").is_dir())
