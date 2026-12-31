# Texdillo Pad architecture — 0.3.6

## Current responsibilities (0.3.6)

`app.py` composes the main window, shared QActions, Ribbon/AppMenu, editor, preview, Diagnostics and application lifecycle. Existing window methods delegate to stateless controller functions receiving the originating window explicitly; the window retains the existing document, Library and preference state. No new state stores or mixins are introduced.

| Module | Responsibility |
| --- | --- |
| `document_controller.py` | Document open/new/save/Save As/rename, missing-file recovery and confirmation; invokes existing window transition hooks. |
| `library_controller.py` | Command lookup, insertion, favourites, custom commands, import/export and Library refresh. |
| `library_widgets.py` | Compact/full Library and custom-command widgets. |
| `help_dialogs.py` | Documentation routing, About, live shortcut inventory and search. |
| `dialog_helpers.py` | Shared plain-text messages and confirmation dialogs. |
| `host_dependencies.py`, `dependency_dialog.py` | Side-effect-free host executable/installer-plan discovery; explicitly approved native installation and asynchronous minimal tool verification. |
| `compiler_log.py` | Running-length, 256,000-character bounded log with the existing truncation notice. |
| `compile_coordinator.py`, `compiler.py`, `bibliography.py` | Request ownership and scheduling, process pipeline and bibliography requirements. |
| `pdf_preview.py`, `build_cleanup.py` | Resident PDF view, candidate/retirement lifecycle and protected preview storage/leases. |
| `diagnostics.py`, `code_editor.py` | Embedded console and editor presentation; shared original themes. |
| `preferences.py`, `preference_lock.py`, `file_io.py` | Preference transactions and source-file persistence. |
| `output_io.py` | Atomic PDF export with confirmed destination identity and caller-owned preview lease. |
| `latex_commands.py`, `command_io.py`, `utf16_positions.py`, `runtime_paths.py` | Command data and templates, collection I/O, Unicode positions, runtime resources. |

The canonical launcher is `from texdillo_pad.app import main as application_main`. Python source minimum is 3.10; the PyQt6 requirement remains `>=6.8,<6.12`. See [FEATURE_MATRIX.md](FEATURE_MATRIX.md) for current functionality and [QA.md](QA.md) for evidence requirements. The following donor and numbered release sections describe historical development; later corrections supersede earlier implementation descriptions.

## Donor mapping

### Ricopad 0.4.1

Texdillo Pad adopts the tabbed Ribbon plus persistent AppMenu Only interaction model, five-tab File / Home / Insert / View / Help information architecture, compact hidden action menus, Pad-family title/dialog convention, status-bar layout concept and the source-root publication contract.

### Sheepy Pad 0.2.0-r1

Texdillo Pad adopts the source-editor approach (plain source, line-number gutter, source highlighting, current-line feedback, indentation, comment toggle, line duplication and Go To Line) and the use of Qt `QProcess` for an external toolchain rather than embedding a compiler.

### Portapad 0.0.2-r2

Texdillo Pad's preview is deliberately a PDF document/view pair using Qt PDF. The print path renders each PDF page to the selected printer at bounded raster dimensions, following Portapad's print strategy.

Diagnostics is restored as a modeless detached text-only dialog in 0.2.5. Candidate PDFs are validated before replacing the active document; no Diagnostics-specific PDF layout or visibility hooks exist. 0.2.6 retains the view and removes stack-driven visibility changes, uses an empty document for detachment and keeps retired native documents application-owned until Null. The broader native preview lifecycle risk remains open pending desktop validation. 0.2.7 makes Diagnostics a parentless normal window with explicit editor-owned teardown; no PDF lifecycle changes.

## Command Library

The exp2 Command Library adapts Timblee Pad's searchable/favourites/custom-library model to LaTeX rather than copying HTML-tag semantics directly. Built-ins are immutable metadata; user snippets are stored in preferences and may be exported as versioned `.texdillopadcommands` JSON collections. `[[selection]]` and `[[cursor]]` are editor-side insertion markers only and never reach the TeX source.

The Library is outside the source/print splitter in a second horizontal workspace splitter. It can therefore be placed on the left or right, or disabled as a sidebar while remaining available in a modeless floating dialog, without changing the user's source/PDF proportions. From 0.2.0, the embedded sidebar follows the converged JSTS/Timblee/Sheepy Library UX: compact catalogue dropdown plus local ×, search, one list, details and Insert/Favourite controls; custom management and import/export remain exclusively in the full tabbed floating Library. The sidebar × and Ctrl+L are transient visibility controls that preserve saved Left/Right placement, and sidebar width is remembered within a 220–800 px bound.

