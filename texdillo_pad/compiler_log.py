"""Bounded compiler output with exact legacy tail and truncation semantics."""
from __future__ import annotations

from collections import deque

TRUNCATION_NOTICE = "[earlier compiler output truncated]\n"


class BoundedCompilerLog:
    def __init__(self, limit: int) -> None:
        if limit <= 0:
            raise ValueError("Compiler log limit must be positive")
        self.limit = limit
        self.clear()

    def clear(self) -> None:
        self._parts: deque[str] = deque()
        self.length = 0
        self.truncated = False

    def append(self, text: str) -> None:
        if not text:
            return
        self._parts.append(text)
        self.length += len(text)
        if self.length > self.limit:
            self.truncated = True
            excess = self.length - self.limit
            while excess:
                first = self._parts.popleft()
                if len(first) <= excess:
                    excess -= len(first)
                else:
                    self._parts.appendleft(first[excess:])
                    excess = 0
            self.length = self.limit

    def text(self) -> str:
        return (TRUNCATION_NOTICE if self.truncated else "") + "".join(self._parts)
