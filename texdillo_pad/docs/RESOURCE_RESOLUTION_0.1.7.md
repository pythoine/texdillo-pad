# Texdillo Pad 0.1.7 — frozen resource resolution corrective

Texdillo Pad 0.1.7 corrects a Portable/frozen resource-root discrepancy without adding AppImage-specific packaging logic.

## Problem

Portable execution resolves `texdillopad/assets/` relative to the imported package. The earlier frozen path forced the resource root to `sys._MEIPASS`, which only works when package data is flattened directly beneath that directory. A generic package-preserving freezer layout instead places application data under `_MEIPASS/texdillopad/assets/`, causing command icons and the application logo to be looked up one directory too high.

## Corrected contract

Runtime resources are application-package relative:

1. Prefer the directory containing `texdillopad.runtime_paths` when it owns `assets/`.
2. In a frozen layout, accept `_MEIPASS/texdillopad/` as the package-preserving location.
3. Retain `_MEIPASS/` only as a compatibility fallback for an older flattened layout.

The application does not know about AppImage directories or central packaging implementation details.

## Regression coverage

Automated tests construct Portable, package-preserving frozen and legacy flattened frozen layouts and verify that the application logo plus all 68 light and 68 dark command PNGs resolve successfully. Package-preserving layout wins if both frozen layouts are present.
