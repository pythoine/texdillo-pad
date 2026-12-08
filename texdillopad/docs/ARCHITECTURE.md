# Texdillo Pad architecture — 0.1.1

## Donor mapping

### Ricopad 0.4.1

Texdillo Pad adopts the tabbed Ribbon plus persistent AppMenu Only interaction model, five-tab File / Home / Insert / View / Help information architecture, compact hidden action menus, Pad-family title/dialog convention, status-bar layout concept and the four-item source root contract.

### Sheepy Pad 0.2.0-r1

Texdillo Pad adopts the source-editor approach (plain source, line-number gutter, source highlighting, current-line feedback, indentation, comment toggle, line duplication and Go To Line) and the use of Qt `QProcess` for an external toolchain rather than embedding a compiler.

### Portapad 0.0.2-r2

Texdillo Pad's preview is deliberately a PDF document/view pair using Qt PDF. The print path renders each PDF page to the selected printer at bounded raster dimensions, following Portapad's print strategy.

## Command Library

The exp2 Command Library adapts Timblee Pad's searchable/favourites/custom-library model to LaTeX rather than copying HTML-tag semantics directly. Built-ins are immutable metadata; user snippets are stored in preferences and may be exported as versioned `.texdillopadcommands` JSON collections. `[[selection]]` and `[[cursor]]` are editor-side insertion markers only and never reach the TeX source.

The Library is outside the source/print splitter in a second horizontal workspace splitter. It can therefore be placed on the left or right, or disabled as a sidebar while remaining available in a modeless floating dialog, without changing the user's source/PDF proportions.

## Live compile state machine

1. Text changes restart a single-shot timer.
2. Source-only view stops the timer; there is no point generating an invisible live preview.
3. Timer expiry starts a single compiler process if one is not already active.
4. If edits arrive while compilation is active, Texdillo Pad records one pending replacement build rather than spawning or repeatedly killing processes.
5. On success, the new PDF replaces the visible preview.
6. On failure, diagnostics update but the last valid PDF stays loaded.
7. On close, the process is stopped, QPdfDocument is closed and the private temporary directory is removed.

## Snapshot compilation

Unsaved editor contents are written only to Texdillo Pad's private temporary build tree. The TeX process uses the actual document directory as its working directory so ordinary relative `\\input`, images and bibliography paths can continue to resolve. The user's `.tex` file is not rewritten merely to refresh preview.

## Security boundary

LaTeX is a programmable document format and compiling untrusted TeX is not equivalent to passively viewing text. Texdillo Pad disables shell escape at the engine command line. This removes the normal `\\write18` shell-execution path, but users should still treat unknown TeX sources as active input to a complex native toolchain.


The application command-icon family is a packaged static asset set. Each shared QAction carries an icon key. Texdillo Pad chooses `assets/icons/commands/light/` for light application palettes and `assets/icons/commands/dark/` for dark palettes, then applies the same icon to Ribbon and menu surfaces. The two sets deliberately invert the approved notebook-derived treatment: silver-on-dark for light themes and dark-on-silver for dark themes.


## Qt PDF build dependency

The integrated print view requires `PyQt6.QtPdf` and `PyQt6.QtPdfWidgets`, so the source runtime requirement remains `PyQt6>=6.8,<6.12`. Platform packaging is administered centrally and is not part of this source tree; TeX engines and bibliography tools remain host runtime dependencies.


## Rebrand identity

Version 0.0.5 moves the application identity from Texypad to Texdillo Pad. Canonical runtime/package identifiers are `texdillopad` and `io.github.brunonlinespace.TexdilloPad`. The application may read the former Texypad preference path only as a migration fallback when the new configuration does not yet exist. New writes always use the Texdillo Pad configuration path. Command Library imports accept the former collection format for compatibility, while exports use the Texdillo Pad format.


## 0.0.6 Ribbon surface

The Ribbon remains a tabbed `QTabWidget`, but each tab contains one horizontal row of command groups. `RibbonScrollArea` supplies horizontal overflow, mouse-wheel forwarding and touch panning rather than wrapping commands onto a second row. The persisted `toolbar_mode` preference selects either the normal Ribbon or `appmenu`, which hides the Ribbon while preserving the native application menu and desktop global-menu export.


## 0.0.7 shared preference and file-safety layer

`preferences.py` owns one process-shared `PreferenceStore` per canonical configuration path. Each window keeps a local baseline and writes only changed ordinary fields; custom commands and favourites are reconciled as baseline/current deltas against the latest persisted state under a process lock. Writes remain atomic.

Command-collection imports are planned before mutation, including capacity and canonical-key conflict accounting. The active document also tracks whether it originated from a backing file; when that path disappears, ordinary Save routes through an explicit recovery decision instead of silently recreating the file.


## 0.0.8 editor-position layer

`utf16_positions.py` is the canonical boundary between Python string indices and Qt text positions. Regex/highlighter ranges and cursor targets are converted through this module before entering Qt APIs. Marker-based insertion returns a Python caret index from `latex_commands.py`; `app.py` converts that index to a UTF-16 offset before positioning `QTextCursor`.

Replace and Replace All operate through `QTextDocument.find`/`QTextCursor` edits. Replace mutates one current/next match; Replace All walks the document from each post-replacement cursor and groups the operation in one edit block. Neither path rebuilds the whole source document with `setPlainText()`.


## 0.0.9 packaging boundary

Texdillo Pad owns application source, runtime requirements, identity, documentation and assets. AppImage, Windows, PyInstaller and other distribution mechanics are administered centrally. Runtime code must not depend on a `packaging/` directory. Documentation lookup is packaging-independent, and Suite routing is checked against the canonical runtime-supported extension set.


## 0.1.0 interface completeness

The native application menu and Ribbon share the same QAction-backed commands. AppMenu Only hides only the Ribbon; the native File / Edit / Build / Insert / View / Help menu remains active. Build now owns an exclusive TeX Engine submenu for `pdflatex`, `xelatex` and `lualatex`. A single `set_engine()` path synchronises the persisted engine preference, menu check state and Ribbon combo box, and compilation reads that canonical preference rather than depending on Ribbon visibility.

Keyboard-shortcut documentation is generated from the live QAction registry. Menu construction assigns each shared action its canonical File/Edit/Build/Insert/View/Help group; `shortcut_rows()` discovers actions with non-empty shortcuts and produces a stable grouped list. There is no second manual shortcut catalogue to drift from the actual QAction definitions.

The Ribbon remains the accepted 0.0.6 design: five tabs, one horizontal command row per group, as-needed horizontal overflow, wheel forwarding, and touch panning with drag-threshold protection so taps continue to reach buttons. 0.1.0 introduced initial regression coverage around these contracts without redesigning them.

## 0.1.1 QA closure boundary

0.1.1 changes the validation boundary rather than the product architecture. Behavioural tests now exercise the actual Save, QTextCursor, QAction, combo-box, preference, compiler-finalisation and Ribbon-scroll paths that were previously protected mainly by pure helpers or source contracts. `qa/canonical_validate.py` requires the runtime PyQt6/QtPdf stack and rejects skipped tests for canonical release acceptance. Live touchscreen and desktop-integration evidence remain explicitly manual.