## Live compile state machine

1. Text edits increment the source revision and schedule eligible live builds.
2. Manual and live requests are coalesced separately, with manual Full Build highest priority.
3. The coordinator owns document/context/revision and request IDs across the full pipeline.
4. Successful output is staged outside build pruning and validated in an unattached candidate PDF document.
5. Only an applicable ready candidate replaces the active PDF; failures keep the last-good PDF for that document.
6. On close, pending requests are retired and the compiler stopped. Preview storage is independent; native and output leases protect files until release. If the application exits before native release, unresolved private temporary files are retained rather than forcibly removed.

## Snapshot compilation

Unsaved editor contents are written only to Texdillo Pad's private temporary build tree. The TeX process uses the actual document directory as its working directory so ordinary relative `\\input`, images and bibliography paths can continue to resolve. The user's `.tex` file is not rewritten merely to refresh preview. The immutable request carries encoding, BOM and newline convention; the shared serializer generates the same bytes as a normal save, verifies the payload hash and rejects unrepresentable text. Source opening captures bytes and descriptor/path identity in a single bounded verified snapshot, and source saves verify the committed content before the editor becomes clean. PDF export stages and synchronises a complete sibling file before rechecking the confirmed destination and atomically replacing it. These checks mitigate ordinary concurrent changes, not hostile filesystem races.

## Security boundary

LaTeX is a programmable document format and compiling untrusted TeX is not equivalent to passively viewing text. Texdillo Pad disables shell escape at the engine command line. This removes the normal `\\write18` shell-execution path, but users should still treat unknown TeX sources as active input to a complex native toolchain.


The application command-icon family is a packaged static asset set. Each shared QAction carries an icon key. Texdillo Pad chooses `assets/icons/commands/light/` for light application palettes and `assets/icons/commands/dark/` for dark palettes, then applies the same icon to Ribbon and menu surfaces. From 0.1.5, all 68 icon-bearing actions have distinct transparent-background monochrome glyphs: dark charcoal for light UI and silver/off-white for dark UI. The application logo remains separate from the command family.


## Qt PDF build dependency

The integrated print view requires `PyQt6.QtPdf` and `PyQt6.QtPdfWidgets`, so the source runtime requirement remains `PyQt6>=6.8,<6.12`. Platform packaging is administered centrally and is not part of this source tree; TeX engines and bibliography tools remain host runtime dependencies.


## Rebrand identity

Version 0.0.5 moves the application identity from Texypad to Texdillo Pad. From 0.1.9, the Suite/application component ID is `texdillo-pad` and the Python package/import namespace is `texdillo_pad`. The stable runtime identity remains `texdillopad`: the Linux desktop file is `texdillopad.desktop`, `desktop_id` is `texdillopad`, executable/configuration paths retain `texdillopad`, and existing command-collection/runtime identifiers remain compatible. No explicit AppStream ID is declared until an authoritative installed AppStream identity is evidenced and coordinated. The canonical repository is `https://github.com/pythoine/texdillo-pad/`; author/publisher and configuration ownership remain `brunonlinespace`. The application may read the former Texypad preference path only as a migration fallback when the Texdillo Pad configuration does not yet exist.


## 0.0.6 Ribbon surface

The Ribbon remains a tabbed `QTabWidget`, but each tab contains one horizontal row of command groups. `RibbonScrollArea` supplies horizontal overflow, mouse-wheel forwarding and touch panning rather than wrapping commands onto a second row. The persisted `toolbar_mode` preference selects either the normal Ribbon or `appmenu`, which hides the Ribbon while preserving the native application menu and desktop global-menu export.


## 0.0.7 shared preference and file-safety layer

`preferences.py` owns one process-shared `PreferenceStore` per canonical configuration path. Each window keeps a local baseline and writes only changed ordinary fields; custom commands and favourites are reconciled as baseline/current deltas against the latest persisted state under a process lock (from 0.2.8, also an OS-level interprocess lock). Writes remain atomic.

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

0.1.3 does not change the product architecture. The root `README.md` is restored to its intended role as an evergreen public-facing product document, using the original 0.0.5 structure and style as the authority while retaining current product truths. Release-history, audit-remediation, detailed validation and implementation-specific material remains under `texdillo_pad/docs/`. The exact 0.1.2 public README is archived as `PUBLIC_README_0.1.2_ARCHIVE.md`.


## 0.1.4 universal-standards boundary

