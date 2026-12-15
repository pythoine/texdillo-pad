"""Presentation ownership and switching, using the real window methods without Qt."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

PKG = Path(__file__).resolve().parents[1]
WINDOW = next(n for n in ast.parse((PKG / 'app.py').read_text()).body
              if isinstance(n, ast.ClassDef) and n.name == 'TexdilloPadWindow')
METHODS = {n.name: n for n in WINDOW.body if isinstance(n, ast.FunctionDef)}


class Pane:
    def __init__(self):
        self.hidden = True
        self.set_record = Mock()
        self.copy_view_from = Mock()

    def isHidden(self):
        return self.hidden

    def show(self):
        self.hidden = False

    def hide(self):
        self.hidden = True


class DetachableDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        names = ('toggle_diagnostics', '_switch_diagnostics_presentation',
                 '_diagnostics_closed', '_refresh_diagnostics')
        ns = {}
        exec(compile(ast.Module(body=[METHODS[n] for n in names], type_ignores=[]),
                     '<diagnostics methods>', 'exec'), ns)
        self.pane, self.detached = Pane(), Pane()
        self.checked = False
        self.record = SimpleNamespace(request=object())
        self.split = Mock()
        self.split.height.return_value = 500
        self.split.handleWidth.return_value = 4
        self.split.sizes.return_value = [270, 226]
        w = SimpleNamespace(_closing=False, diagnostics_dialog=self.pane,
                            _detached_diagnostics=None, _diagnostics_detached=False,
                            _diagnostics_height=150, diagnostics_splitter=self.split,
                            file_path=Path('test.tex'),
                            compile_state=SimpleNamespace(record=self.record, matches=lambda r: True),
                            show_diagnostics_action=SimpleNamespace(setChecked=self.set_checked,
                                                                    isChecked=lambda: self.checked))
        self.w = w
        for name in names:
            setattr(w, name, ns[name].__get__(w))
        w._ensure_detached_diagnostics = self.ensure

    def set_checked(self, value):
        self.checked = value

    def ensure(self):
        self.w._detached_diagnostics = self.detached
        return self.detached

    def test_roundtrip_visibility_and_height(self):
        w = self.w
        w.toggle_diagnostics(True)
        self.assertFalse(self.pane.hidden)
        self.assertIsNone(w._detached_diagnostics)
        w._switch_diagnostics_presentation()
        self.assertTrue(self.pane.hidden)
        self.assertFalse(self.detached.hidden)
        self.assertTrue(self.checked)
        self.assertEqual(w._diagnostics_height, 226)
        self.detached.copy_view_from.assert_called_once_with(self.pane)
        w._diagnostics_closed()
        self.assertFalse(self.checked)
        self.assertTrue(self.detached.hidden)
        w.toggle_diagnostics(True)
        self.assertFalse(self.detached.hidden)
        w._switch_diagnostics_presentation()
        self.assertFalse(self.pane.hidden)
        self.assertTrue(self.detached.hidden)
        self.assertTrue(self.checked)
        self.assertFalse(w._diagnostics_detached)
        self.split.setSizes.assert_called_with([270, 226])
        self.pane.copy_view_from.assert_called_once_with(self.detached)

    def test_record_updates_never_open_hidden_presentations(self):
        w = self.w
        w.toggle_diagnostics(True)
        w._switch_diagnostics_presentation()
        w.toggle_diagnostics(False)
        w._refresh_diagnostics()
        for pane in (self.pane, self.detached):
            self.assertTrue(pane.hidden)
            pane.set_record.assert_called_with(w.file_path, self.record, current=True)
        w._switch_diagnostics_presentation()
        self.assertTrue(self.detached.hidden)
        w._closing = True
        w.toggle_diagnostics(True)
        self.assertFalse(self.checked)

    def test_separate_window_contract(self):
        ensure = ast.unparse(METHODS['_ensure_detached_diagnostics'])
        self.assertIn('DiagnosticsPanel(None)', ensure)
        self.assertIn('WA_QuitOnClose, False', ensure)
        self.assertIn('pane.addAction(self.show_diagnostics_action)', ensure)
        self.assertNotIn('WindowStaysOnTopHint', ensure)
        for name in ('_ensure_detached_diagnostics', '_switch_diagnostics_presentation', 'toggle_diagnostics'):
            attrs = {n.attr for n in ast.walk(METHODS[name]) if isinstance(n, ast.Attribute)}
            self.assertFalse(attrs & {'preview', 'compiler', 'setParent', 'singleShot', 'compile_state', 'live_timer'})
        shutdown = ast.unparse(METHODS['_shutdown_resources'])
        self.assertIn('detached.removeAction(self.show_diagnostics_action)', shutdown)
        self.assertIn('detached.deleteLater()', shutdown)
