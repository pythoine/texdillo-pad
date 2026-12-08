# Texdillo Pad 0.1.1 QA checklist

## Source/static development gate

`bash texdillopad/qa/static-qa.sh` verifies source identity/layout, supported formats, safety flags, packaging decoupling, source-manifest integrity, generated-file cleanliness, Python syntax and the full test suite that is runnable on the current host. On a host without PyQt6, Qt tests may be reported as skipped; such a run is **not canonical 0.1.1 release acceptance**.

## Canonical 0.1.1 release validation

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

Texdillo Pad 0.1.1 remains experimental and has not been extensively tested across the full real-world LaTeX ecosystem.
