# Texdillo Pad 0.3.6

Texdillo Pad is a Pad-family LaTeX editor built from the design direction established by Ricopad, Sheepy Pad and Portapad.

## Core design

- **Ricopad-style Ribbon**: File, Home, Insert, View and Help tabs; 52×52 command surfaces with 32×32 icon area; native/global menu retained where supported, local AppMenu shown only in AppMenu Only mode; Pad-family title and dialog naming (`Document — Texdillo Pad`, `About — Texdillo Pad`).
- **Sheepy-style source behaviour**: line-numbered `QPlainTextEdit`, syntax highlighting, indentation, Ctrl+/ comments, Ctrl+D duplication, Go To Line, asynchronous external-process compilation and stop control.
- **Portapad-style print view**: `QPdfDocument` + `QPdfView`, continuous/single-page modes, Fit Width/Fit Page/100%, Ctrl+wheel zoom, page navigation and page-by-page rendering to `QPrinter`.
- **Optional dual-sided workspace**: Source Only, Source + Print View, or Print View Only. Split mode is the default.
- **Live preview**: editing is debounced (850 ms by default), only one TeX process may run at once, newer edits queue one replacement build, and live compilation pauses when the print pane is hidden.
- **Command Library**: searchable built-in LaTeX/BibTeX catalogue, favourites, left/right/floating layouts, custom insertion snippets, and portable import/export collections. Custom snippets can use `[[selection]]` and `[[cursor]]` markers.

## Supported sources

Texdillo Pad edits `.tex`, `.sty`, `.cls` and `.bib`. Only `.tex` documents compile directly.

## TeX engines

Texdillo Pad detects host executables on `PATH` (and refreshed Windows PATH/default installation locations) and supports:

- `pdflatex`
- `xelatex`
- `lualatex`

Use **Runtime Dependencies…** in Home/Help Ribbon or Build/Help AppMenu to install, refresh and verify the host tools. See [CORRECTIVE_0.3.6.md](docs/CORRECTIVE_0.3.6.md).

Compilation deliberately passes `-no-shell-escape`, `-interaction=nonstopmode`, `-file-line-error` and `-halt-on-error`. Texdillo Pad does **not** bundle a TeX distribution.

**Compile (F5)** performs one fast pass and is used by Live Preview. **Full Build (Ctrl+F5)** performs the first LaTeX pass, runs the required Biber or BibTeX stage when generated control files request it, then performs two more LaTeX passes. A missing required tool or failed bibliography stage fails Full Build and retains the previous valid PDF.

## Memory / resource behaviour

- Preview PDFs are generated in a per-window private temporary directory rather than beside the source file.
- The source pane keeps a single Qt text document and the preview keeps a resident `QPdfView` with independently validated and retired `QPdfDocument` instances.
- Live preview is debounced and never launches parallel compilers.
- Only the last three ordinary build generations are retained. Preview PDFs have independent protected storage; native documents and Print/Export leases retain their files until safe release. If shutdown cannot establish native release, private temporary files are retained rather than forcibly removed.
- A failed compile leaves the last valid PDF visible instead of discarding it.
- Source files are capped at 25 MiB and generated preview PDFs at 512 MiB.

## Source tree

The outer source tree keeps the public GitHub README alongside the portable launcher and Suite manifest:

```text
README.md
LICENSE
main.py
suite-pythoine-component.json
texdillo_pad/
```

All application implementation, assets, documentation and source QA live under `texdillo_pad/`. Platform packaging is administered centrally and is not shipped in this source tree.

## Current module structure

`app.py` is the application composition layer. Document and Library operations live in `document_controller.py` and `library_controller.py`; compact/full Library widgets are in `library_widgets.py`, Help presentation in `help_dialogs.py` and shared prompts in `dialog_helpers.py`. `compiler_log.py` maintains the existing bounded compiler log efficiently. The previously established PDF, Diagnostics, compile coordinator, command and persistence engines remain authoritative. See `docs/ARCHITECTURE.md` and `docs/FEATURE_MATRIX.md`.

## Running from source

Python 3.10 or later and PyQt6 `>=6.8,<6.12` are required.

```bash
python3 -m pip install -r texdillo_pad/requirements.txt
python3 main.py
```

A TeX distribution is optional for editing but required for compilation/preview.

## Release history (historical)

The following records describe their individual releases; subsequent corrective releases supersede earlier behaviour. Current functionality is documented above and in `docs/FEATURE_MATRIX.md`.

