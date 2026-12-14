import unittest
from pathlib import Path

from texdillo_pad.latex_commands import render_cursor_template
from texdillo_pad.utf16_positions import python_index_to_utf16


class EditorCorrectnessTests(unittest.TestCase):
    def test_fraction_template_caret(self):
        rendered, caret = render_cursor_template(r"\frac{[[selection]][[cursor]]}{}", "")
        self.assertEqual(rendered, r"\frac{}{}")
        self.assertEqual(rendered[:caret], r"\frac{")

    def test_fraction_selected_text_caret(self):
        rendered, caret = render_cursor_template(r"\frac{[[selection]][[cursor]]}{}", "😀x")
        self.assertEqual(rendered, r"\frac{😀x}{}")
        self.assertEqual(rendered[:caret], r"\frac{😀x")
        self.assertEqual(python_index_to_utf16(rendered, caret), len(r"\frac{") + 3)

    def test_itemize_template_caret(self):
        rendered, caret = render_cursor_template("\\begin{itemize}\n\\item [[selection]][[cursor]]\n\\end{itemize}", "")
        self.assertEqual(rendered[:caret], "\\begin{itemize}\n\\item ")
        self.assertTrue(rendered[caret:].startswith("\n\\end{itemize}"))

    def test_enumerate_template_caret(self):
        rendered, caret = render_cursor_template("\\begin{enumerate}\n\\item [[selection]][[cursor]]\n\\end{enumerate}", "")
        self.assertEqual(rendered[:caret], "\\begin{enumerate}\n\\item ")
        self.assertTrue(rendered[caret:].startswith("\n\\end{enumerate}"))

    def test_replace_source_contract(self):
        app = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('self.replace_action = self._action("Replace…"', app)
        self.assertIn('self.replace_all_action = self._action("Replace All…"', app)
        self.assertIn('def replace_all_text(self)', app)
        replace_region = app.split('def replace_text(self)', 1)[1].split('def go_to_line(self)', 1)[0]
        self.assertNotIn('.setPlainText(', replace_region)
        self.assertIn('Replaced 1 occurrence.', replace_region)
        self.assertIn('Replaced {count} occurrence(s).', replace_region)


if __name__ == "__main__":
    unittest.main()
