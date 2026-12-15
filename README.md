<p align="center">
  <a href="https://github.com/pythoine/texdillo-pad">
    <img
      src="texdillo_pad/assets/icons/texdillopad.png"
      alt="Texdillo Pad"
      width="256"
    >
  </a>
</p>

# Texdillo Pad

**Friendly. Fast. Focused.**

Texdillo Pad is a focused **LaTeX and BibTeX editor** built with Python and PyQt6. It combines source-oriented editing with an integrated PDF print view, host TeX compilation, a searchable LaTeX/BibTeX Command Library, and the familiar Ribbon-driven interface used across the Pad family.

Current release: **0.3.5**

Repository: <https://github.com/pythoine/texdillo-pad>

## What Texdillo Pad is

Texdillo Pad is intended to sit between a plain source editor and a full LaTeX IDE.

It edits ordinary `.tex`, `.sty`, `.cls` and `.bib` files directly and does not introduce a private document format. For `.tex` documents, Texdillo Pad can compile the current source using a TeX engine installed on the host system and display the generated PDF beside the source editor.

<p align="center">
  <img src="https://raw.githubusercontent.com/pythoine/.github/main/screenshots/texdillo-pad/screenshot-texdillo-pad.png" alt="Texdillo Pad editor" width="400"/>
</p>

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
- Compiler diagnostics in a resizable bottom panel or an independent detachable window that follows the Editing Field Theme.
- Automatic **Biber** or **BibTeX** stage during Full Build when the generated control files require one; Full Build fails explicitly if the required host tool is unavailable.
- LaTeX/BibTeX syntax highlighting and line numbers.
- Find, Replace, Replace All, Go To Line, Toggle Comment and Duplicate Line / Selection.
- Direct insertion helpers for sections, emphasis, maths, lists, figures, tables, citations, references and labels.
- Searchable **Command Library** with **55 built-in entries** across document setup, structure, text, maths, lists, floats/tables, references/links, layout and BibTeX.
- Persistent Library **Favourites** and user-defined custom commands/snippets.
- Custom snippets can use `[[selection]]` and `[[cursor]]` markers.
- Portable `.texdillopadcommands` Library import/export.
- Command Library placement as **Left Sidebar**, **Right Sidebar**, or **Floating Only**.
- Optional **Document Outline** for LaTeX section navigation.
- PDF Fit Width, Fit Page, 100%, zoom controls, continuous-page view and printing.
- Export of the latest successfully compiled PDF.
- **136 packaged command icons**: 68 light-theme variants and 68 dark-theme variants.
- Single-row tabbed Ribbon with horizontal overflow scrolling and touch panning.
- Persistent **AppMenu Only** mode hides the Ribbon while retaining the native application menu.
- Native application menu retained for desktop/global-menu integration, including KDE Plasma.
- Pad-family About dialog, title-bar conventions and application identity.

## Interface

Texdillo Pad provides both a native application menu and a single-row Ribbon built from the same shared actions. Use **View → Toolbar → Ribbon Toolbar / AppMenu Only** to choose the command surface.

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
- Replace All…
- Go To Line…
- Duplicate Line / Selection
- Toggle Comment

### Build

The native **Build → TeX Engine** submenu provides **pdfLaTeX**, **XeLaTeX** and **LuaLaTeX** choices and stays synchronised with the Ribbon engine selector.

- **Compile** — one LaTeX pass
- **Full Build** — LaTeX pass 1, optional Biber/BibTeX, then LaTeX passes 2 and 3
- **Stop Compile**
- **Live Preview**
- **Diagnostics** — open or close compiler output in its current embedded or detached presentation (`F4`). Use Detach or Attach to switch presentations.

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
- Toolbar mode: Ribbon Toolbar / AppMenu Only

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
2. Biber when a `.bcf` is produced, otherwise BibTeX when the primary `.aux` or a reachable included AUX file requests bibliography data; a missing required tool causes Full Build to fail;
3. LaTeX pass 2;
4. LaTeX pass 3.

