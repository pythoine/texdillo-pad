# Texdillo Pad 0.1.1 — QA Closure & Test Effectiveness

Texdillo Pad 0.1.1 is built directly from 0.1.0. It adds no new product features; it strengthens the regression evidence for the original 0.0.6 whole-source audit corrections.

Highlights:

- Adds behavioural Qt tests for the actual missing-backing-file Save flow: Cancel, Recreate Original and Save Version As.
- Exercises Replace and Replace All through the live editor, including undo, Unicode/non-BMP text and replacement text containing the search term.
- Exercises UTF-16 correctness through actual Qt cursor, Find, highlighter and status-column paths.
- Verifies Fraction, Itemized List and Numbered List against real `QTextCursor` positions.
- Exercises compiler finalisation for success, LaTeX failure, bibliography-stage failure, cancellation and process error, including completion de-duplication and three-generation retention.
- Expands documentation-resolution tests to source/resource, executable-adjacent, installed share/doc, precedence and missing cases.
- Tests actual TeX-engine QActions, Ribbon combo changes, preference persistence, compile-path engine use and restart restoration.
- Tests AppMenu Only through the actual QAction, persistence across a fresh window and recovery through Ribbon Toolbar.
- Requires Keyboard Shortcuts rows to exactly equal the eligible live shortcut-bearing QAction registry.
- Verifies Ribbon overflow movement, wheel forwarding, one-row geometry and touch-pan threshold policy.
- Adds `qa/canonical_validate.py`: canonical 0.1.1 acceptance requires PyQt6/QtPdf and permits zero skipped tests.
- Supersedes the provisional 0.1.0 closure statement with `docs/AUDIT_CLOSURE_0.1.1.md`, including the previously omitted Insert-page package-QSS finding.

No new TeX engines, editor features, themes, command-library catalogue entries, packaging scripts, workspaces or SyncTeX functionality are introduced.

## Audit lineage

- **0.0.7 — State & File Safety:** implementation corrections for shared preferences, transactional imports, missing-backing-file recovery and testing-language truthfulness.
- **0.0.8 — Editor Correctness & Unicode:** implementation corrections for UTF-16 handling, Replace/Replace All and insertion carets.
- **0.0.9 — Compiler Integrity & Packaging Decoupling:** compiler retention, documentation resolution, Suite routing, source cleanliness and central packaging ownership.
- **0.1.0 — Interface Completeness:** AppMenu TeX-engine access, live-action shortcut discovery and initial Qt interface regression tests.
- **0.1.1 — QA Closure & Test Effectiveness:** behavioural regression strengthening and mandatory zero-skip canonical Qt validation.

0.1.1 remains an **experimental milestone**, not a stable-production declaration. Live touchscreen hardware, KDE Plasma global-menu integration, broad real-world LaTeX use and centrally produced package validation remain separate evidence requirements.
