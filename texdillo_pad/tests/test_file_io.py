from pathlib import Path
import tempfile
import json
import unittest

from texdillo_pad.file_io import SUPPORTED_SUFFIXES, UnsupportedFileError, atomic_write_text, backing_file_status, disk_signature, read_text_file, validate_source_path


class FileIoTests(unittest.TestCase):
    def test_atomic_round_trip(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.tex"
            atomic_write_text(path, "\\section{Hello}\n")
            text, encoding, bom, newline = read_text_file(path)
            self.assertEqual(text, "\\section{Hello}\n")
            self.assertEqual(encoding, "utf-8")
            self.assertEqual(bom, b"")
            self.assertEqual(newline, "\n")

    def test_rejects_other_suffix(self):
        with self.assertRaises(UnsupportedFileError):
            validate_source_path(Path("notes.txt"), must_exist=False)

    def test_backing_file_status_detects_external_deletion(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.tex"
            atomic_write_text(path, "original\n")
            signature = disk_signature(path)
            self.assertIsNotNone(signature)
            self.assertEqual(backing_file_status(path, signature), "unchanged")
            path.unlink()
            self.assertEqual(backing_file_status(path, signature), "missing")
            self.assertFalse(path.exists())

    def test_backing_file_status_detects_external_change(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.tex"
            atomic_write_text(path, "one\n")
            signature = disk_signature(path)
            atomic_write_text(path, "longer replacement\n")
            self.assertEqual(backing_file_status(path, signature), "changed")

    def test_new_document_signature_is_untracked(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "new.tex"
            self.assertEqual(backing_file_status(path, None), "untracked")

    def test_suite_manifest_matches_supported_suffixes(self):
        root = Path(__file__).resolve().parents[2]
        manifest = json.loads((root / "suite-pythoine-component.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["extensions"], list(SUPPORTED_SUFFIXES))


if __name__ == "__main__":
    unittest.main()
