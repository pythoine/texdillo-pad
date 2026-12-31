# Texdillo Pad 0.3.6 QA checklist

## Source/static development gate

`bash texdillo_pad/qa/static-qa.sh` verifies source identity/layout, supported formats, safety flags, packaging decoupling, source-manifest integrity, generated-file cleanliness, Python syntax and the full test suite that is runnable on the current host. On a host without PyQt6, Qt tests may be reported as skipped; such a run is **not canonical 0.3.6 release acceptance**.

## Canonical 0.3.6 release validation

Canonical acceptance must run on a host with `PyQt6>=6.8,<6.12`, QtPdf/QtPdfWidgets and QtPrintSupport available:

```bash
QT_QPA_PLATFORM=offscreen python3 texdillo_pad/qa/canonical_validate.py
```

The canonical validator:

1. requires the Qt runtime and PDF/PrintSupport modules;
2. runs the source release gate;
3. runs pure/unit tests separately from Qt off-screen functional tests;
4. fails on any failure, error, unexpected success or skipped test;
5. reports pure/unit, Qt functional, static/source, and unperformed manual/integration evidence separately.

## 0.2.9 release coverage

1. From the source root, run `bash texdillo_pad/qa/static-qa.sh` (source and all runnable tests).
2. Run `PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen python3 texdillo_pad/qa/canonical_validate.py` (zero-skip gate; requires Qt).
3. Run the isolated native PDF tests on Fedora Wayland and, where available, X11; exercise document replacement, Library/Help windows, Diagnostics stacking and shutdown on the real desktop.
4. Validate Windows preference locking and symlink handling, actual TeX/Biber/BibTeX execution, and the centrally produced packages. Record platform and dependency versions, test outcomes and any unperformed checks separately.

`test_corrective_029.py` covers controller delegation, module dependency/source integrity and exact old/new log-tail parity; `test_corrective_029_qt.py` checks extracted class identity, document operations and live Help/Library routing on a Qt host. Earlier source-contract assertions have been retargeted to their extracted implementations, not removed. Historical corrective coverage follows. Successful static or offscreen tests are not evidence of actual compositor or packaged-runtime acceptance.

## 0.2.8 corrective coverage

- `test_corrective_028.py` covers real independent-process preference transactions, lock release and failure, link preservation, duplicate IDs, literal markers and categories.
- `test_corrective_028_qt.py` covers console palette propagation, custom Library catalogues, legacy invalid commands and literal text display. On Fedora verify live System theme, independent stacking, F4, log selection and the existing PDF lifecycle matrix. Run Windows file locking and symlink checks on a suitable host.

## 0.2.7 corrective coverage

- `test_corrective_027.py` verifies bibliography-control detection, precedence and unreadable control files. `test_corrective_027_qt.py` verifies stage dispatch and missing-tool terminal results, independent Diagnostics ownership, language gating, theme changes, cached Unicode count and blank-line comment undo.
- On Fedora, verify editor and unrelated applications can cover Diagnostics, independent minimisation, F4 focus routing, absence of focus stealing, independent instances, and final-editor shutdown. Repeat the 0.2.6 PDF stress matrix. Offscreen tests do not establish compositor behaviour.
- Run real Full Builds with Biber and BibTeX present and absent; verify failure output and retained last-good PDF. Test Quick Compile unchanged.

## 0.2.6 corrective coverage

- Resident QPdfView and non-layout placeholder; empty attachment before native close; application-owned retirement, independent preview storage and output leases.
- `test_pdf_lifecycle_qt.py` runs native cases in separate processes; the selected Qt platform is inherited (offscreen by default). On Fedora Wayland run `QT_QPA_PLATFORM=wayland python3 -m unittest discover -s texdillo_pad/tests -p test_pdf_lifecycle_qt.py -v` from the source root. Use `xcb` for X11. Capture child exit codes and runtime metadata. Native desktop and packaged evidence remains mandatory; offscreen success does not close HIGH-04.

## 0.2.5 corrective coverage

- Library catalogue/category labels and visible command rows remain case-insensitively alphabetical.
- Diagnostics is detached, modeless, text-only, manually opened by F4; original icons restored. No Diagnostics dock, visibility preference or PDF/dock transition helper.
- Verify title, action check state, correct document/log ownership, no viewport resizing, and 100 open/close cycles on a real Fedora desktop.
- Verify candidate PDF failure, retention across ten failed builds, stale Print/Export, manual queue and context invalidation.
- Compilation success/failure remains visible through the status bar and the last valid PDF stays loaded on failure.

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

The current source candidate has not completed the full real-world LaTeX, native desktop and packaged-runtime validation matrix.


## Pythoine Universal source-contract checks

0.1.4 introduced validation of the canonical root entry point, dependency-free `--version` from foreign/non-ASCII paths, Suite manifest schema and desktop basename parity, complete/adversarial source-manifest handling, absence of factory-owned appearance dependencies, absence of application-local packaging infrastructure, and the locked public README contract.

Source-contract compliance is not native artifact certification. Generic PyInstaller, AppImage (Fedora/Mint), Windows OneFile/OneDir and supported Flatpak build/run evidence remains a separate acceptance requirement.


## 0.1.5 icon-family validation

0.1.5 additionally requires exactly 68 PNG command assets in each light/dark family, exact basename parity between variants, one icon key per icon-bearing QAction, no duplicate glyph files within a theme, 64×64 8-bit RGBA PNG structure, and no fallback to the retired 0.1.4 command keys.

