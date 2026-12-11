# Texdillo Pad architecture — 0.1.8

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


The application command-icon family is a packaged static asset set. Each shared QAction carries an icon key. Texdillo Pad chooses `assets/icons/commands/light/` for light application palettes and `assets/icons/commands/dark/` for dark palettes, then applies the same icon to Ribbon and menu surfaces. From 0.1.5, all 68 icon-bearing actions have distinct transparent-background monochrome glyphs: dark charcoal for light UI and silver/off-white for dark UI. The application logo remains separate from the command family.


## Qt PDF build dependency

The integrated print view requires `PyQt6.QtPdf` and `PyQt6.QtPdfWidgets`, so the source runtime requirement remains `PyQt6>=6.8,<6.12`. Platform packaging is administered centrally and is not part of this source tree; TeX engines and bibliography tools remain host runtime dependencies.


## Rebrand identity

Version 0.0.5 moves the application identity from Texypad to Texdillo Pad. The canonical application/component ID is `texdillopad`; under the Pythoine Universal metadata contract the Linux `desktop_id` is also `texdillopad`, matching the basename of `texdillopad.desktop`. No explicit AppStream ID is declared until an authoritative installed AppStream identity is evidenced and coordinated. The canonical repository is `https://github.com/pythoine/texdillo-pad/`; author/publisher and configuration ownership remain `brunonlinespace`. The application may read the former Texypad preference path only as a migration fallback when the new configuration does not yet exist. New writes always use the Texdillo Pad configuration path. Command Library imports accept the former collection format for compatibility, while exports use the Texdillo Pad format.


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

## 0.1.2 QA closure boundary

0.1.1 changed the validation boundary rather than the product architecture; 0.1.2 carries that boundary forward unchanged while correcting repository identity. Behavioural tests now exercise the actual Save, QTextCursor, QAction, combo-box, preference, compiler-finalisation and Ribbon-scroll paths that were previously protected mainly by pure helpers or source contracts. `qa/canonical_validate.py` requires the runtime PyQt6/QtPdf stack and rejects skipped tests for canonical release acceptance. Live touchscreen and desktop-integration evidence remain explicitly manual.

## 0.1.3 public-documentation boundary

0.1.3 does not change the product architecture. The root `README.md` is restored to its intended role as an evergreen public-facing product document, using the original 0.0.5 structure and style as the authority while retaining current product truths. Release-history, audit-remediation, detailed validation and implementation-specific material remains under `texdillopad/docs/`. The exact 0.1.2 public README is archived as `PUBLIC_README_0.1.2_ARCHIVE.md`.


## 0.1.4 universal-standards boundary

Root `main.py` is the canonical Portable/freezer analysis entry and uses a deferred normal import of `texdillopad.app.main`; `runpy` execution and alternate source-file analysis are not part of the supported launch contract. `python3 -S main.py --version` remains dependency-free and side-effect-free.

The Suite manifest distinguishes Linux desktop identity from any future AppStream identity: `desktop_id` is the actual desktop-entry basename `texdillopad`. The application source did not contain authoritative AppStream metadata, so 0.1.4 records explicit AppStream identity as pending coordinated adoption rather than inventing a reverse-DNS value. The application remains independent of factory QSS, factory iconsets and application-local packaging infrastructure.


## 0.1.5 command-icon boundary

0.1.5 changes command artwork and action-to-icon keys only. It replaces the previous 61-key family with 68 action-specific glyphs per theme and removes semantic reuse between unrelated commands. Runtime icon selection, palette detection, QAction sharing, Ribbon geometry and menu behaviour are unchanged.

## 0.1.6 AppMenu organisation boundary

The native AppMenu retains the six established top-level menus: File, Edit, Build, Insert, View and Help. 0.1.6 reorganises only the menu presentation using separators and semantic submenus. The underlying shared QActions remain authoritative, so Ribbon actions, shortcuts, icon mappings, checkable state and persistence are unchanged. Insert is divided into Structure, Text & Math, Lists, Objects, References and Command Library; View is divided into Document View, Editor, Print View, Command Library and Toolbar. The redundant direct View → Command Library Position action is intentionally omitted from the AppMenu while remaining available on the Ribbon.


## 0.1.7 application-resource boundary

Runtime assets are package-relative rather than AppImage-relative. `runtime_paths._resource_root()` prefers the directory containing the imported Texdillo Pad package when it owns `assets/`; in frozen execution it also supports `_MEIPASS/texdillopad/` and retains `_MEIPASS/` only as a flattened compatibility fallback. The application logo and command-icon family are therefore resolved from one canonical package root in Portable and generic frozen builds. Central packaging remains responsible for staging the package data; Texdillo Pad does not encode AppImage, Windows or factory-specific paths.