Root `main.py` is the canonical Portable/freezer analysis entry and used the then-current `texdillopad.app.main` namespace (historical; the current import is `texdillo_pad.app.main`); `runpy` execution and alternate source-file analysis are not part of the supported launch contract. `python3 -S main.py --version` remains dependency-free and side-effect-free.

The Suite manifest distinguishes Linux desktop identity from any future AppStream identity: `desktop_id` is the actual desktop-entry basename `texdillopad`. The application source did not contain authoritative AppStream metadata, so 0.1.4 records explicit AppStream identity as pending coordinated adoption rather than inventing a reverse-DNS value. The application remains independent of factory QSS, factory iconsets and application-local packaging infrastructure.


## 0.1.5 command-icon boundary

0.1.5 changes command artwork and action-to-icon keys only. It replaces the previous 61-key family with 68 action-specific glyphs per theme and removes semantic reuse between unrelated commands. Runtime icon selection, palette detection, QAction sharing, Ribbon geometry and menu behaviour are unchanged.

## 0.1.6 AppMenu organisation boundary

The native AppMenu retains the six established top-level menus: File, Edit, Build, Insert, View and Help. 0.1.6 reorganises only the menu presentation using separators and semantic submenus. The underlying shared QActions remain authoritative, so Ribbon actions, shortcuts, icon mappings, checkable state and persistence are unchanged. Insert is divided into Structure, Text & Math, Lists, Objects, References and Command Library; View is divided into Document View, Editor, Print View, Command Library and Toolbar. The redundant direct View → Command Library Position action is intentionally omitted from the AppMenu while remaining available on the Ribbon.


## 0.1.9 component/package identity separation

The source package is `texdillo_pad/` and root `main.py` imports `texdillo_pad.app`. `APP_ID` is the Suite/component identity `texdillo-pad`; `PYTHON_PACKAGE` records `texdillo_pad`; `RUNTIME_ID` remains `texdillopad` for stable executable/configuration/installed-document paths. Frozen resource discovery therefore probes `_MEIPASS/texdillo_pad/` before the legacy flattened `_MEIPASS/` fallback. The old `texdillopad/` Python package directory is not shipped.

## 0.1.7 application-resource boundary

Runtime assets are package-relative rather than AppImage-relative. `runtime_paths._resource_root()` prefers the directory containing the imported Texdillo Pad package when it owns `assets/`; in frozen execution it also supports `_MEIPASS/texdillo_pad/` and retains `_MEIPASS/` only as a flattened compatibility fallback. The application logo and command-icon family are therefore resolved from one canonical package root in Portable and generic frozen builds. Central packaging remains responsible for staging the package data; Texdillo Pad does not encode AppImage, Windows or factory-specific paths.

0.2.8 keeps the independent Diagnostics window and applies the shared editor palette/highlighter. Preference updates acquire an OS lock on a stable sidecar before reading and merging, then replace JSON atomically with a unique temporary file. Source saves resolve valid symbolic links without changing the document path.

WP02 extends `bibliography.py` with bounded iterative AUX traversal. `build_warnings.py` assesses the final-pass log separately from the retained console tail. The compiler associates assessment with the request; the coordinator commits it only on successful candidate acceptance. Existing signals and preview ownership are unchanged.

WP03: bounded template insertion, strict collection validation and Unicode, preserved invalid keyed records, explicit recovery and fresh committed export snapshots. See `CORRECTIVE_0.3.2.md`. Native validation remains outstanding.

## 0.3.3 Diagnostics layout

A permanent vertical splitter contains the existing horizontal workspace splitter and a child `DiagnosticsPanel`. F4 and Close toggle only the pane allocation/visibility; the existing PDF view and document are never reparented or reloaded by these actions. Splitter dragging commits on release. Pane height is remembered within the window only; no new preference is introduced. The window retains the current record/theme routing and child lifetime.

## 0.3.4 compact Diagnostics

Console above one compact footer: Diagnostics, build status, Copy Log and Close. Full document and build-source paths are safely escaped in tooltips. Four-pixel margins/spacing; initial requested pane height 150px (subject to splitter constraints), existing session resize memory and non-opaque dragging unchanged. Native visual acceptance remains pending. See `CORRECTIVE_0.3.4.md`.

## 0.3.5 detachable Diagnostics

Embedded is the default, initially hidden. Detach and Attach switch between a permanent splitter child and a lazily created independent window, using the same build record and F4 QAction. Closing hides the current presentation; reopening retains session presentation, embedded height and detached geometry. Both surfaces use the original palette and compact footer. No saved preference, PDF lifecycle or compiler change. Native stacking, shortcut delivery and stress acceptance pending.
