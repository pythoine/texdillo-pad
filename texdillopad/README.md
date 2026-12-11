# Texdillo Pad 0.1.8

Texdillo Pad is a Pad-family LaTeX editor built from the design direction established by Ricopad, Sheepy Pad and Portapad.

## Core design

- **Ricopad-style Ribbon**: File, Home, Insert, View and Help tabs; 52×52 command surfaces with 32×32 icon area; native application menu retained for desktop/global-menu integration; Pad-family title and dialog naming (`Document — Texdillo Pad`, `About — Texdillo Pad`).
- **Sheepy-style source behaviour**: line-numbered `QPlainTextEdit`, syntax highlighting, indentation, Ctrl+/ comments, Ctrl+D duplication, Go To Line, asynchronous external-process compilation, stop control and bounded diagnostics.
- **Portapad-style print view**: `QPdfDocument` + `QPdfView`, continuous/single-page modes, Fit Width/Fit Page/100%, Ctrl+wheel zoom, page navigation and page-by-page rendering to `QPrinter`.
- **Optional dual-sided workspace**: Source Only, Source + Print View, or Print View Only. Split mode is the default.
- **Live preview**: editing is debounced (850 ms by default), only one TeX process may run at once, newer edits queue one replacement build, and live compilation pauses when the print pane is hidden.
- **Command Library**: searchable built-in LaTeX/BibTeX catalogue, favourites, left/right/floating layouts, custom insertion snippets, and portable import/export collections. Custom snippets can use `[[selection]]` and `[[cursor]]` markers.

## Supported sources

Texdillo Pad edits `.tex`, `.sty`, `.cls` and `.bib`. Only `.tex` documents compile directly.

## TeX engines

Texdillo Pad detects host executables on `PATH` and supports:

- `pdflatex`
- `xelatex`
- `lualatex`

Compilation deliberately passes `-no-shell-escape`, `-interaction=nonstopmode`, `-file-line-error` and `-halt-on-error`. Texdillo Pad does **not** bundle a TeX distribution.

**Compile (F5)** performs one fast pass and is used by Live Preview. **Full Build (Ctrl+F5)** performs the first LaTeX pass, runs Biber or BibTeX when the generated control files call for it and the tool is installed, then performs two more LaTeX passes.

## Memory / resource behaviour

- Preview PDFs are generated in a per-window private temporary directory rather than beside the source file.
- The source pane keeps a single Qt text document and the preview keeps a single `QPdfDocument`/`QPdfView` pair.
- Live preview is debounced and never launches parallel compilers.
- Only the last three temporary build generations are retained during a window session; the whole temporary tree is removed when the window closes.
- A failed compile leaves the last valid PDF visible instead of discarding it.
- Source files are capped at 25 MiB and generated preview PDFs at 512 MiB.

## Source tree

The outer source tree keeps the public GitHub README alongside the portable launcher and Suite manifest:

```text
README.md
main.py
suite-pythoine-component.json
texdillopad/
```

All application implementation, assets, documentation and source QA live under `texdillopad/`. Platform packaging is administered centrally and is not shipped in this source tree.

## Running from source

```bash
python3 -m pip install -r texdillopad/requirements.txt
python3 main.py
```

A TeX distribution is optional for editing but required for compilation/preview.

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
