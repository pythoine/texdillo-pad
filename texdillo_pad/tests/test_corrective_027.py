"""Pure bibliography detection regressions for 0.2.7."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from texdillo_pad.bibliography import required_bibliography_tool


class BibliographyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def required(self):
        return required_bibliography_tool(self.root, "job")

    def test_no_control_files(self):
        self.assertIsNone(self.required())

    def test_aux_without_bibliography(self):
        (self.root / "job.aux").write_text(r"\relax")
        self.assertIsNone(self.required())

    def test_aux_requests_bibtex(self):
        (self.root / "job.aux").write_text(r"\bibdata{refs}")
        self.assertEqual(self.required(), "bibtex")

    def test_bcf_requires_biber_even_with_bibdata(self):
        (self.root / "job.bcf").write_text("control")
        (self.root / "job.aux").write_text(r"\bibdata{refs}")
        self.assertEqual(self.required(), "biber")

    def test_unreadable_bcf_is_not_ignored(self):
        (self.root / "job.bcf").mkdir()
        (self.root / "job.aux").write_text(r"\bibdata{refs}")
        with self.assertRaises(OSError):
            self.required()

    def test_unreadable_aux_is_not_ignored(self):
        (self.root / "job.aux").mkdir()
        with self.assertRaises(OSError):
            self.required()

    def test_permission_error_is_not_absence(self):
        (self.root / "job.bcf").write_text("control")
        with patch("texdillo_pad.bibliography.os.open", side_effect=PermissionError("denied")):
            with self.assertRaises(PermissionError):
                self.required()
