"""Pure helpers for retaining bounded TeX compiler build generations."""
from __future__ import annotations

import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path


def prune_build_generations(root: Path, keep: int = 3) -> list[Path]:
    """Remove older ``build-*`` directories and return those removed.

    The newest *keep* generations are retained by lexical generation name.
    Non-build files/directories are ignored. Cleanup is best-effort.
    """
    keep = max(0, int(keep))
    dirs = sorted((p for p in Path(root).glob("build-*") if p.is_dir()), key=lambda p: p.name)
    victims = dirs if keep == 0 else dirs[:-keep]
    removed: list[Path] = []
    for old in victims:
        try:
            shutil.rmtree(old)
        except OSError:
            continue
        removed.append(old)
    return removed


class PreviewStore:
    """Session-owned immutable PDF copies, outside ordinary build pruning."""

    def __init__(self, root: Path | None = None):
        # No TemporaryDirectory finalizer: unresolved native leases must survive
        # application/event-loop teardown rather than be forcibly unlinked.
        self.root = Path(tempfile.mkdtemp(prefix="texdillopad-preview-")) if root is None else root / "preview"
        self.root.mkdir(mode=0o700, exist_ok=True)
        self._pins: dict[Path, int] = {}
        self._closed = False

    def pin(self, path: Path) -> None:
        if self._closed:
            raise RuntimeError("Preview store is closed")
        self._pins[path] = self._pins.get(path, 0) + 1

    def unpin(self, path: Path) -> None:
        count = self._pins.get(path, 0)
        if count <= 1:
            self._pins.pop(path, None)
        else:
            self._pins[path] = count - 1
        if self._closed:
            self.retain(None)

    @contextmanager
    def lease(self, path: Path):
        self.pin(path)
        try:
            yield path
        finally:
            self.unpin(path)
            if not self._closed:
                self.retain(None)

    def close(self) -> None:
        self._closed = True
        self.retain(None)

    def stage(self, source: Path, request_id: int) -> Path:
        if self._closed:
            raise RuntimeError("Preview store is closed")
        target = self.root / f"preview-{request_id:06d}.pdf"
        with source.open("rb") as input_file:
            # Exclusive creation: a duplicate identifier must never overwrite or unlink an existing PDF.
            output = target.open("xb")
            try:
                with output:
                    shutil.copyfileobj(input_file, output)
            except Exception:
                target.unlink(missing_ok=True)
                raise
        return target

    def retain(self, active: Path | None, *, protected=()) -> None:
        keep = set(protected) | set(self._pins)
        if active is not None:
            keep.add(active)
        for path in self.root.glob("preview-*.pdf"):
            if path not in keep:
                try:
                    path.unlink()
                except OSError:
                    # Windows may hold a native handle briefly. Retry at next terminal result.
                    pass
        if self._closed and not self._pins:
            try:
                self.root.rmdir()
            except OSError:
                pass