## 0.1.6 AppMenu organisation validation

0.1.6 additionally verifies the six top-level AppMenu names remain unchanged, Insert and View expose the approved semantic submenus, TeX Engine remains under Build, the redundant direct Command Library Position action is absent from View while the Ribbon still owns it, shortcut-bearing actions retain their existing menu-group classification, and the reorganised menus reuse the established QAction objects rather than cloning command behaviour.


## 0.1.7 resource-resolution validation

0.1.7 additionally constructs simulated Portable, package-preserving frozen (`_MEIPASS/texdillo_pad/assets/`) and legacy flattened frozen (`_MEIPASS/assets/`) layouts. It verifies that the application logo and all 68 light + 68 dark command PNGs resolve from the canonical package root, and that package-preserving resources take precedence when both frozen layouts exist.

## 0.1.9 identity/package validation

0.1.9 verifies `APP_ID == "texdillo-pad"`, `PYTHON_PACKAGE == "texdillo_pad"`, and stable `RUNTIME_ID == "texdillopad"`; the Suite manifest uses component ID `texdillo-pad` and icon path under `texdillo_pad/`; root `main.py` imports only `texdillo_pad`; the old `texdillopad/` Python package directory is absent; configuration, desktop and executable identities remain unchanged; and frozen package-preserving resource tests use `_MEIPASS/texdillo_pad/assets/`.

## 0.2.0 Library UX and root-LICENSE validation

0.2.0 additionally verifies the source root contains `LICENSE` and the Python package does not; embedded Command Library uses compact `sidebar_mode=True` with catalogue dropdown and local × close; management/import/export controls remain floating-only; Favourites defaults only when visible for the current source language; `Ctrl+L` follows saved Left/Right/Floating placement; sidebar close is transient; and sidebar width is persisted/clamped between 220 and 800 px.

## 0.3.0 WP01 coverage

`test_wp01.py` exercises bounded verified reads, content fingerprints, save/rename verification, strict encoding serialization, real pdfLaTeX/pdftotext comparisons and injected atomic-export failures. `test_wp01_qt.py` exercises failed-open preservation and compiler request integration; these tests require Qt. Real fixture tests require `pdflatex` and `pdftotext`. Native desktop/Windows/packaged validation remains outstanding.

## 0.3.1 WP02 coverage

`test_wp02.py` covers reachable AUX controls, malformed and unsafe paths, cycles, resource limits, warning ownership and real TeX fixtures when installed. `test_wp02_qt.py` covers compiler integration and candidate acceptance. Run canonical validation on a Qt-capable host, including actual Biber/BibTeX availability and native desktop evidence. Direct executable tests are not QProcess integration evidence.

WP03: bounded template insertion, strict collection validation and Unicode, preserved invalid keyed records, explicit recovery and fresh committed export snapshots. See `CORRECTIVE_0.3.2.md`. Native validation remains outstanding.

## 0.3.3 embedded Diagnostics acceptance

Existing detached-only assertions are superseded by embedded ownership, closed geometry restoration and resident PDF identity checks. Run the new `test_embedded_diagnostics_033*` modules and the existing isolated native PDF lifecycle suite. On Fedora test 100 loaded-PDF toggles, 50 toggles during compilation, 50 resizes, 50 view-mode switches, 25 successful/failed build cycles, 20 shutdown and multi-window cases, and 25 toggles with a failed build and retained PDF. Verify F4 from the console and editor, theme propagation, focus and Close. Native desktop evidence remains mandatory; the Python 3.14 architecture guard is unchanged by explicit instruction.

## 0.3.4 compact Diagnostics

Console above one compact footer: Diagnostics, build status, Copy Log and Close. Full document and build-source paths are safely escaped in tooltips. Four-pixel margins/spacing; initial requested pane height 150px (subject to splitter constraints), existing session resize memory and non-opaque dragging unchanged. Native visual acceptance remains pending. See `CORRECTIVE_0.3.4.md`.

## 0.3.5 detachable Diagnostics

Embedded is the default, initially hidden. Detach and Attach switch between a permanent splitter child and a lazily created independent window, using the same build record and F4 QAction. Closing hides the current presentation; reopening retains session presentation, embedded height and detached geometry. Both surfaces use the original palette and compact footer. No saved preference, PDF lifecycle or compiler change. Native stacking, shortcut delivery and stress acceptance pending.

## 0.3.6 usability corrective — native acceptance

- On a clean Windows host without TeX, launch and edit normally. Confirm the missing-tool button, engine status, preflight on F5 and no automatic failure loop. Choose Install TeX Tools, complete native MiKTeX setup, refresh, and confirm actual PDF compilation without relaunch. If WinGet/installation fails, verify official guide and retry remain available. Check partial installations and MiKTeX Console management.
- On a Fedora/Debian-family desktop, check supported native package-manager route, cancel approval without any process launch, polkit authentication, installer failure feedback, automatic refresh, and real compilation. Do not remove system TeX software solely for testing; use a disposable VM.
- Select AppMenu Only and Ribbon from their actual controls. Restart in each mode. Confirm F4/F5/F1 and editor shortcuts, local menu hiding, and native KDE global menu integration when available.
- Verify engine selection is not rewritten, original PDFs/Print/Export stay unchanged, bibliography tool errors remain explicit, and the original Diagnostics/PDF stress acceptance remains outstanding.
