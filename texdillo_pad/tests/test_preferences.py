import json
from pathlib import Path
import tempfile
import unittest

from texdillo_pad.preferences import PreferenceStore


def command(key: str, label: str) -> dict:
    return {
        "key": key,
        "label": label,
        "category": "Custom",
        "description": "",
        "template": label,
        "languages": ["latex"],
    }


class PreferenceStoreTests(unittest.TestCase):
    def test_two_clients_preserve_unrelated_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "texdillopad.json"
            first = PreferenceStore(path)
            second = PreferenceStore(path)
            first_snapshot = first.load()
            second_snapshot = second.load()

            first.update({"toolbar_mode": "appmenu"})
            second.update({"source_theme": "dark"})

            result = first.load()
            self.assertEqual(result["toolbar_mode"], "appmenu")
            self.assertEqual(result["source_theme"], "dark")
            self.assertEqual(first_snapshot["toolbar_mode"], "ribbon")
            self.assertEqual(second_snapshot["source_theme"], "system")

    def test_custom_command_delta_preserves_other_window_addition(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "texdillopad.json"
            first = PreferenceStore(path)
            second = PreferenceStore(path)
            baseline_a = first.load()["custom_commands"]
            baseline_b = second.load()["custom_commands"]

            first.update({}, custom_baseline=baseline_a, custom_current=[command("a", "A")])
            second.update({}, custom_baseline=baseline_b, custom_current=[command("b", "B")])

            keys = {item["key"] for item in first.load()["custom_commands"]}
            self.assertEqual(keys, {"a", "b"})

    def test_favourite_delta_preserves_other_window_addition(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "texdillopad.json"
            first = PreferenceStore(path)
            second = PreferenceStore(path)
            first.update({}, favourites_baseline=[], favourites_current=["section"])
            second.update({}, favourites_baseline=[], favourites_current=["figure"])
            self.assertEqual(set(first.load()["favourite_commands"]), {"section", "figure"})

    def test_writes_valid_json_atomically(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "texdillopad.json"
            store = PreferenceStore(path)
            store.update({"toolbar_mode": "appmenu"})
            decoded = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(decoded["toolbar_mode"], "appmenu")
            self.assertFalse(path.with_suffix(".json.tmp").exists())

    def test_custom_commands_survive_unrelated_toolbar_save(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "texdillopad.json"
            first = PreferenceStore(path)
            second = PreferenceStore(path)
            baseline = first.load()["custom_commands"]
            first.update({}, custom_baseline=baseline, custom_current=[command("a", "A")])
            second.update({"toolbar_mode": "appmenu"})
            result = first.load()
            self.assertEqual({item["key"] for item in result["custom_commands"]}, {"a"})
            self.assertEqual(result["toolbar_mode"], "appmenu")

    def test_favourites_survive_unrelated_toolbar_save(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "texdillopad.json"
            first = PreferenceStore(path)
            second = PreferenceStore(path)
            first.update({}, favourites_baseline=[], favourites_current=["section"])
            second.update({"toolbar_mode": "appmenu"})
            result = first.load()
            self.assertEqual(set(result["favourite_commands"]), {"section"})
            self.assertEqual(result["toolbar_mode"], "appmenu")

    def test_reverse_save_order_preserves_unrelated_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "texdillopad.json"
            first = PreferenceStore(path)
            second = PreferenceStore(path)
            second.update({"source_theme": "dark"})
            first.update({"toolbar_mode": "appmenu"})
            result = first.load()
            self.assertEqual(result["toolbar_mode"], "appmenu")
            self.assertEqual(result["source_theme"], "dark")


if __name__ == "__main__":
    unittest.main()
