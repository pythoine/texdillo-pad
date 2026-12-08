# Texdillo Pad 0.1.0 QA checklist

## Automated source/unit gate

1. `python3 -S main.py --version` prints exactly `Texdillo Pad 0.1.0`.
2. Source root contains only `README.md`, `main.py`, `suite-pythoine-component.json` and `texdillopad/`.
3. `.tex`, `.sty`, `.cls`, `.bib` routing matches the runtime-supported suffix set.
4. No application-local packaging/PyInstaller/AppImage/Windows builder tree is present.
5. No `__pycache__`, `*.pyc`, `*.pyo`, `build/` or `dist/` debris is shipped.
6. `SOURCE_MANIFEST.sha256` inventories every shipped file except itself.
7. Existing 0.0.7 state/file-safety, 0.0.8 UTF-16/editor-correctness and 0.0.9 compiler/documentation-routing tests remain passing.
8. Build → TeX Engine contains pdfLaTeX, XeLaTeX and LuaLaTeX as an exclusive action group.
9. Engine menu actions, Ribbon combo and persisted preference share the canonical `set_engine()` path; compile reads that preference.
10. Keyboard Shortcuts discovers shortcut-bearing live QActions rather than a manual shortcut list.
11. Source-contract tests continue to enforce a one-row Ribbon, as-needed horizontal overflow and AppMenu-only recovery.

## Bundled off-screen Qt interface tests

When a usable PyQt6/Qt runtime is available, the bundled Qt suite verifies:

- menu → Ribbon → preference TeX-engine synchronisation for all three engines;
- AppMenu Only hides the Ribbon while the native menu remains usable, and Ribbon Toolbar restores it;
- shortcut discovery contains the actual shortcut-bearing actions without duplicate rows;
- each Ribbon command group lays out its buttons on one y-coordinate;
- a constrained-width Ribbon produces horizontal overflow.

If PyQt6/Qt is unavailable on the validation host, these tests must be reported as **skipped**, not passed. Off-screen Qt execution is not equivalent to live desktop or touchscreen validation.

## Manual/live validation still outstanding

- actual touchscreen taps versus horizontal panning;
- KDE Plasma global-menu export on a live desktop;
- long-session/editor behaviour across varied LaTeX projects;
- centrally produced AppImage/Windows package validation.

Texdillo Pad 0.1.0 remains experimental and has not been extensively tested across the full real-world LaTeX ecosystem.
