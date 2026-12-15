"""Compact Diagnostics layout and metadata; no Qt required for source contracts."""
import ast
from html import escape
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

PKG = Path(__file__).resolve().parents[1]
PANEL = next(n for n in ast.parse((PKG / 'diagnostics.py').read_text()).body
             if isinstance(n, ast.ClassDef) and n.name == 'DiagnosticsPanel')


class CompactDiagnosticsTests(unittest.TestCase):
    def test_single_footer_and_initial_height(self):
        init = ast.unparse(next(n for n in PANEL.body if isinstance(n, ast.FunctionDef) and n.name == '__init__'))
        self.assertIn('layout.setContentsMargins(4, 4, 4, 4)', init)
        self.assertIn('layout.setSpacing(4)', init)
        self.assertEqual(init.count('layout.addWidget('), 1)
        self.assertIn('layout.addWidget(self.output, 1)', init)
        self.assertIn('label.setWordWrap(False)', init)
        self.assertIn('buttons.addWidget(self.path_label)', init)
        self.assertIn('buttons.addWidget(self.status_label, 1)', init)
        self.assertLess(init.index('buttons.addWidget(self.status_label, 1)'), init.index('buttons.addWidget(self.copy_button)'))
        self.assertIn('self._diagnostics_height = 150', (PKG / 'app.py').read_text())

    def test_metadata_only_in_footer_and_escaped_tooltips(self):
        # Execute the exact record-rendering method with lightweight widget doubles.
        node = next(n for n in PANEL.body if isinstance(n, ast.FunctionDef) and n.name == 'set_record')
        ns = {'Path': Path, 'BuildRecord': object, 'escape': escape, 'compact_errors': lambda log: []}
        exec(compile(ast.Module(body=[node], type_ignores=[]), '<diagnostics set_record>', 'exec'), ns)
        pane = SimpleNamespace(path_label=Mock(), status_label=Mock(), output=Mock(),
                               copy_button=Mock(), setWindowTitle=Mock(), _display_record=object())
        path = Path('/tmp/<document>&.tex')
        origin = Path('/tmp/<source>&.tex')
        request = SimpleNamespace(source_path=origin, engine='pdflatex', build_mode='Compile')
        record = SimpleNamespace(log='original log', state='Succeeded', request=request)
        render = ns['set_record']
        render(pane, path, record, current=True)
        pane.path_label.setText.assert_called_once_with('Diagnostics')
        pane.status_label.setText.assert_called_once_with('pdflatex · Compile · Succeeded')
        tip = pane.status_label.setToolTip.call_args.args[0]
        self.assertIn(escape(str(path)), tip)
        self.assertIn(escape(str(origin)), tip)
        self.assertNotIn(str(path), tip)
        self.assertNotIn(str(origin), tip)
        self.assertEqual(pane.path_label.setToolTip.call_args.args[0], tip)
        pane.output.setPlainText.assert_called_once_with('original log')
        render(pane, path, record, current=False)
        self.assertIn('earlier revision or context', pane.status_label.setText.call_args.args[0])
        pane.output.setPlainText.assert_called_once_with('original log')
        render(pane, None, None, current=False)
        self.assertEqual(pane.status_label.setText.call_args.args[0], 'No compilation recorded.')
        self.assertNotIn('Build source:', pane.status_label.setToolTip.call_args.args[0])
        pane.copy_button.setEnabled.assert_called_with(False)