## 0.2.4 release

`0.2.4` removes Diagnostics completely. The Diagnostics QAction, F4 shortcut, bottom dock, compiler-output pane, preference, command icon and all Diagnostics-specific PDF/dock transition workarounds are gone. Compilation remains asynchronous; success/failure stays visible in the status bar and the last valid PDF remains loaded after a failed build. Library alphabetisation from 0.2.1 is retained.

## 0.2.3 release

`0.2.3` withdraws the speculative 0.2.1 PDF overlay rewrite and 0.2.2 global dock-animation change after Fedora Portable testing reproduced the same native `QPdfView` abort in both. The preview returns to the 0.2.0 stacked placeholder/view lifecycle. Diagnostics visibility changes now temporarily detach the already-loaded `QPdfDocument` from `QPdfView`, perform the dock geometry change, wait for the central/viewport geometry to settle, then reattach the document and restore page, zoom and Continuous/Single Page mode. The 0.2.1 Library alphabetisation and Diagnostics `F4` changes remain.

## 0.2.2 release

`0.2.2` disables QMainWindow dock animations before the Diagnostics and Document Outline docks are created. Hiding/showing Diagnostics now snaps the central workspace to its new geometry in one layout step instead of animating through repeated QPdfView/QAbstractScrollArea resizes. The 0.2.1 resident-QPdfView lifecycle correction remains in place. No Diagnostics content, PDF engine, compile workflow, Library behaviour, or dock placement is otherwise changed.

## 0.2.1 release

`0.2.1` alphabetises all user-visible Command Library catalogues and command rows case-insensitively, changes Diagnostics to `F4`, and corrects the Qt PDF visibility lifecycle implicated by the Fedora Portable crash trace. QPdfView is no longer switched in/out through a stacked widget when PDF status changes; it remains resident while only the native placeholder is toggled. The command engine, Library placement system, compiler and printing pipeline remain otherwise unchanged.

## 0.2.0 release

`0.2.0` moves the GPLv3-or-later `LICENSE` from the Python package to the source root and ports the established JSTS/Timblee/Sheepy Library presentation model. The embedded Left/Right Library is now a compact insertion surface with catalogue dropdown, local × close, search, one alternating-row catalogue, details, Insert and Favourite controls only. The floating Library remains the full tabbed management surface with Add/Edit/Remove Custom and Import/Export. `Ctrl+L` follows the saved placement; sidebar × and `Ctrl+L` hide/show Left/Right transiently without rewriting placement. Favourites opens only when the current LaTeX/BibTeX context has a visible favourite, otherwise All is selected. Sidebar width is remembered and bounded to 220–800 px. Texdillo's command metadata, custom-command validation, transactional import/export and stable custom IDs remain unchanged.

## 0.1.9 release

`0.1.9` separates the Suite/component identity from the Python import package and stable runtime identity. The component/application ID is now `texdillo-pad`; the Python package directory and import namespace are now `texdillo_pad`. The executable name, Linux desktop file/desktop ID, configuration paths, command-collection format and existing user-data locations remain `texdillopad` for compatibility. Frozen package-preserving resource resolution now uses `_MEIPASS/texdillo_pad/`.

## 0.1.8 release

`0.1.8` is a focused correctness/UI parity release. F1 resolves the public source-root README rather than the internal developer README; About uses `Configuration` and folds the publisher link into `Bruno Machado (brunonlinespace)`; an empty Favourites set opens the Command Library on All; Keyboard Shortcuts ports Nuxpad 2.4.0's live menu-derived searchable/fuzzy dialog while retaining native Qt styling; repository identity moves to `https://github.com/pythoine/texdillo-pad`. The AppImage startup path also removes the hidden `QToolButton.render()` palette probe in favour of the native palette directly, avoiding a frozen/Wayland QtWidgets startup-render path.

## 0.1.7 release

`0.1.7` corrects Portable/frozen application-resource resolution. Runtime assets now resolve from the actual `texdillopad` package directory first, support package-preserving `_MEIPASS/texdillopad/` frozen layouts, and retain flattened `_MEIPASS/` only as a compatibility fallback. The application logo and all 68 light + 68 dark command icons share this package-relative contract. No AppImage-specific path is introduced.

## 0.1.6 release

