import unittest

from texdillo_pad.utf16_positions import python_index_to_utf16, utf16_index_to_python, utf16_length


class Utf16PositionTests(unittest.TestCase):
    def assert_round_trip(self, text: str) -> None:
        for py_index in range(len(text) + 1):
            qt_offset = python_index_to_utf16(text, py_index)
            self.assertEqual(utf16_index_to_python(text, qt_offset), py_index)

    def test_lengths(self):
        self.assertEqual(utf16_length("plain ASCII"), len("plain ASCII"))
        self.assertEqual(utf16_length("café"), 4)
        self.assertEqual(utf16_length("a😀b"), 4)
        self.assertEqual(utf16_length("a😀b🚀c"), 7)

    def test_round_trip_ascii_bmp_and_non_bmp(self):
        for value in ("plain ASCII", "café", "αβγ", "a😀b", "😀alpha", "a😀b🚀c"):
            with self.subTest(value=value):
                self.assert_round_trip(value)

    def test_known_offsets_after_emoji(self):
        self.assertEqual(python_index_to_utf16("abc😀def", 4), 5)
        self.assertEqual(utf16_index_to_python("abc😀def", 5), 4)
        self.assertEqual(python_index_to_utf16("αβ😀γ", 3), 4)
        self.assertEqual(utf16_index_to_python("αβ😀γ", 4), 3)

    def test_invalid_boundaries_rejected(self):
        with self.assertRaises(ValueError):
            python_index_to_utf16("abc", -1)
        with self.assertRaises(ValueError):
            python_index_to_utf16("abc", 4)
        with self.assertRaises(ValueError):
            utf16_index_to_python("😀", 1)
        with self.assertRaises(ValueError):
            utf16_index_to_python("abc", 4)


if __name__ == "__main__":
    unittest.main()
