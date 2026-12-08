<p align="center">
  <a href="https://github.com/brunonlinespace/texdillopad">
    <img
      src="texdillopad/assets/icons/texdillopad.png"
      alt="Texdillo Pad"
      width="256"
    >
  </a>
</p>

# Texdillo Pad

**Friendly. Fast. Focused.**

Texdillo Pad is a focused **LaTeX and BibTeX editor** built with Python and PyQt6. It combines source-oriented editing with an integrated PDF print view, host TeX compilation, a searchable LaTeX/BibTeX Command Library, and the familiar Ribbon-driven interface used across the Pad family.

Current release: **0.1.1**

Repository: <https://github.com/brunonlinespace/texdillopad>

> [!IMPORTANT]
> **Texdillo Pad is still early-stage software and has not yet been extensively tested.**
>
> Version 0.1.1 includes automated source checks and unit tests, plus bundled off-screen Qt interface regression tests. **Live GUI, touchscreen, desktop-integration and centrally produced package validation still require testing on the target system.** Texdillo Pad has not yet been exercised broadly across the full range of real-world LaTeX classes, packages, bibliography setups, TeX distributions, document sizes, desktop environments or operating-system configurations. Expect rough edges and compatibility gaps. Keep backups of important documents and, for now, treat Texdillo Pad as a developing editor rather than a proven production LaTeX environment.

## What Texdillo Pad is

Texdillo Pad is intended to sit between a plain source editor and a full LaTeX IDE.

It edits ordinary `.tex`, `.sty`, `.cls` and `.bib` files directly and does not introduce a private document format. For `.tex` documents, Texdillo Pad can compile the current source using a TeX engine installed on the host system and display the generated PDF beside the source editor.

The default workspace is dual-sided:

```text
Source editor  |  Print view
```

The workspace can also be switched to **Source Only** or **Print View Only**.

Texdillo Pad deliberately relies on the user's existing TeX toolchain. It does **not** bundle TeX Live, MiKTeX, MacTeX, LaTeX packages, Biber or BibTeX.

## Highlights

- Dedicated editing for `.tex`, `.sty`, `.cls` and `.bib` source files.
- Integrated **Source + Print View** workspace with a resizable split.
- Live PDF preview using Qt's `QPdfDocument` and `QPdfView`.
- Host compilation through **pdfLaTeX**, **XeLaTeX** or **LuaLaTeX**.
- Quick single-pass Compile and a fuller multi-pass build workflow.
- Automatic **Biber** or **BibTeX** stage during Full Build when the generated control files require one and the corresponding host tool is available.
- LaTeX/BibTeX syntax highlighting and line numbers.
- Find, Replace, Replace All, Go To Line, Toggle Comment and Duplicate Line / Selection.
- Direct insertion helpers for sections, emphasis, maths, lists, figures, tables, citations, references and labels.
- Searchable **Command Library** with **55 built-in entries** across document setup, structure, text, maths, lists, floats/tables, references/links, layout and BibTeX.
- Persistent Library **Favourites** and user-defined custom commands/snippets.
- Custom snippets can use `[[selection]]` and `[[cursor]]` markers.
- Portable `.texdillopadcommands` Library import/export.
- Command Library placement as **Left Sidebar**, **Right Sidebar**, or **Floating Only**.
- Optional **Document Outline** for LaTeX section navigation.
- Compiler diagnostics with bounded captured output.
- PDF Fit Width, Fit Page, 100%, zoom controls, continuous-page view and printing.
- Export of the latest successfully compiled PDF.
- **122 packaged command icons**: 61 light-theme variants and 61 dark-theme variants.
- **Single-row tabbed Ribbon** with horizontal overflow scrolling, mouse-wheel forwarding and touch panning.
- Persistent **AppMenu Only** mode hides the Ribbon completely while retaining the native application menu.
- Native application menu retained for desktop/global-menu integration, including KDE Plasma.
- Multi-window preference persistence now merges changed fields safely instead of rewriting stale full-window snapshots.
- Command Library imports are transactional at the 200-command limit and report duplicates/conflicts truthfully.
- Saving a previously-backed file that disappeared from disk now requires an explicit **Save Version As… / Recreate Original / Cancel** decision.
- Pad-family About dialog, title-bar conventions and application identity.

