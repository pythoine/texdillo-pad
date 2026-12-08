# Texdillo Pad 0.1.1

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

## 0.1.1 release

`0.1.1` is a QA Closure & Test Effectiveness corrective release built directly from 0.1.0. It adds no new editor or compiler features. The release strengthens behavioural Qt coverage for missing-backing-file recovery, Replace/Replace All and undo, UTF-16 cursor/find/highlighter integration, actual Fraction/List `QTextCursor` positions, compiler terminal-path pruning/de-duplication, documentation layout resolution, TeX-engine action/combo/preference/compiler synchronisation, AppMenu-only persistence/recovery, exact live-action shortcut parity, Ribbon overflow/wheel forwarding and touch-pan policy.

Canonical 0.1.1 acceptance requires `texdillopad/qa/canonical_validate.py` to run on a PyQt6/QtPdf-capable host with zero skipped tests. Minimal-host source/static validation is useful development evidence but is not canonical release-acceptance evidence. Texdillo Pad remains experimental and has not been extensively tested across real-world LaTeX projects or live touchscreen/desktop environments.


## License

GPLv3-or-later. Copyright © 2026 Bruno Machado.
