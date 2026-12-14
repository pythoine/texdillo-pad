"""GUI-independent request ownership, freshness and coalescing for one editor."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from enum import IntEnum
from texdillo_pad.file_io import encode_source_text


class RequestKind(IntEnum):
    LIVE = 1
    COMPILE = 2
    FULL = 3


@dataclass(frozen=True, slots=True)
class CompileRequest:
    request_id: int
    document_id: int
    revision: int
    context: int
    source_hash: str
    source_path: Path | None
    working_directory: Path
    engine: str
    kind: RequestKind
    encoding: str = "utf-8"
    bom: bytes = b""
    newline: str = "\n"

    @property
    def full(self) -> bool:
        return self.kind == RequestKind.FULL

    @property
    def request_origin(self) -> str:
        return "live" if self.kind == RequestKind.LIVE else "manual"

    @property
    def build_mode(self) -> str:
        return "Full Build" if self.full else "Compile"


@dataclass(frozen=True, slots=True)
class BuildRecord:
    request: CompileRequest
    state: str
    log: str = ""
    warning: str = ""


class CompileCoordinator:
    def __init__(self) -> None:
        self.document_id = 0
        self.revision = 0
        self.context = 0
        self.sequence = 0
        self.active: CompileRequest | None = None
        self.pending: RequestKind | None = None
        self.accepted: CompileRequest | None = None
        self.record: BuildRecord | None = None
        self.build_state = "Idle"
        self.serialization: tuple[str, bytes, str] | None = None

    def replace_document(self) -> None:
        self.document_id += 1
        self.serialization = None
        self.revision = 0
        self.context += 1
        self.active = None
        self.pending = None
        self.accepted = None
        self.record = None
        self.build_state = "Idle"

    def edit(self) -> None:
        self.revision += 1

    def change_context(self, *, compilable: bool = True) -> None:
        self.context += 1
        if self.active is not None and self.record is not None:
            self.record = BuildRecord(self.active, "Retired", self.record.log)
        self.active = None
        if not compilable:
            self.pending = None
            self.accepted = None
            self.record = None
        self.build_state = "Idle"

    def queue(self, kind: RequestKind) -> None:
        self.pending = max(kind, self.pending or kind)

    def take_pending(self, *, live_allowed: bool) -> RequestKind | None:
        kind, self.pending = self.pending, None
        if kind == RequestKind.LIVE and not live_allowed:
            return None
        return kind

    def start(self, text: str, path: Path | None, engine: str, kind: RequestKind, *, encoding: str = "utf-8", bom: bytes = b"", newline: str = "\n") -> CompileRequest:
        if self.active is not None:
            raise RuntimeError("Compilation already active")
        serialization = (encoding, bom, newline)
        if self.serialization is not None and self.serialization != serialization:
            self.change_context()
        self.serialization = serialization
        try:
            source_hash = hashlib.sha256(encode_source_text(text, encoding, bom, newline)).hexdigest()
        except (OSError, UnicodeError):
            # A request still owns the terminal serialization failure from the compiler.
            source_hash = ""
        self.sequence += 1
        request = CompileRequest(self.sequence, self.document_id, self.revision, self.context,
                                 source_hash,
                                 path, path.parent if path else Path.cwd(), engine, kind, encoding, bom, newline)
        self.active = request
        self.build_state = "Building"
        self.record = BuildRecord(request, "Building")
        return request

    def owns(self, request: CompileRequest | None) -> bool:
        return request is not None and request == self.active and request.document_id == self.document_id and request.context == self.context

    def matches(self, request: CompileRequest | None) -> bool:
        return request is not None and request.document_id == self.document_id and request.context == self.context and request.revision == self.revision

    @property
    def freshness(self) -> str:
        return "Unavailable" if self.accepted is None else "Current" if self.matches(self.accepted) else "Stale"

    def finish(self, request: CompileRequest, state: str, log: str, *, accepted: bool = False, warning: str = "") -> bool:
        if not self.owns(request):
            return False
        if accepted and (not self.matches(request) or not request.source_hash):
            accepted = False
            state = "Obsolete"
        if accepted:
            self.accepted = request
        self.active = None
        self.record = BuildRecord(request, state, log, warning if accepted and state == "Succeeded" and request.full else "")
        self.build_state = state
        return True