`0.1.6` reorganises the native AppMenu without changing its six top-level menus or any command behaviour. File/Edit/Build gain logical separators; Insert is grouped into Structure, Text & Math, Lists, Objects, References and Command Library submenus; View is grouped into Document View, Editor, Print View, Command Library and Toolbar; Help is separated into local help, support links and About.

The redundant direct `View → Command Library Position…` menu entry is removed because the existing `View → Command Library` submenu already exposes Left Sidebar, Right Sidebar and Floating Only. The Ribbon retains its Command Library Position action unchanged. Actions, shortcuts, icons, check states and persistence remain shared with the existing implementation.

The root public README remains locked and changes only its authorised release-version occurrence.

## 0.1.5 release

`0.1.5` is an icon-family corrective built directly from 0.1.4. It replaces the former 61-key command artwork with 68 action-specific monochrome glyphs in both light-UI and dark-UI families (136 packaged command PNGs total). Previously reused mappings such as New/New Window, Save/Save & Exit, Replace/Replace All, Ribbon Toolbar/Source View and AppMenu Only/Source View now have distinct assets.

The light family uses dark-charcoal glyphs on transparent backgrounds; the dark family uses silver/off-white glyphs on transparent backgrounds. All runtime command icons remain 64×64 RGBA assets displayed through the existing 32×32 Ribbon/menu icon path. The application logo, Ribbon geometry, themes, actions, shortcuts, editor, compiler, PDF view and packaging boundary are unchanged.

The root public README remains locked and changes only its authorised release-version occurrence.


## License

GPLv3-or-later. Copyright © 2026 Bruno Machado.

## 0.2.5 release

Detached Diagnostics (F4), request-aware compile state, protected last-good PDFs, stale output confirmation and manual build queue. See `docs/CORRECTIVE_0.2.5.md`. Native acceptance pending.

## 0.2.6 release

Resident PDF view, empty attachment for clearing, application-owned native retirement, independent preview storage and output leases. See `docs/CORRECTIVE_0.2.6.md`. Native acceptance pending.

## 0.2.7 release

Independent Diagnostics window, required bibliography-tool failure handling, language-aware insert actions, live System editor appearance, cached character count and blank-line commenting. See `docs/CORRECTIVE_0.2.7.md`. Native acceptance pending.

## 0.2.8 release

Original Diagnostics console appearance, interprocess preference locking, symlink-preserving saves, custom command validation/categories and plain-text rendering. See `docs/CORRECTIVE_0.2.8.md`. Native acceptance pending.

## 0.2.9 release

Architectural extraction, redundant-state removal, bounded log optimisation and current documentation reconciliation. Native acceptance remains pending. See `docs/CORRECTIVE_0.2.9.md`.

## 0.3.0 release — WP01

Verified source snapshots and post-save identity, encoding-faithful compiler snapshots, and atomic PDF export. Native acceptance pending. See `docs/CORRECTIVE_0.3.0.md`.

## 0.3.1 release — WP02

Bounded reachable AUX inspection and final-pass reference warning assessment; WP01 and PDF/Diagnostics lifecycle frozen. See `docs/CORRECTIVE_0.3.1.md`. Native acceptance pending.

WP03: bounded template insertion, strict collection validation and Unicode, preserved invalid keyed records, explicit recovery and fresh committed export snapshots. See `docs/CORRECTIVE_0.3.2.md`. Native validation remains outstanding.

## 0.3.3 embedded Diagnostics candidate

F4 toggles a resizable bottom pane within the permanent workspace layout. The original console appearance and log handling remain; no PDF lifecycle hooks or new preferences. See `docs/CORRECTIVE_0.3.3.md`. Native acceptance pending.

## 0.3.4 compact Diagnostics

Console above one compact footer: Diagnostics, build status, Copy Log and Close. Full document and build-source paths are safely escaped in tooltips. Four-pixel margins/spacing; initial requested pane height 150px (subject to splitter constraints), existing session resize memory and non-opaque dragging unchanged. Native visual acceptance remains pending. See `docs/CORRECTIVE_0.3.4.md`.

## 0.3.5 detachable Diagnostics

Embedded is the default, initially hidden. Detach and Attach switch between a permanent splitter child and a lazily created independent window, using the same build record and F4 QAction. Closing hides the current presentation; reopening retains session presentation, embedded height and detached geometry. Both surfaces use the original palette and compact footer. No saved preference, PDF lifecycle or compiler change. Native stacking, shortcut delivery and stress acceptance pending.
