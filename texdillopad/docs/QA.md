# Texdillo Pad 0.1.8 QA checklist

## Source/static development gate

`bash texdillopad/qa/static-qa.sh` verifies source identity/layout, supported formats, safety flags, packaging decoupling, source-manifest integrity, generated-file cleanliness, Python syntax and the full test suite that is runnable on the current host. On a host without PyQt6, Qt tests may be reported as skipped; such a run is **not canonical 0.1.8 release acceptance**.

## Canonical 0.1.8 release validation

Canonical acceptance must run on a host with `PyQt6>=6.8,<6.12`, QtPdf/QtPdfWidgets and QtPrintSupport available:

```bash
QT_QPA_PLATFORM=offscreen python3 texdillopad/qa/canonical_validate.py
```

The canonical validator:

1. requires the Qt runtime and PDF/PrintSupport modules;
2. runs the source release gate;
3. runs pure/unit tests separately from Qt off-screen functional tests;
4. fails on any failure, error, unexpected success or skipped test;
5. reports pure/unit, Qt functional, static/source, and unperformed manual/integration evidence separately.

## Required behavioural coverage

- missing backing file: Cancel, Recreate Original, Save Version As and ordinary external-change confirmation;
- Replace and Replace All: actual editor mutation, undo, Unicode/non-BMP and replacement-containing-search cases;
- UTF-16 integration: Qt cursor column, Find, syntax-highlighter ranges and status reporting after non-BMP text;
- Fraction/Itemized/Enumerate: actual `QTextCursor` positions;
- compiler finalisation: success, LaTeX failure, bibliography-stage failure, cancellation and process error; pruning to newest three and completion de-duplication;
- documentation lookup: source/resource, executable-adjacent, installed share/doc, precedence and missing cases;
- TeX-engine controls: actual menu QAction → combo/preference/compiler, combo → menu/preference, and restart persistence;
- AppMenu Only: actual QAction hide, restart persistence, native-menu availability, actual Ribbon Toolbar recovery;
- Keyboard Shortcuts: exact parity with every eligible live shortcut-bearing QAction, without duplicates;
- Ribbon: one-row geometry, horizontal overflow movement, wheel forwarding, stable tab selection and touch-pan threshold policy.

## Manual/live validation still outstanding

- actual touchscreen taps versus horizontal panning on hardware;
- KDE Plasma global-menu export on a live desktop;
- broad real-world LaTeX project/toolchain coverage;
- centrally produced AppImage/Windows package validation.

Texdillo Pad 0.1.8 remains experimental and has not been extensively tested across the full real-world LaTeX ecosystem.


## Pythoine Universal source-contract checks

0.1.4 introduced validation of the canonical root entry point, dependency-free `--version` from foreign/non-ASCII paths, Suite manifest schema and desktop basename parity, complete/adversarial source-manifest handling, absence of factory-owned appearance dependencies, absence of application-local packaging infrastructure, and the locked public README contract.

Source-contract compliance is not native artifact certification. Generic PyInstaller, AppImage (Fedora/Mint), Windows OneFile/OneDir and supported Flatpak build/run evidence remains a separate acceptance requirement.


## 0.1.5 icon-family validation

0.1.5 additionally requires exactly 68 PNG command assets in each light/dark family, exact basename parity between variants, one icon key per icon-bearing QAction, no duplicate glyph files within a theme, 64×64 8-bit RGBA PNG structure, and no fallback to the retired 0.1.4 command keys.

## 0.1.6 AppMenu organisation validation

0.1.6 additionally verifies the six top-level AppMenu names remain unchanged, Insert and View expose the approved semantic submenus, TeX Engine remains under Build, the redundant direct Command Library Position action is absent from View while the Ribbon still owns it, shortcut-bearing actions retain their existing menu-group classification, and the reorganised menus reuse the established QAction objects rather than cloning command behaviour.


## 0.1.7 resource-resolution validation

0.1.7 additionally constructs simulated Portable, package-preserving frozen (`_MEIPASS/texdillopad/assets/`) and legacy flattened frozen (`_MEIPASS/assets/`) layouts. It verifies that the application logo and all 68 light + 68 dark command PNGs resolve from the canonical package root, and that package-preserving resources take precedence when both frozen layouts exist.