## Interface

Texdillo Pad provides both a native application menu and a Ribbon built from the same shared actions. The Ribbon keeps its File/Home/Insert/View/Help tabs, but each tab now presents one horizontal command row; when commands exceed the available width, the page scrolls horizontally.

Use **View → Toolbar → Ribbon Toolbar / AppMenu Only** to choose the command surface. **AppMenu Only** hides the Ribbon completely and leaves the native menu available, including KDE Plasma global-menu export. The selection is remembered between launches.

The application menu is:

**File · Edit · Build · Insert · View · Help**

The Ribbon uses:

**File · Home · Insert · View · Help**

### File

The file workflow includes:

- New
- Open…
- New Window
- Save
- Save As…
- Rename…
- Open Containing Folder
- Export Compiled PDF…
- Print…
- Save and Exit
- Exit

### Edit

Editing commands include:

- Undo / Redo
- Cut / Copy / Paste
- Select All
- Find
- Replace…
- Go To Line…
- Duplicate Line / Selection
- Toggle Comment

### Build

The native **Build → TeX Engine** submenu provides **pdfLaTeX**, **XeLaTeX** and **LuaLaTeX** choices. It is synchronised with the Ribbon engine selector, so compiler selection remains available in AppMenu Only mode.


- **Compile** — one LaTeX pass
- **Full Build** — LaTeX pass 1, optional Biber/BibTeX, then LaTeX passes 2 and 3
- **Stop Compile**
- **Live Preview**
- **Diagnostics**

### Insert

Texdillo Pad provides direct insertion commands for common LaTeX structures, including:

- Section / Subsection / Subsubsection
- Label / Reference / Citation
- Bold / Emphasis
- Inline Math / Display Math / Fraction
- Itemized List / Numbered List
- Figure / Table
- Command Library
- Custom Command creation
- Command import/export

### View

View controls include:

- Source Only
- Source + Print View
- Print View Only
- Line Numbers
- Word Wrap
- Continuous Pages
- Fit Width / Fit Page
- Zoom controls
- Document Outline
- Editing Field Theme
- Command Library placement

## Source and print view

The integrated PDF pane is intended to make ordinary LaTeX editing feel immediate without replacing the TeX toolchain itself.

Live Preview is debounced rather than launching a compiler for every keystroke. Only one compilation process is allowed to run at a time; edits made while a build is active can queue a replacement preview instead of starting parallel compilers.

A failed compilation leaves the last valid PDF visible rather than discarding it.

Preview PDFs are built inside a private per-window temporary directory and are removed with the temporary build tree when the window closes.

## TeX engines and compilation

Texdillo Pad looks for these executables on the host `PATH`:

- `pdflatex`
- `xelatex`
- `lualatex`

The selected engine is launched with:

```text
-interaction=nonstopmode
-file-line-error
-halt-on-error
-no-shell-escape
```

The explicit `-no-shell-escape` policy is intentional.

**Compile (`F5`)** performs a single LaTeX pass and is also the basis of Live Preview.

**Full Build (`Ctrl+F5`)** performs:

1. LaTeX pass 1;
2. Biber when a `.bcf` is produced and `biber` is available, otherwise BibTeX when the generated `.aux` requests bibliography data and `bibtex` is available;
3. LaTeX pass 2;
4. LaTeX pass 3.

Texdillo Pad does not attempt to install missing engines, bibliography tools or LaTeX packages.

## Command Library

The Command Library is a reusable LaTeX/BibTeX insertion surface rather than a code generator or validator.

Built-in entries are grouped into:

- Document
- Structure
- Text
- Math
- Lists
- Floats & Tables
- References & Links
- Layout
- BibTeX

