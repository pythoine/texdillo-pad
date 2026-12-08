"""Canonical conversion helpers between Python string indices and Qt UTF-16 offsets."""
from __future__ import annotations


def utf16_length(text: str) -> int:
    """Return the number of UTF-16 code units used by *text* (without a BOM)."""
    return len(str(text).encode("utf-16-le")) // 2


def python_index_to_utf16(text: str, index: int) -> int:
    """Convert a Python code-point index into a Qt UTF-16 code-unit offset."""
    value = str(text)
    index = int(index)
    if index < 0 or index > len(value):
        raise ValueError("Python index is outside the string boundary.")
    return utf16_length(value[:index])


def utf16_index_to_python(text: str, offset: int) -> int:
    """Convert a Qt UTF-16 offset into a Python code-point index.

    Offsets that split a surrogate pair are invalid and raise ValueError.
    """
    value = str(text)
    offset = int(offset)
    total = utf16_length(value)
    if offset < 0 or offset > total:
        raise ValueError("UTF-16 offset is outside the string boundary.")
    if offset == 0:
        return 0
    running = 0
    for index, char in enumerate(value, start=1):
        running += utf16_length(char)
        if running == offset:
            return index
        if running > offset:
            raise ValueError("UTF-16 offset splits a surrogate pair.")
    return len(value)
