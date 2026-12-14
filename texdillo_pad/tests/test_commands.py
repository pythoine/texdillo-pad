import json
import unittest

from texdillo_pad.command_io import CommandCollectionError, build_command_collection, parse_command_collection, plan_command_import
from texdillo_pad.latex_commands import (
    COMMAND_BY_KEY,
    CURSOR_TOKEN,
    SELECTION_TOKEN,
    render_template,
    validate_custom_command,
)


class CommandLibraryTests(unittest.TestCase):
    def test_builtin_section_renders_real_tex(self):
        spec = COMMAND_BY_KEY["section"]
        rendered, caret = render_template(spec, "Introduction")
        self.assertEqual(rendered, r"\section{Introduction}")
        self.assertEqual(caret, len(r"\section{Introduction"))

    def test_environment_uses_real_newlines(self):
        spec = COMMAND_BY_KEY["itemize"]
        rendered, _caret = render_template(spec, "First item")
        self.assertIn("\n", rendered)
        self.assertIn(r"\begin{itemize}", rendered)
        self.assertIn(r"\item First item", rendered)
        self.assertNotIn(r"\n", rendered)

    def test_custom_command_round_trip(self):
        spec = validate_custom_command(
            key=None,
            label="My theorem",
            category="Writing",
            description="A personal theorem wrapper.",
            template=f"\\begin{{theorem}}\n{SELECTION_TOKEN}{CURSOR_TOKEN}\n\\end{{theorem}}",
            languages=("latex",),
        )
        collection = build_command_collection([spec], {spec.key, "section"})
        payload = json.dumps(collection).encode("utf-8")
        custom, favourites = parse_command_collection(payload)
        self.assertEqual(len(custom), 1)
        self.assertEqual(custom[0], spec)
        self.assertEqual(favourites, {spec.key, "section"})

    def test_legacy_texypad_collection_imports(self):
        legacy = build_command_collection([], {"section"})
        legacy["format"] = "texypad-command-collection"
        legacy["application"] = "Texypad"
        custom, favourites = parse_command_collection(json.dumps(legacy))
        self.assertEqual(custom, [])
        self.assertEqual(favourites, {"section"})

    def test_bibtex_builtin_is_language_scoped(self):
        self.assertEqual(COMMAND_BY_KEY["bib-article"].languages, ("bib",))

    @staticmethod
    def _custom(index: int, *, label: str | None = None):
        return validate_custom_command(
            key=f"custom:{index}",
            label=label or f"Command {index}",
            category="Custom",
            description="",
            template=f"value-{index}",
            languages=("latex",),
        )

    def test_import_merge_exact_limit_succeeds(self):
        current = [self._custom(index) for index in range(199)]
        incoming = [self._custom(199)]
        merged, favourites, counts = plan_command_import(current, set(), incoming, set(), mode="merge")
        self.assertEqual(len(merged), 200)
        self.assertEqual(favourites, set())
        self.assertEqual(counts["added"], 1)

    def test_import_merge_over_limit_is_transactional(self):
        current = [self._custom(index) for index in range(200)]
        incoming = [self._custom(200)]
        with self.assertRaises(CommandCollectionError):
            plan_command_import(current, {"section"}, incoming, {"figure"}, mode="merge")
        self.assertEqual(len(current), 200)
        self.assertEqual(current[0].key, "custom:0")

    def test_import_merge_reports_duplicate_and_conflict(self):
        original = self._custom(1, label="Original")
        duplicate = self._custom(1, label="Original")
        conflict = self._custom(1, label="Different")
        merged, _favourites, counts = plan_command_import([original], set(), [duplicate], set(), mode="merge")
        self.assertEqual(merged, [original])
        self.assertEqual(counts["skipped"], 1)
        merged, _favourites, counts = plan_command_import([original], set(), [conflict], set(), mode="merge")
        self.assertEqual(merged, [original])
        self.assertEqual(counts["conflicts"], 1)

    def test_import_replace_validates_before_replacement(self):
        imported = [self._custom(index) for index in range(200)]
        replacement, _favourites, counts = plan_command_import([], set(), imported, set(), mode="replace")
        self.assertEqual(len(replacement), 200)
        self.assertEqual(counts["added"], 200)


if __name__ == "__main__":
    unittest.main()
