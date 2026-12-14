from pathlib import Path
import tempfile
import unittest
from texdillo_pad.compile_coordinator import CompileCoordinator, RequestKind
from texdillo_pad.build_cleanup import PreviewStore, prune_build_generations


class CompileCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.c = CompileCoordinator()
        self.c.replace_document()

    def start(self, kind=RequestKind.COMPILE):
        return self.c.start("source", Path("/tmp/a.tex"), "pdflatex", kind)

    def test_document_switch_rejects_old_result(self):
        old = self.start()
        self.c.queue(RequestKind.FULL)
        self.c.replace_document()
        new = self.start()
        self.assertFalse(self.c.finish(old, "Succeeded", "old", accepted=True))
        self.assertIs(self.c.active, new)
        self.assertIsNone(self.c.pending)
        self.assertIsNone(self.c.accepted)

    def test_edit_stale_and_failure_preserves_accepted_revision(self):
        old = self.start()
        self.assertTrue(self.c.finish(old, "Succeeded", "", accepted=True))
        self.assertEqual(self.c.freshness, "Current")
        self.c.edit()
        self.assertEqual(self.c.freshness, "Stale")
        for _ in range(10):
            req = self.start()
            self.c.finish(req, "Failed", "error")
        self.assertIs(self.c.accepted, old)
        self.assertEqual(self.c.freshness, "Stale")

    def test_old_revision_does_not_match(self):
        old = self.start()
        self.c.edit()
        self.assertTrue(self.c.owns(old))
        self.assertFalse(self.c.matches(old))
        self.c.finish(old, "Obsolete", "")
        self.assertEqual(self.c.freshness, "Unavailable")

    def test_manual_full_has_precedence_even_without_live(self):
        self.c.queue(RequestKind.COMPILE)
        self.c.queue(RequestKind.FULL)
        self.c.queue(RequestKind.LIVE)
        self.assertEqual(self.c.take_pending(live_allowed=False), RequestKind.FULL)
        self.c.queue(RequestKind.LIVE)
        self.assertIsNone(self.c.take_pending(live_allowed=False))

    def test_context_invalidation_rejects_old_and_retains_stale(self):
        old = self.start()
        self.c.finish(old, "Succeeded", "", accepted=True)
        running = self.start()
        self.c.change_context()
        self.assertFalse(self.c.owns(running))
        self.assertEqual(self.c.freshness, "Stale")
        self.c.change_context(compilable=False)
        self.assertEqual(self.c.freshness, "Unavailable")
        self.assertIsNone(self.c.record)

    def test_failed_request_cannot_block_retry(self):
        a = self.start()
        self.c.finish(a, "Failed", "error")
        b = self.start()
        self.assertNotEqual(a.request_id, b.request_id)
        self.assertEqual(a.source_hash, b.source_hash)

    def test_protected_pdf_survives_pruning_and_is_immutable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = PreviewStore(root)
            build = root / "build-000001"
            build.mkdir()
            source = build / "test.pdf"
            source.write_bytes(b"last good")
            active = store.stage(source, 1)
            for i in range(2, 12):
                (root / f"build-{i:06}").mkdir()
                prune_build_generations(root, keep=3)
            self.assertFalse(source.exists())
            self.assertEqual(active.read_bytes(), b"last good")
            self.assertEqual(len(list(root.glob("build-*"))), 3)
            other = root / "build-000011" / "new.pdf"
            other.write_bytes(b"candidate")
            candidate = store.stage(other, 11)
            with self.assertRaises(FileExistsError):
                store.stage(other, 1)
            self.assertEqual(active.read_bytes(), b"last good")
            store.retain(active, protected={candidate})
            self.assertTrue(candidate.exists())
            store.retain(active)
            self.assertFalse(candidate.exists())
            self.assertEqual(active.read_bytes(), b"last good")
