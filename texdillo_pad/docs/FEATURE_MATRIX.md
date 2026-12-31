# Texdillo Pad 0.3.6 — Current feature matrix

Current implementation inventory, not a claim of native validation. `EXP3_FEATURE_MATRIX.md` is a historical 0.2.1 record.

| Area | Current behaviour |
| --- | --- |
| Source editing | `.tex`, `.sty`, `.cls`, `.bib`; LaTeX/BibTeX syntax, line numbers, indentation, comments, Find/Replace, Unicode-aware position conversion, Dark/Light/System editor themes. |
| Compilation | `.tex` only; host `pdflatex`, `xelatex`, `lualatex`; F5 single pass, Ctrl+F5 Full Build, Shift+F5 Stop. Full Build requires Biber or BibTeX when control files request it; missing required tool is an explicit failure. Shell escape disabled. Compiler snapshots share the strict source-save encoding/BOM/newline serializer. |
| Live preview | Debounced single-pass builds when allowed; automatic builds wait for a selected engine to be present; manual requests retain priority, document/revision/context ownership rejects obsolete results. |
| PDF presentation | Resident QPdfView, independently validated candidate QPdfDocument, Source Only / Source + Print View / Print View Only, continuous/single page, zoom/navigation. Last-good PDF retained independently of ordinary three-generation build pruning; stale Print/Export confirmation. PDF export stages a complete sibling file and atomically replaces the confirmed regular-file destination; symbolic-link destinations are refused. |
| Diagnostics | F4; permanent resizable bottom pane, hidden initially; manual opening, compact single footer with build status and document/build paths in tooltips, original shared console colours and LaTeX highlighting, read-only bounded log and error summary. No PDF lifecycle or dock coupling. |
| Host dependencies | Runtime Dependencies dialog, missing-tool indicator and engine labels/icons, Windows MiKTeX/WinGet and Fedora/Debian-family native package-manager assistance, post-install discovery and minimal compile/version verification. |
| Ribbon/AppMenu | Five Ribbon tabs, 52px command buttons and 32px icon area, horizontal overflow, mutually exclusive local bar/Ribbon, native/global-menu integration where supported; 68 light + 68 dark command icons. Live shortcut inventory. |
| Command Library | Compact left/right sidebar and full floating Library, language filtering, alphabetical categories and rows, favourites, dynamic custom categories, transactional collection import/export, duplicate ID rejection, one cursor marker and repeatable selection markers; invalid legacy templates recoverable by editing. |
| Preferences | Shared in-process store, baseline/current merge and OS sidecar lock, atomic unique temporary writes. |
| Source saving | Verified bounded open snapshots bind bytes to identity; atomic saves verify committed bytes and preserve supported encoding/BOM/newlines/mode; valid symlink targets preserved; broken/circular links rejected, external-change safeguards. |
| Identity | Component `texdillo-pad`, package `texdillo_pad`, stable runtime and desktop ID `texdillopad`, repository `https://github.com/pythoine/texdillo-pad`. No invented AppStream ID. |
| Source root | `README.md`, `LICENSE`, `main.py`, `suite-pythoine-component.json`, `texdillo_pad/`; source-relative manifest; platform packaging administered centrally. |
| Runtime | Python 3.10+; PyQt6 `>=6.8,<6.12` with QtPdf, QtPdfWidgets and QtPrintSupport for integrated preview and output; host TeX tools. |

See [ARCHITECTURE.md](ARCHITECTURE.md) for ownership boundaries and [QA.md](QA.md) for static, native and packaged validation. Native Fedora PDF lifecycle, desktop stacking/theme, actual TeX toolchain and Windows/packaged acceptance remain outstanding until evidenced.

WP02: Full Build traverses bounded reachable AUX controls, preserves Biber precedence and reports recognised unresolved final-pass references or incomplete warning assessment without invalidating a usable PDF. See `CORRECTIVE_0.3.1.md` for limits.

WP03: bounded template insertion, strict collection validation and Unicode, preserved invalid keyed records, explicit recovery and fresh committed export snapshots. See `CORRECTIVE_0.3.2.md`. Native validation remains outstanding.

0.3.3 restores embedded Diagnostics using a vertical splitter. See `CORRECTIVE_0.3.3.md`.

## 0.3.4 compact Diagnostics

Console above one compact footer: Diagnostics, build status, Copy Log and Close. Full document and build-source paths are safely escaped in tooltips. Four-pixel margins/spacing; initial requested pane height 150px (subject to splitter constraints), existing session resize memory and non-opaque dragging unchanged. Native visual acceptance remains pending. See `CORRECTIVE_0.3.4.md`.

## 0.3.5 detachable Diagnostics

Embedded is the default, initially hidden. Detach and Attach switch between a permanent splitter child and a lazily created independent window, using the same build record and F4 QAction. Closing hides the current presentation; reopening retains session presentation, embedded height and detached geometry. Both surfaces use the original palette and compact footer. No saved preference, PDF lifecycle or compiler change. Native stacking, shortcut delivery and stress acceptance pending.