Full Build reports recognised unresolved citation or reference warnings from the final pass without discarding an otherwise valid PDF. If the warning assessment is incomplete, check Diagnostics.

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

Users can add custom snippets with a name, category, description, source scope and insertion template. Custom commands also appear in their assigned Library category. Two special markers are supported:

```text
[[selection]]
[[cursor]]
```

`[[selection]]` is replaced with the editor's current selection and may appear more than once. At most one `[[cursor]]` marker is permitted; it marks the final caret position after insertion. Oversized template expansions are rejected before changing the document.

Custom Library data and favourites are stored in Texdillo Pad's preferences. Collections can also be exported and imported as `.texdillopadcommands` files. Imports validate metadata and Unicode; exports use the latest committed Library. Invalid stored custom commands are preserved for explicit recovery rather than silently discarded. The embedded Left/Right sidebar uses a compact catalogue selector, search, details, Insert/Favourite controls and a local × close button; full custom-command management and import/export remain in the floating Library. `Ctrl+L` follows the saved Library placement, and closing a sidebar hides it temporarily without changing that saved placement.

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

Saving through a valid symbolic link updates its target without replacing the link; broken links are not silently replaced.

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
| Diagnostics | `F4` |
| Command Library | `Ctrl+L` |
| Documentation | `F1` |
| Exit | `Ctrl+Q` |

The in-application **Help → Keyboard Shortcuts** dialog is generated from the live shortcut-bearing application actions and is the authoritative current set.

## Running from source

Texdillo Pad requires **Python 3.10 or later** and **PyQt6 6.8 or later, below PyQt6 6.12**. The upper bound preserves the Qt PDF modules required by the integrated print view.

The source layout is:

```text
README.md
LICENSE
main.py
suite-pythoine-component.json
texdillo_pad/
```

From the extracted source root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r texdillo_pad/requirements.txt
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

## Packaging

Platform packaging is administered centrally and is not included in the Texdillo Pad source tree. The source retains the application runtime requirements, identity metadata and assets needed by the central packaging system.

TeX engines, bibliography tools and LaTeX packages remain external host dependencies.

## Validation

The source tree includes a release/static QA entrypoint:

```bash
bash texdillo_pad/qa/static-qa.sh
```

On a Qt-capable validation host, the bundled canonical validator can also run the full off-screen Qt regression suite:

```bash
QT_QPA_PLATFORM=offscreen python3 texdillo_pad/qa/canonical_validate.py
```

The automated checks cover application identity, source layout, supported file types, compiler safety contracts, core UI behaviour, Suite Pythoine routing, source-manifest integrity, generated-file cleanliness, Python syntax and bundled regression tests.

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

Preferences include the selected view mode and TeX engine, Live Preview settings, line numbers, word wrap, PDF-view options, splitter position, Document Outline visibility, editing-field theme, Command Library placement, favourites and custom commands.

Edited LaTeX/BibTeX documents remain external files and are not stored inside the preferences file.

## Scope

Texdillo Pad is a **focused LaTeX/BibTeX source editor with an integrated compiled-PDF view**.

It is not intended to replace the TeX distribution itself. It does not install TeX engines or LaTeX packages, provide a package manager, bundle a complete TeX environment, or turn LaTeX documents into a private workspace format.

More advanced IDE-style features should not be assumed unless they are explicitly implemented and documented in the source.

## License

Texdillo Pad is licensed under the **GNU General Public License v3.0 or later**.

See `LICENSE` for the complete license text.

## Links

- Texdillo Pad: <https://github.com/pythoine/texdillo-pad>
- Issues: <https://github.com/pythoine/texdillo-pad/issues>
- Suite Pythoine: <https://github.com/pythoine/suite>
- Publisher: <https://github.com/brunonlinespace/>

Copyright © 2026 Bruno Machado.
