"""WP01: verified reads, byte-faithful compilation and atomic export."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import unicodedata

from texdillo_pad import file_io, output_io
from texdillo_pad.compile_coordinator import CompileCoordinator, RequestKind


class SourceSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'source.tex'
        self.path.write_bytes(b'old')

    def test_snapshot_keeps_matching_identity_after_external_edit(self):
        snapshot = file_io.read_source_snapshot(self.path)
        self.path.write_bytes(b'new')
        self.assertEqual(snapshot.text, 'old')
        self.assertEqual(snapshot.content_hash, hashlib.sha256(b'old').hexdigest())
        self.assertEqual(file_io.backing_file_status(self.path, snapshot.signature), 'changed')
        with self.assertRaises(OSError):
            file_io.atomic_write_text(self.path, 'old edited', expected_signature=snapshot.signature)
        self.assertEqual(self.path.read_bytes(), b'new')

    def test_inplace_change_during_read_retries(self):
        real = file_io._read_bounded
        def changed(handle):
            raw = real(handle)
            self.path.write_bytes(b'new')
            return raw
        calls = []
        def once(handle):
            calls.append(1)
            return changed(handle) if len(calls) == 1 else real(handle)
        with patch.object(file_io, '_read_bounded', side_effect=once):
            snap = file_io.read_source_snapshot(self.path)
        self.assertEqual((snap.text, len(calls)), ('new', 2))
        self.assertEqual(snap.signature, file_io.disk_signature(self.path))

    def test_same_metadata_replacement_during_read(self):
        real = file_io._read_bounded
        def once(handle):
            raw = real(handle)
            if raw == b'old':
                other = self.root / 'replacement'
                other.write_bytes(b'new')
                info = self.path.stat()
                os.utime(other, ns=(info.st_atime_ns, info.st_mtime_ns))
                os.replace(other, self.path)
            return raw
        with patch.object(file_io, '_read_bounded', side_effect=once):
            self.assertEqual(file_io.read_source_snapshot(self.path).text, 'new')

    def test_same_size_and_mtime_content_change(self):
        snap = file_io.read_source_snapshot(self.path)
        info = self.path.stat()
        self.path.write_bytes(b'new')
        os.utime(self.path, ns=(info.st_atime_ns, info.st_mtime_ns))
        sig = file_io.disk_signature(self.path)
        self.assertEqual(sig.mtime_ns, snap.signature.mtime_ns)
        self.assertNotEqual(sig.content_hash, snap.content_hash)
        self.assertEqual(file_io.backing_file_status(self.path, snap.signature), 'changed')

    def test_symlink_retarget_during_read(self):
        other = self.root / 'other.tex'; other.write_bytes(b'new')
        link = self.root / 'link.tex'
        try: link.symlink_to(self.path.name)
        except OSError as error: self.skipTest(str(error))
        real = file_io._read_bounded
        def once(handle):
            raw = real(handle)
            if raw == b'old':
                link.unlink(); link.symlink_to(other.name)
            return raw
        with patch.object(file_io, '_read_bounded', side_effect=once):
            snap = file_io.read_source_snapshot(link)
        self.assertEqual((snap.path, snap.resolved_path, snap.text), (link, other, 'new'))

    def test_growth_beyond_limit(self):
        real = file_io._read_bounded
        def grow(handle):
            self.path.write_bytes(b'0123456789')
            return real(handle)
        with patch.object(file_io, 'MAX_FILE_SIZE', 8), patch.object(file_io, '_read_bounded', side_effect=grow):
            with self.assertRaises(file_io.FileTooLargeError): file_io.read_source_snapshot(self.path)

    def test_retry_limit(self):
        real = file_io._read_bounded
        def change(handle):
            raw = real(handle)
            self.path.write_bytes(raw + b'x')
            return raw
        with patch.object(file_io, '_read_bounded', side_effect=change) as reader:
            with self.assertRaises(file_io.SourceChangedError): file_io.read_source_snapshot(self.path)
            self.assertEqual(reader.call_count, 3)

    def test_postsave_returns_committed_hash(self):
        self.path.chmod(0o640)
        signature = file_io.atomic_write_text(self.path, 'Café\n', 'latin-1', b'', '\r\n')
        self.assertEqual(self.path.read_bytes(), b'Caf\xe9\r\n')
        self.assertEqual(signature, file_io.disk_signature(self.path))
        self.assertEqual(signature.content_hash, hashlib.sha256(self.path.read_bytes()).hexdigest())
        if os.name != 'nt': self.assertEqual(self.path.stat().st_mode & 0o777, 0o640)

    def test_postsave_external_write_not_adopted(self):
        real = os.replace
        def replace_and_edit(src, dst):
            real(src, dst)
            Path(dst).write_bytes(b'external')
        with patch.object(file_io.os, 'replace', side_effect=replace_and_edit):
            with self.assertRaises(file_io.SaveVerificationError): file_io.atomic_write_text(self.path, 'saved')
        self.assertEqual(self.path.read_bytes(), b'external')

    def test_rename_preserves_identity_not_external_content(self):
        before = file_io.disk_signature(self.path)
        other = self.root / 'renamed.tex'; self.path.rename(other)
        self.assertTrue(file_io.same_renamed_content(before, file_io.disk_signature(other)))
        other.write_bytes(b'new')
        self.assertFalse(file_io.same_renamed_content(before, file_io.disk_signature(other)))


class SerializationTests(unittest.TestCase):
    def test_shared_serialization(self):
        for enc, bom, newline in [('utf-8', b'', '\n'), ('utf-8', b'\xef\xbb\xbf', '\r\n'), ('latin-1', b'', '\r\n')]:
            with self.subTest(encoding=enc, bom=bom, newline=newline), tempfile.TemporaryDirectory() as d:
                path = Path(d) / 'doc.tex'
                expected = bom + ('Café' + newline).encode(enc)
                payload = file_io.encode_source_text('Café\n', enc, bom, newline)
                file_io.atomic_write_text(path, 'Café\n', enc, bom, newline)
                self.assertEqual(payload, expected)
                self.assertEqual(path.read_bytes(), expected)
                c = CompileCoordinator()
                req = c.start('Café\n', path, 'pdflatex', RequestKind.COMPILE, encoding=enc, bom=bom, newline=newline)
                self.assertEqual(req.source_hash, hashlib.sha256(expected).hexdigest())
                self.assertEqual((req.encoding, req.bom, req.newline), (enc, bom, newline))

    def test_invalid_encoding_does_not_accept_result(self):
        c = CompileCoordinator()
        previous = c.start('old', None, 'pdflatex', RequestKind.COMPILE, encoding='latin-1')
        c.finish(previous, 'Succeeded', '', accepted=True)
        c.edit()
        req = c.start('😀', None, 'pdflatex', RequestKind.COMPILE, encoding='latin-1')
        self.assertEqual(req.source_hash, '')
        with self.assertRaises(UnicodeError): file_io.encode_source_text('😀', 'latin-1')
        c.finish(req, 'Failed', 'encoding failure')
        self.assertEqual(c.accepted, previous)
        self.assertEqual(c.freshness, 'Stale')

    def test_serialization_context_changes_invalidate(self):
        c = CompileCoordinator()
        old = c.start('Café', None, 'pdflatex', RequestKind.COMPILE)
        c.finish(old, 'Succeeded', '', accepted=True)
        new = c.start('Café', None, 'pdflatex', RequestKind.COMPILE, encoding='latin-1')
        self.assertNotEqual(new.source_hash, old.source_hash)
        self.assertFalse(c.matches(old))
        self.assertEqual(c.freshness, 'Stale')

    @unittest.skipUnless(shutil.which('pdflatex') and shutil.which('pdftotext'), 'Real TeX fixture tools unavailable')
    def test_real_tex_encoding_fidelity_and_relative_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'chapter.tex').write_text('Relative chapter.', encoding='ascii')
            for idx, (encoding, bom, newline) in enumerate([('latin-1', b'', '\r\n'), ('utf-8', b'', '\n'), ('utf-8', b'\xef\xbb\xbf', '\r\n')]):
                with self.subTest(encoding=encoding, bom=bom):
                    source = ('\\documentclass{article}\n' + ('\\usepackage[latin1]{inputenc}\n' if encoding == 'latin-1' else '') + '\\begin{document}Café \\input{chapter}\\end{document}\n')
                    original = root / f'original{idx}.tex'
                    original.write_bytes(bom + source.replace('\n', newline).encode(encoding))
                    snapshot = file_io.read_source_snapshot(original)
                    build = root / f'build{idx}'; build.mkdir()
                    candidate = build / 'snapshot.tex'
                    candidate.write_bytes(file_io.encode_source_text(snapshot.text, snapshot.encoding, snapshot.bom, snapshot.newline))
                    self.assertEqual(candidate.read_bytes(), original.read_bytes())
                    texts = []
                    for path, folder in [(original, root), (candidate, build)]:
                        run = subprocess.run(['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error',f'-output-directory={folder}',str(path)], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
                        self.assertEqual(run.returncode, 0, run.stdout.decode(errors='replace'))
                        text = subprocess.check_output(['pdftotext',str(folder / (path.stem + '.pdf')),'-'],timeout=10).decode()
                        texts.append(unicodedata.normalize('NFC', text))
                    self.assertEqual(*texts)
                    self.assertIn('Café', texts[0])
                    self.assertIn('Relative chapter.', texts[0])


class AtomicExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / 'source.pdf'; self.src.write_bytes(b'%PDF-new')
        self.dst = self.root / 'output.pdf'; self.dst.write_bytes(b'%PDF-old')

    def export(self, expected=None, **kwargs):
        output_io.atomic_export_pdf(self.src, self.dst, expected=expected if expected is not None else output_io.pdf_destination_identity(self.dst), **kwargs)

    def assert_clean(self, expected=b'%PDF-old'):
        self.assertEqual(self.dst.read_bytes(), expected)
        self.assertEqual(list(self.root.glob('.*.tmp')), [])

    def test_success_new_and_existing(self):
        self.export(); self.assert_clean(self.src.read_bytes())
        self.dst.unlink(); self.export(); self.assert_clean(self.src.read_bytes())

    def test_partial_copy_failure(self):
        def fail(src, dst): dst.write(b'partial'); raise OSError('disk full')
        with patch.object(output_io.shutil, 'copyfileobj', side_effect=fail):
            with self.assertRaises(OSError): self.export()
        self.assert_clean()

    def test_fsync_failure(self):
        with patch.object(output_io.os, 'fsync', side_effect=OSError('flush failed')):
            with self.assertRaises(OSError): self.export()
        self.assert_clean()

    def test_replace_failure(self):
        with patch.object(output_io.os, 'replace', side_effect=OSError('replace failed')):
            with self.assertRaises(OSError): self.export()
        self.assert_clean()

    def test_destination_changes_after_confirmation(self):
        expected = output_io.pdf_destination_identity(self.dst)
        self.dst.write_bytes(b'external')
        with self.assertRaises(OSError): self.export(expected)
        self.assert_clean(b'external')

    def test_destination_changes_during_copy(self):
        real = shutil.copyfileobj
        def change(src, dst): real(src, dst); self.dst.write_bytes(b'external')
        with patch.object(output_io.shutil, 'copyfileobj', side_effect=change):
            with self.assertRaises(OSError): self.export()
        self.assert_clean(b'external')

    def test_new_destination_appears(self):
        self.dst.unlink()
        expected = output_io.pdf_destination_identity(self.dst)
        self.dst.write_bytes(b'external')
        with self.assertRaises(OSError): self.export(expected)
        self.assert_clean(b'external')

    def test_symlink_and_preview_rejected(self):
        self.dst.unlink()
        try: self.dst.symlink_to(self.src)
        except OSError as error: self.skipTest(str(error))
        with self.assertRaises(OSError): output_io.pdf_destination_identity(self.dst)
        self.src.unlink()
        with self.assertRaises(OSError): output_io.pdf_destination_identity(self.dst)
        self.dst.unlink()
        with self.assertRaises(OSError): output_io.pdf_destination_identity(self.dst, protected_root=self.root)

    def test_preview_ownership_recheck(self):
        calls = iter([True, False])
        with self.assertRaises(OSError): self.export(still_valid=lambda: next(calls))
        self.assert_clean()

    @unittest.skipIf(os.name == 'nt', 'POSIX directory fsync only')
    def test_postcommit_failure_reports_committed_output(self):
        real = os.fsync
        calls = []
        def fail_directory(fd):
            calls.append(1)
            if len(calls) == 2: raise OSError('directory flush failed')
            real(fd)
        with patch.object(output_io.os, 'fsync', side_effect=fail_directory):
            with self.assertRaises(output_io.ExportCommittedError): self.export()
        self.assert_clean(self.src.read_bytes())