The current built-in catalogue contains **55 entries**.

Users can add custom snippets with a name, category, description, source scope and insertion template. Two special markers are supported:

```text
[[selection]]
[[cursor]]
```

`[[selection]]` is replaced with the editor's current selection. `[[cursor]]` marks the final caret position after insertion.

Custom Library data and favourites are stored in Texdillo Pad's preferences. Collections can also be exported and imported as `.texdillopadcommands` files.

## PDF view and printing

Texdillo Pad uses Qt PDF components for its integrated print view.

Available controls include:

- Continuous or single-page presentation
- Fit Width
- Fit Page
- 100% / zoom controls
- Page navigation
- PDF printing through Qt PrintSupport
- Export of the most recent successfully compiled PDF

Generated preview PDFs are limited to **512 MiB**.

## File handling

Texdillo Pad accepts source files up to **25 MiB** with these extensions:

```text
.tex
.sty
.cls
.bib
```

Only `.tex` documents compile directly.

Source documents remain ordinary files on disk. Texdillo Pad's editing and preview architecture does not embed them into a project database or proprietary workspace format.

## Keyboard shortcuts

Common shortcuts include:

| Action | Shortcut |
| --- | --- |
| New | `Ctrl+N` |
| Open | `Ctrl+O` |
| Save | `Ctrl+S` |
| Save As | `Ctrl+Shift+S` |
| New Window | `Ctrl+Shift+N` |
| Print | `Ctrl+P` |
| Find | `Ctrl+F` |
| Replace | `Ctrl+H` |
| Replace All | `Ctrl+Shift+H` |
| Go To Line | `Ctrl+G` |
| Duplicate Line / Selection | `Ctrl+D` |
| Toggle Comment | `Ctrl+/` |
| Section | `Ctrl+1` |
| Subsection | `Ctrl+2` |
| Subsubsection | `Ctrl+3` |
| Bold | `Ctrl+B` |
| Emphasis | `Ctrl+I` |
| Inline Math | `Ctrl+M` |
| Display Math | `Ctrl+Shift+M` |
| Compile | `F5` |
| Full Build | `Ctrl+F5` |
| Stop Compile | `Shift+F5` |
| Command Library | `Ctrl+Alt+L` |
| Diagnostics | `Ctrl+`` |
| Documentation | `F1` |
| Exit | `Ctrl+Q` |

The in-application **Help → Keyboard Shortcuts** dialog is generated from the live shortcut-bearing application actions, so it is the authoritative current set rather than a separately maintained table.

## Running from source

Texdillo Pad requires **Python 3** and **PyQt6 6.8 or later, below PyQt6 6.12**. The upper bound preserves the Qt PDF modules required by the integrated print view.

The source layout is:

```text
README.md
main.py
suite-pythoine-component.json
texdillopad/
```

From the extracted source root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r texdillopad/requirements.txt
python3 main.py
```

Useful launch forms include:

```bash
python3 main.py --version
python3 main.py document.tex
python3 main.py references.bib
```

A TeX distribution is optional for source editing but required for compilation and PDF preview generation.

For example, Texdillo Pad can use a host installation that provides one or more of:

```text
pdflatex
xelatex
lualatex
biber
bibtex
```

## Packaging policy

Platform packaging is administered centrally and is **not included in the Texdillo Pad source tree**. Texdillo Pad owns the application source, runtime requirements, identity metadata and assets; the central packaging system owns AppImage, Windows, PyInstaller and other distribution mechanics.

The source runtime requirement remains:

```text
PyQt6>=6.8,<6.12
```

That constraint retains the Qt PDF modules required by the integrated print view. TeX engines, bibliography tools and LaTeX packages remain external host dependencies.

## Validation

The source tree includes a release/static QA entrypoint:

```bash
bash texdillopad/qa/static-qa.sh
```

Canonical 0.1.1 release validation on a Qt-capable host is:

