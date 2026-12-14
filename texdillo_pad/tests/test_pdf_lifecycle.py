"""Pure checks of independent storage and reference-counted PDF leases."""
import tempfile
import unittest
from pathlib import Path

from texdillo_pad.build_cleanup import PreviewStore


class PreviewLeaseTests(unittest.TestCase):
    def test_compiler_cleanup_does_not_remove_preview(self):
        store = PreviewStore()
        try:
            with tempfile.TemporaryDirectory() as build:
                source = Path(build) / "document.pdf"
                source.write_bytes(b"fixture")
                active = store.stage(source, 1)
                store.pin(active)
                self.assertNotIn(Path(build), active.parents)
            self.assertEqual(active.read_bytes(), b"fixture")
            store.retain(None)
            self.assertTrue(active.exists())
            store.unpin(active)
            store.retain(None)
            self.assertFalse(active.exists())
        finally:
            store.close()
        self.assertFalse(store.root.exists())

    def test_output_lease_survives_native_release_and_close(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "document.pdf"
            source.write_bytes(b"old PDF")
            store = PreviewStore(Path(tmp))
            active = store.stage(source, 1)
            store.pin(active)
            with store.lease(active):
                store.unpin(active)  # renderer released its own lease
                store.retain(None)
                store.close()
                self.assertTrue(active.is_file())
                self.assertEqual(active.read_bytes(), b"old PDF")
            self.assertFalse(active.exists())
            self.assertFalse(store.root.exists())

    def test_unresolved_native_release_is_not_forced(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "document.pdf"
            source.write_bytes(b"active")
            store = PreviewStore(Path(tmp))
            active = store.stage(source, 1)
            obsolete = store.stage(source, 2)
            store.pin(active)
            store.close()
            store.close()  # idempotent shutdown
            self.assertTrue(active.exists())
            self.assertFalse(obsolete.exists())
            with self.assertRaises(RuntimeError):
                store.stage(source, 3)
            with self.assertRaises(RuntimeError):
                store.pin(active)
            store.unpin(active)
            self.assertFalse(store.root.exists())

    def test_candidate_and_active_remain_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "document.pdf"
            source.write_bytes(b"active")
            store = PreviewStore(Path(tmp))
            old = store.stage(source, 1)
            store.pin(old)
            source.write_bytes(b"candidate")
            new = store.stage(source, 2)
            store.pin(new)
            store.unpin(old)
            store.retain(None)
            self.assertFalse(old.exists())
            self.assertEqual(new.read_bytes(), b"candidate")
            store.close()
            self.assertTrue(new.exists())
            store.unpin(new)
            self.assertFalse(store.root.exists())
