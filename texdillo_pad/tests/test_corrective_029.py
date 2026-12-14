"""Pure architecture and compiler-log regression checks."""
from __future__ import annotations

import ast
import builtins
import random
import symtable
import unittest
from pathlib import Path

from texdillo_pad.compiler_log import BoundedCompilerLog, TRUNCATION_NOTICE

PKG = Path(__file__).resolve().parents[1]
MODULES = ('document_controller', 'library_controller', 'library_widgets', 'help_dialogs', 'dialog_helpers', 'compiler_log')


class BoundedLogTests(unittest.TestCase):
    def compare(self, chunks, limit):
        log = BoundedCompilerLog(limit)
        parts = []
        for chunk in chunks:
            if chunk:
                parts.append(chunk)
                if sum(len(p) for p in parts) > limit:
                    parts = [TRUNCATION_NOTICE + ''.join(parts)[-limit:]]
            log.append(chunk)
            expected = ''.join(parts)
            self.assertEqual(log.text(), expected)
            self.assertEqual(log.length, min(len(expected), limit))
            self.assertEqual(log.length, sum(map(len, log._parts)))
        return log

    def test_threshold_empty_and_unicode(self):
        self.compare(['', 'abc', '😀é', '\n', 'z', '', '🧪', 'last'], 5)

    def test_oversized_chunks_and_reset(self):
        log = self.compare(['x' * 260_000, '', '😀' * 300_000, 'tail'], 256_000)
        log.clear()
        self.assertEqual((log.text(), log.length, log.truncated), ('', 0, False))
        log.append('new build')
        self.assertEqual(log.text(), 'new build')

    def test_many_chunks_and_stages(self):
        rng = random.Random(29)
        chunks = ['===== LaTeX pass 1 =====\n'] + ['x😀é' * rng.randrange(0, 20) for _ in range(500)] + ['===== Biber =====\n', '\nCompilation stopped.\n']
        self.compare(chunks, 123)

    def test_compiler_integration_source(self):
        source = (PKG / 'compiler.py').read_text()
        self.assertIn('MAX_LOG_CHARS = 256_000', source)
        self.assertIn('self._log.clear()', source)
        self.assertIn('self._log.append(text)', source)
        self.assertIn('log = self._log.text()', source)
        self.assertNotIn('sum(len(part)', source)


class ArchitectureTests(unittest.TestCase):
    def test_all_extracted_controller_operations_delegate(self):
        window = next(n for n in ast.parse((PKG/'app.py').read_text()).body if isinstance(n, ast.ClassDef) and n.name == 'TexdilloPadWindow')
        methods = {n.name: n for n in window.body if isinstance(n, ast.FunctionDef)}
        for module in ('document_controller', 'library_controller', 'help_dialogs'):
            tree = ast.parse((PKG/f'{module}.py').read_text())
            for fn in (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.args.args and n.args.args[0].arg == 'self'):
                with self.subTest(module=module, method=fn.name):
                    method = methods[fn.name]
                    self.assertEqual(ast.dump(method.args), ast.dump(fn.args))
                    self.assertEqual(len(method.body), 1)
                    call = method.body[0].value
                    self.assertIsInstance(call, ast.Call)
                    self.assertEqual(ast.unparse(call.func), f'{module}.{fn.name}')
                    self.assertEqual([ast.unparse(a) for a in call.args], [a.arg for a in fn.args.args])
                    self.assertEqual([(k.arg, ast.unparse(k.value)) for k in call.keywords], [(a.arg, a.arg) for a in fn.args.kwonlyargs])

    def test_runtime_modules_do_not_import_main_window_and_resolve_globals(self):
        for name in ('app', *MODULES):
            with self.subTest(module=name):
                source = (PKG/f'{name}.py').read_text()
                tree = ast.parse(source, feature_version=(3, 10))
                if name != 'app':
                    for node in tree.body:
                        if isinstance(node, ast.ImportFrom):
                            self.assertNotEqual(node.module, 'texdillo_pad.app')
                        if isinstance(node, ast.Import):
                            self.assertNotIn('texdillo_pad.app', [alias.name for alias in node.names])
                table = symtable.symtable(source, name, 'exec')
                defined = {s.get_name() for s in table.get_symbols() if s.is_imported() or s.is_assigned() or s.is_namespace()}
                def used_globals(scope):
                    found = {s.get_name() for s in scope.get_symbols() if s.is_global() and s.is_referenced()}
                    for child in scope.get_children():
                        found.update(used_globals(child))
                    return found
                self.assertEqual(used_globals(table) - defined - set(vars(builtins)), set())

    def test_redundant_state_removed(self):
        source = (PKG/'app.py').read_text()
        for token in ('_outline_lines', '_find_query', '_last_compile_success', '_current_preview_pdf'):
            self.assertNotIn(token, source)
        self.assertIn('self.find_counter.setText("—" if text[:1024] else "0/0")', source)
