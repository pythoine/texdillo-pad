# Texdillo Pad 0.1.0 — Interface Completeness & Audit Closure

Texdillo Pad 0.1.0 is built directly from 0.0.9 and closes the remaining findings from the 0.0.6 whole-source audit.

Highlights:

- Adds **Build → TeX Engine → pdfLaTeX / XeLaTeX / LuaLaTeX** so compiler selection remains available in AppMenu Only mode.
- Synchronises the Build-menu engine group, Ribbon engine combo and persisted engine preference through one canonical setter.
- Makes compilation use that canonical preference rather than reading Ribbon visibility/state.
- Replaces the manually maintained Keyboard Shortcuts list with discovery from the live shortcut-bearing QAction registry.
- Adds source-contract regression tests for the accepted single-row Ribbon, horizontal overflow and AppMenu-only recovery.
- Adds bundled off-screen Qt tests for engine synchronisation, toolbar hide/restore, shortcut discovery, one-row geometry and overflow; these are skipped rather than claimed as passed when PyQt6/Qt is unavailable.
- Reconciles architecture, feature-matrix, QA and release documentation with the current Texdillo identity, central-packaging boundary and experimental validation status.

No new TeX engines, editor features, themes, command-library catalogue entries, packaging scripts, workspaces or SyncTeX functionality are introduced.

## Audit lineage

- **0.0.7 — State & File Safety:** shared multi-window preference persistence, transactional Command Library imports, missing-backing-file recovery and testing-claim correction.
- **0.0.8 — Editor Correctness & Unicode:** canonical UTF-16 conversion, one-match Replace plus separate Replace All, deterministic Fraction/List carets.
- **0.0.9 — Compiler Integrity & Packaging Decoupling:** bounded build-generation retention, packaging-independent documentation resolution, Suite extension parity, generated-debris rejection and central packaging ownership.
- **0.1.0 — Interface Completeness & Audit Closure:** AppMenu engine access/synchronisation, live-action shortcut discovery, Ribbon/AppMenu interface regression coverage and documentation reconciliation.

0.1.0 is an **experimental milestone**, not a stable-production declaration. Live GUI, touchscreen, desktop-integration and centrally produced package validation require testing on the target systems.