```bash
QT_QPA_PLATFORM=offscreen python3 texdillopad/qa/canonical_validate.py
```

It checks application/version identity, the source layout, core UI contracts, TeX-engine safety flags, supported file types, command-icon completeness, Suite Pythoine routing, packaging decoupling, source-manifest integrity, generated-file cleanliness, Python syntax and the included unit tests. Version 0.1.1 strengthens those behavioural tests and adds a canonical release validator. Canonical 0.1.1 acceptance requires a usable `PyQt6>=6.8,<6.12` runtime, Qt PDF/PrintSupport availability, and **zero skipped Qt tests**. A minimal host may still run the source/static gate, but that partial run is not canonical release-acceptance evidence.

These checks are useful regression guards, but they are **not a substitute for broad real-world LaTeX testing**.

## 0.1.1 QA-closure milestone

`0.1.1` is a test-effectiveness corrective release built directly from 0.1.0. It does not add product features. It strengthens behavioural coverage for the previously implemented missing-file recovery, Replace/Replace All, UTF-16 editor integration, insertion caret positions, compiler finalisation, documentation lookup, TeX-engine/AppMenu synchronisation, shortcut completeness, Ribbon overflow/wheel forwarding and touch-pan policy. The final audit-closure record now distinguishes implementation closure from regression-test closure. Texdillo Pad remains experimental; QA closure does not mean broad production validation.

## Testing status and known maturity

Texdillo Pad 0.1.1 should be considered **young, experimental software**.

The project has automated checks for important source and runtime contracts, but the editor has **not yet been extensively tested in day-to-day LaTeX use**. In particular, broad coverage is still limited for areas such as:

- large or long-lived LaTeX projects;
- unusual document classes and package combinations;
- complex multi-file document trees;
- bibliography configurations beyond common Biber/BibTeX flows;
- uncommon TeX-engine or distribution setups;
- very large generated PDFs;
- edge cases in compiler diagnostics;
- long editing sessions and repeated live-preview rebuilds;
- desktop environments and operating systems beyond the currently exercised development setups and centrally validated package targets.

There may be compiler, preview, file-handling or UI edge cases that have not yet been discovered.

If you use Texdillo Pad for important work, keep the source under version control or maintain independent backups, and verify the generated output with the TeX tools you already trust.

Bug reports and reproducible examples are particularly useful while the application matures.

## Configuration

On Linux, Texdillo Pad stores preferences at:

```text
~/.config/brunonlinespace/texdillopad/texdillopad.json
```

On first use after the rebrand, if that new configuration file does not yet exist, Texdillo Pad can read the previous Texypad preference file as a compatibility fallback. Subsequent saves are written under the new Texdillo Pad identity.

On Windows, the source code uses:

```text
%APPDATA%\brunonlinespace\TexdilloPad\texdillopad.json
```

Preferences include the selected view mode and TeX engine, Live Preview settings, line numbers, word wrap, PDF-view options, splitter position, Document Outline/Diagnostics visibility, editing-field theme, Command Library placement, favourites and custom commands.

Edited LaTeX/BibTeX documents remain external files and are not stored inside the preferences file.

## Scope

Texdillo Pad is a **focused LaTeX/BibTeX source editor with an integrated compiled-PDF view**.

It is not intended to replace the TeX distribution itself. It does not install TeX engines or LaTeX packages, provide a package manager, bundle a complete TeX environment, or turn LaTeX documents into a private workspace format.

More advanced IDE-style features should not be assumed unless they are explicitly implemented and documented in the source.

## License

Texdillo Pad is licensed under the **GNU General Public License v3.0 or later**.

See `texdillopad/LICENSE` for the complete license text.

## Links

- Texdillo Pad: <https://github.com/brunonlinespace/texdillopad>
- Issues: <https://github.com/brunonlinespace/texdillopad/issues>
- GitHub profile: <https://github.com/brunonlinespace/>

Copyright © 2026 Bruno Machado.
