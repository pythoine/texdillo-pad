"""Source contract for the embedded console; native behaviour tested separately."""
import ast
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]


class EmbeddedDiagnosticsTests(unittest.TestCase):
    def test_toggle_is_layout_only(self):
        tree = ast.parse((PKG / 'app.py').read_text())
        window = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'TexdilloPadWindow')
        for name in ('toggle_diagnostics', '_diagnostics_closed'):
            fn = next(n for n in window.body if isinstance(n, ast.FunctionDef) and n.name == name)
            attrs = {n.attr for n in ast.walk(fn) if isinstance(n, ast.Attribute)}
            self.assertFalse(attrs & {'preview', 'compiler', 'compile_state', 'live_timer', 'setParent', 'raise_', 'activateWindow', 'singleShot'})
        build = next(n for n in window.body if isinstance(n, ast.FunctionDef) and n.name == '_build_ui')
        body = ast.unparse(build)
        self.assertEqual(body.count('DiagnosticsPanel('), 1)
        self.assertIn('self.diagnostics_splitter.addWidget(self.workspace_splitter)', body)
        self.assertIn('self.diagnostics_splitter.addWidget(self.diagnostics_dialog)', body)
        self.assertIn('self.diagnostics_dialog.hide()', body)

    def test_console_does_not_install_second_f4_or_pdf_dependencies(self):
        source = (PKG / 'diagnostics.py').read_text()
        for forbidden in ('QShortcut', 'QDialog', 'QDockWidget', 'QtPdf', 'QPdfView', 'setParent(', 'singleShot('):
            self.assertNotIn(forbidden, source)
        self.assertIn('self.output.setReadOnly(True)', source)
        self.assertIn('self.closed.emit()', source)
