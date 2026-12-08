# Texdillo Pad 0.1.0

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

## 0.1.0 release

`0.1.0` is the Interface Completeness & Audit Closure milestone built directly from 0.0.9. AppMenu Only now retains full TeX-engine control through **Build → TeX Engine → pdfLaTeX / XeLaTeX / LuaLaTeX**; those menu actions and the Ribbon engine combo share one canonical preference and remain synchronised. **Help → Keyboard Shortcuts** is generated from the live shortcut-bearing QAction registry rather than a partial manual table. Source-contract tests cover the accepted single-row Ribbon, overflow and menu-only recovery contracts, and bundled off-screen Qt tests exercise the same behaviours when a usable PyQt6/Qt runtime is available. The 0.0.7 state/file-safety, 0.0.8 editor/Unicode and 0.0.9 compiler/packaging-boundary corrections remain unchanged. Texdillo Pad remains experimental and has not been extensively tested across real-world LaTeX projects or desktop/touch environments.


## License

GPLv3-or-later. Copyright © 2026 Bruno Machado.
