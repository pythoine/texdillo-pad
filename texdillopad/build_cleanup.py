"""Pure helpers for retaining bounded TeX compiler build generations."""
from __future__ import annotations

import shutil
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
