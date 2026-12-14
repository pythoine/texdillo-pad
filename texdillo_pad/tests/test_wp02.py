"""WP02: reachable AUX graph, resource bounds and actual TeX fixtures."""
import os
import shutil
import subprocess
import tempfile
import unittest
import unicodedata
from pathlib import Path
from unittest.mock import patch

from texdillo_pad import bibliography as bib
from texdillo_pad import build_warnings as warnings
from texdillo_pad.compile_coordinator import CompileCoordinator, RequestKind
from texdillo_pad.file_io import encode_source_text


class AuxGraphTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode() if isinstance(content, str) else content)
        return path

    def detect(self):
        return bib.required_bibliography_tool(self.root, 'job')

    def test_child_and_nested(self):
        self.put('job.aux', r'\@input{a.aux}')
        self.put('a.aux', r'\@input{chapters/b.aux}')
        self.put('chapters/b.aux', r'\bibdata{refs}')
        self.assertEqual(bib.inspect_bibliography(self.root, 'job'), ('bibtex', 'chapters/b.aux'))

    def test_diamond_and_repeated_references(self):
        self.put('job.aux', '\\@input{a.aux}\n\\@input{b.aux}\n\\@input{a.aux}')
        self.put('a.aux', r'\@input{c.aux}')
        self.put('b.aux', r'\@input{c.aux}')
        self.put('c.aux', r'\bibdata{refs}')
        with patch.object(bib, '_read_control', wraps=bib._read_control) as read:
            self.assertEqual(self.detect(), 'bibtex')
        self.assertEqual(sum(c.args[1] == 'c.aux' for c in read.call_args_list), 1)

    def test_ignore_unreachable_comments_nested_and_prefixes(self):
        self.put('unreachable.aux', r'\bibdata{refs}')
        self.put('job.aux', '\n'.join([r'% \bibdata{refs}', r'\@writefile{toc}{\bibdata{refs}}', r'\bibdataExtra{refs}', r'\string\bibdata{refs}', r'\citation{x}', r'\bibstyle{plain}']))
        self.assertIsNone(self.detect())

    def test_validate_entire_graph_after_requirement_found(self):
        self.put('job.aux', r'\bibdata{refs}\@input{missing.aux}')
        with self.assertRaisesRegex(OSError, 'missing'):
            self.detect()

    def test_direct_cycle(self):
        self.put('job.aux', r'\@input{job.aux}')
        with self.assertRaisesRegex(OSError, 'Cyclic'):
            self.detect()

    def test_indirect_cycle(self):
        self.put('job.aux', r'\@input{a.aux}')
        self.put('a.aux', r'\@input{b.aux}')
        self.put('b.aux', r'\@input{a.aux}')
        with self.assertRaisesRegex(OSError, 'Cyclic'):
            self.detect()

    def test_malformed_records(self):
        for record in (r'\@input', r'\@input{a.aux', r'\bibdata{}', r'\bibdata no-group', r'\bibstyle{\macro}', r'\citation{foo{bar}}'):
            with self.subTest(record=record):
                self.put('job.aux', record)
                with self.assertRaises(OSError):
                    self.detect()

    def test_unsafe_paths(self):
        for name in ('../escape.aux', '/absolute.aux', 'a/../x.aux', 'C:/x.aux', r'\\server\x.aux', 'chapter.tex', 'a//x.aux'):
            with self.subTest(name=name):
                self.put('job.aux', '\\@input{' + name + '}')
                with self.assertRaises(OSError):
                    self.detect()

    def test_symlink_and_symlink_directory(self):
        self.put('real.aux', r'\bibdata{refs}')
        (self.root / 'sub').mkdir()
        self.put('sub/real.aux', r'\bibdata{refs}')
        try:
            (self.root / 'alias.aux').symlink_to(self.root / 'real.aux')
            (self.root / 'alias').symlink_to(self.root / 'sub', target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('symlinks unavailable')
        for name in ('alias.aux', 'alias/real.aux'):
            self.put('job.aux', '\\@input{' + name + '}')
            with self.assertRaisesRegex(OSError, 'Symbolic-link'):
                self.detect()

    def test_special_file(self):
        self.put('job.aux', r'\@input{pipe.aux}')
        if not hasattr(os, 'mkfifo'):
            self.skipTest('FIFO unavailable')
        os.mkfifo(self.root / 'pipe.aux')
        with self.assertRaisesRegex(OSError, 'regular'):
            self.detect()

    def test_shared_subtree_depth_budget(self):
        self.put('job.aux', r'\@input{a.aux}\@input{long.aux}')
        self.put('a.aux', r'\@input{leaf.aux}')
        self.put('leaf.aux', r'\bibdata{refs}')
        self.put('long.aux', r'\@input{a.aux}')
        with patch.object(bib, 'MAX_AUX_DEPTH', 3), self.assertRaisesRegex(OSError, 'depth'):
            self.detect()

    def test_count_and_reference_budgets(self):
        self.put('job.aux', r'\@input{a.aux}\@input{a.aux}')
        self.put('a.aux', r'\bibdata{refs}')
        with patch.object(bib, 'MAX_AUX_FILES', 1), self.assertRaisesRegex(OSError, 'file-count'):
            self.detect()
        with patch.object(bib, 'MAX_AUX_REFERENCES', 1), self.assertRaisesRegex(OSError, 'reference limit'):
            self.detect()

    def test_byte_budgets(self):
        self.put('job.aux', r'\@input{a.aux}')
        self.put('a.aux', ' ' * 20)
        with patch.object(bib, 'MAX_AUX_BYTES', 15), self.assertRaisesRegex(OSError, 'byte limit'):
            self.detect()
        with patch.object(bib, 'MAX_TOTAL_AUX_BYTES', 30), self.assertRaisesRegex(OSError, 'byte limit'):
            self.detect()

    def test_bcf_precedence_and_nonregular_refusal(self):
        self.put('job.bcf', 'control')
        self.put('job.aux', r'\@input{missing.aux}')
        self.assertEqual(self.detect(), 'biber')
        (self.root / 'job.bcf').unlink()
        (self.root / 'job.bcf').mkdir()
        with self.assertRaises(OSError):
            self.detect()

    def test_missing_after_path_check_is_not_absence(self):
        self.put('job.bcf', 'control')
        with patch.object(bib.os, 'open', side_effect=FileNotFoundError('raced')):
            with self.assertRaisesRegex(OSError, 'disappeared'):
                self.detect()


class WarningTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'job.log'

    def assess(self, message):
        self.path.write_text(message + '\n\nOutput written on job.pdf (1 page).\n')
        return warnings.assess_final_log(self.path)

    def test_unresolved_citations_and_references(self):
        for msg in ("LaTeX Warning: There were undefined references.", "LaTeX Warning: Citation `key' undefined.", "LaTeX Warning: Reference `x' undefined.", "Package biblatex Warning: Citation 'x' on page 1 undef\nined", "LaTeX Warning: There were undefined cita\ntions."):
            with self.subTest(msg=msg):
                self.assertEqual(self.assess(msg), warnings.UNRESOLVED)

    def test_non_reference_warning_not_unresolved(self):
        self.assertEqual(self.assess('LaTeX Warning: Label(s) may have changed. Rerun to get cross-references right.'), warnings.CLEAR)
        self.assertEqual(self.assess('Package other Warning: Reference undefined'), warnings.CLEAR)

    def test_earlier_log_not_reused(self):
        self.assess('LaTeX Warning: There were undefined references.')
        prev = warnings.log_identity(self.path)
        self.assertEqual(warnings.assess_final_log(self.path, prev), warnings.INCOMPLETE)
        self.assertEqual(self.assess('Clean final pass'), warnings.CLEAR)
        self.assertEqual(warnings.assess_final_log(self.path, prev), warnings.CLEAR)

    def test_missing_partial_and_oversize_incomplete(self):
        self.assertEqual(warnings.assess_final_log(self.path), warnings.INCOMPLETE)
        self.path.write_text('incomplete')
        self.assertEqual(warnings.assess_final_log(self.path), warnings.INCOMPLETE)
        with patch.object(warnings, 'MAX_FINAL_LOG_BYTES', 3):
            self.assertEqual(warnings.assess_final_log(self.path), warnings.INCOMPLETE)

    def test_record_ownership_and_acceptance(self):
        c = CompileCoordinator()
        old = c.start('a', None, 'pdflatex', RequestKind.FULL)
        c.replace_document()
        req = c.start('b', None, 'pdflatex', RequestKind.FULL)
        self.assertFalse(c.finish(old, 'Succeeded', '', accepted=True, warning=warnings.UNRESOLVED))
        self.assertTrue(c.finish(req, 'Succeeded', '', accepted=True, warning=warnings.UNRESOLVED))
        self.assertEqual(c.freshness, 'Current')
        self.assertEqual(warnings.successful_build_label(c.record.warning), 'Build OK — unresolved references')
        self.assertEqual(c.record.request, req)
        new = c.start('b', None, 'pdflatex', RequestKind.FULL)
        c.finish(new, 'Failed', '', warning=warnings.UNRESOLVED)
        self.assertEqual(c.record.warning, '')

    def test_quick_and_obsolete_results_discard_warning(self):
        c = CompileCoordinator()
        req = c.start('a', None, 'pdflatex', RequestKind.COMPILE)
        c.finish(req, 'Succeeded', '', accepted=True, warning=warnings.UNRESOLVED)
        self.assertEqual(c.record.warning, '')
        req = c.start('a', None, 'pdflatex', RequestKind.FULL)
        c.edit()
        c.finish(req, 'Succeeded', '', accepted=True, warning=warnings.UNRESOLVED)
        self.assertEqual(c.record.state, 'Obsolete')
        self.assertEqual(c.record.warning, '')


@unittest.skipUnless(shutil.which('pdflatex') and shutil.which('pdftotext'), 'real pdfLaTeX/pdftotext unavailable')
class RealToolchainTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.build = self.root / 'build'
        self.build.mkdir()
        (self.root / 'refs.bib').write_text('@book{example, author={Jane Doe}, title={Example}, year={2020}, publisher={Example Press}}')
        self.env = os.environ.copy()
        for key in ('TEXINPUTS', 'BIBINPUTS', 'BSTINPUTS'):
            self.env[key] = str(self.root) + os.pathsep + self.env.get(key, '')

    def run_tool(self, argv, cwd):
        result = subprocess.run(argv, cwd=cwd, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout.decode(errors='replace')[-4000:])
        return result.stdout

    def latex(self):
        self.run_tool(['pdflatex', '-interaction=nonstopmode', '-file-line-error', '-halt-on-error', '-no-shell-escape', f'-output-directory={self.build}', str(self.build / 'job.tex')], self.root)

    def put(self, body, encoding='utf-8', preamble=''):
        text = '\\documentclass{article}\n' + preamble + '\n\\begin{document}\n' + body + '\n\\end{document}\n'
        (self.build / 'job.tex').write_bytes(encode_source_text(text, encoding, b'', '\n'))

    def test_real_included_bibtex_latin1(self):
        self.put('Café.\\include{chapter}', 'latin-1', r'\usepackage[latin1]{inputenc}')
        (self.root / 'chapter.tex').write_text(r'Citation \cite{example}.\bibliographystyle{plain}\bibliography{refs}')
        self.latex()
        self.assertNotIn(b'\\bibdata', (self.build / 'job.aux').read_bytes())
        self.assertEqual(bib.required_bibliography_tool(self.build, 'job'), 'bibtex')
        self.assertEqual(warnings.assess_final_log(self.build / 'job.log'), warnings.UNRESOLVED)
        # Test the real canonical name if available. Debian test host may expose
        # the original executable despite a broken alternatives symlink. This
        # is a test-only explicit path; runtime discovery is not changed.
        tool = shutil.which('bibtex') or shutil.which('bibtex.original')
        if not tool:
            self.skipTest('real BibTeX executable unavailable (AUX detection already exercised)')
        self.run_tool([tool, 'job'], self.build)
        self.latex(); self.latex()
        self.assertEqual(warnings.assess_final_log(self.build / 'job.log'), warnings.CLEAR)
        out = self.run_tool(['pdftotext', str(self.build / 'job.pdf'), '-'], self.root).decode()
        self.assertIn('Café', unicodedata.normalize('NFC', out))
        self.assertIn('Citation [1]', out)
        self.assertIn('Jane Doe', out)

    def test_real_no_bibliography_and_unresolved_reference(self):
        self.put(r'An unresolved reference: \ref{missing}.')
        for _ in range(3):
            self.latex()
            self.assertIsNone(bib.required_bibliography_tool(self.build, 'job'))
        self.assertEqual(warnings.assess_final_log(self.build / 'job.log'), warnings.UNRESOLVED)

    def test_real_biber(self):
        if not shutil.which('biber') or not shutil.which('kpsewhich'):
            self.skipTest('Biber unavailable')
        if subprocess.run(['kpsewhich', 'biblatex.sty'], stdout=subprocess.DEVNULL).returncode:
            self.skipTest('biblatex package unavailable')
        self.put(r'Citation \cite{example}.\printbibliography', preamble=r'\usepackage[backend=biber]{biblatex}\addbibresource{refs.bib}')
        self.latex()
        self.assertEqual(bib.required_bibliography_tool(self.build, 'job'), 'biber')
        self.run_tool(['biber', 'job'], self.build)
        self.latex(); self.latex()
        self.assertEqual(warnings.assess_final_log(self.build / 'job.log'), warnings.CLEAR)
        out = self.run_tool(['pdftotext', str(self.build / 'job.pdf'), '-'], self.root).decode()
        self.assertIn('Doe', out)
