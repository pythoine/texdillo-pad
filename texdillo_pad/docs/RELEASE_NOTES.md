# Texdillo Pad 0.3.6 — Usability Corrective

- Host TeX dependency inventory, visible missing-tool indication, native installation assistance for Windows MiKTeX and Fedora/Debian-family Linux, and post-install verification.
- Shared runtime action reachable in both command surfaces; fresh Windows PATH detection without restarting; missing selected engine routes manual compilation to setup and suspends otherwise futile live builds.
- Ribbon mode hides the local AppMenu, AppMenu Only restores it, and native global-menu integration and window shortcuts are preserved.
- PDF viewer and rendering, Diagnostics, Library, compiler pipeline and source IO are frozen. Native installer transactions and desktop global-menu acceptance remain pending.

# Texdillo Pad 0.3.5 — Detachable Diagnostics

Embedded is the default, initially hidden. Detach and Attach switch between a permanent splitter child and a lazily created independent window, using the same build record and F4 QAction. Closing hides the current presentation; reopening retains session presentation, embedded height and detached geometry. Both surfaces use the original palette and compact footer. No saved preference, PDF lifecycle or compiler change. Native stacking, shortcut delivery and stress acceptance pending.

# Texdillo Pad 0.3.4 — Compact Diagnostics Presentation

- Consolidate Diagnostics metadata and controls in one footer; document and build-source paths in tooltips. Four-pixel margins and spacing, initial 150px pane height.
- Preserve the existing console, splitter, compilation and PDF lifecycle. Native visual validation pending.

# Texdillo Pad 0.3.3 — Embedded Diagnostics Restoration Candidate

- Restore Diagnostics as a permanent resizable bottom splitter pane; hidden initially. Existing F4, Close, Copy Log, bounded record and shared console colours retained.
- No PDF lifecycle, compilation, trust policy or Library changes. Native acceptance pending; Python 3.14 architecture test untouched.

# Texdillo Pad 0.3.2 — WP03: Library/Input Hardening

- Bounded template expansion and resulting-document preflight.
- Strict collection metadata, Unicode and bounded JSON parsing.
- Preserve invalid stored records; explicit repair or removal; locked committed export.
- WP01/WP02 engines and native PDF lifecycle frozen. Native validation pending.

# Texdillo Pad 0.3.1 — WP02: Build Correctness

- Bounded reachable AUX graph inspection, Biber precedence and explicit inspection/tool failures.
- Final-pass unresolved-reference assessment retained by request and accepted PDF.
- WP01, Diagnostics and native PDF modules frozen; no additional compilation passes or executable-discovery changes.
- Corrective candidate; native acceptance pending.

# Texdillo Pad 0.3.0 — WP01: Source and Output Integrity

- Verified bounded source snapshots with content hashes and post-save/rename identity checks.
- Shared strict source serialization for compiler snapshots and saves, carrying encoding, BOM and newline in requests.
- Atomic PDF export with confirmed destination identity, source lease and no symlink destination.
- Corrective source candidate, not a stabilised milestone; remaining work packages and native evidence outstanding.

# Texdillo Pad 0.2.9 — Architectural & Technical Closure

- Extract document and Library coordination, Library widgets, Help presentation and dialog helpers; preserve existing window entry points and specialist engines.
- Remove unused outline/find state and unnecessary imports; maintain a running compiler-log count with the original truncation semantics.
- Reconcile current feature/architecture/QA documentation; document Python 3.10 minimum. Public README version and Python minimum only.
- Source candidate; native parity and cumulative audit acceptance pending.

# Texdillo Pad 0.2.8 — Data Integrity & Diagnostics Appearance Restoration

- Restore the original LaTeX console palette and highlighting using shared editor definitions, without changing independent Diagnostics ownership.
- Cross-process preference transactions, unique atomic temporary files, symlink-safe source saving, strict custom ID and cursor-marker validation, recoverable legacy templates, dynamic categories and plain-text Library/path labels.
- PDF lifecycle and compiler frozen. Native acceptance pending.

# Texdillo Pad 0.2.7 — Build Reliability & Editor Correctness

- Independent Diagnostics window stacking and explicit editor-owned teardown.
- Required bibliography tools fail explicitly when unavailable; direct insertion actions follow source language.
- Guarded live System editor appearance, cached Unicode character counts, and blank-line comment correction.
- PDF lifecycle files and artwork unchanged; public README version and two bibliography statements only.
- Source candidate; native acceptance pending.

# Texdillo Pad 0.2.6 — Native PDF Lifecycle Corrective

- Resident QPdfView; independent candidate validation and safe empty-document attachment before retirement.
- Application-owned native leases, independent preview storage and Print/Export leases.
- Detached Diagnostics and all existing artwork preserved; root public README version only.
- Source candidate; native acceptance pending.

# Texdillo Pad 0.2.5 — Compiler State & Detached Diagnostics Restoration

- Detached Diagnostics, original F4 and command icons restored without dock or PDF layout hooks.
- Document/revision ownership, protected last-good PDF, candidate validation, stale output confirmation and typed manual/live queue.
- Source candidate; native acceptance pending.

# Texdillo Pad 0.2.4 — Diagnostics Removal Corrective

- Removes Diagnostics completely: action, F4 shortcut, bottom dock, compiler-output pane, preference, icon assets and Diagnostics-specific PDF/dock workarounds.
- Keeps asynchronous compilation, status-bar build state and last-valid-PDF behaviour.
- Retains 0.2.1 alphabetical Command Library ordering.
- Root public README removes the Diagnostics feature/shortcut/config references and updates the command-icon count to 67 light + 67 dark.

# Texdillo Pad 0.2.3 — Diagnostics / QPdfView Recovery Corrective

- Reverts the speculative 0.2.1 PDF overlay rewrite to the exact 0.2.0 stacked placeholder/view lifecycle.
- Reverts the 0.2.2 global `QMainWindow.setAnimated(False)` workaround.
- Adds a bounded Diagnostics visibility transition: detach the ready QPdfDocument from QPdfView, apply the dock visibility change on the next event-loop turn, wait for stable central/viewport geometry, then reattach and restore page/zoom/page mode.
- Intercepts the Diagnostics dock title-bar close so it uses the same guarded path as F4/AppMenu.
- Retains 0.2.1 alphabetical Library ordering and Diagnostics `F4`.
- Root public README changes only version 0.2.2 → 0.2.3.

# Texdillo Pad 0.2.2 — Diagnostics Dock Stability Corrective

- Disables `QMainWindow` dock animation before Diagnostics/Outline docks are created.
- Diagnostics show/hide now snaps the central workspace to its new geometry in one layout transition instead of animating repeated `QPdfView` / `QAbstractScrollArea` resizes.
- Retains the 0.2.1 resident-`QPdfView` placeholder lifecycle correction unchanged.
- Does not change Diagnostics content, PDF controls, compiler behaviour, Library UX, icons, or packaging.

---

# Texdillo Pad 0.2.1 — Alphabetical Library / F4 / PDF Lifecycle Corrective

- Alphabetises all Library category selectors/tabs and all visible command rows case-insensitively.
- Uses the same label-first ordering for built-ins, favourites, custom entries and custom-command import/export persistence.
- Changes Diagnostics from `Ctrl+`` to `F4`.
- Removes application-level QPdfView hide/show switching from the PDF status path; QPdfView stays resident and only the native placeholder is toggled.
- Avoids page-mode/fit-mode changes while no PDF document is ready.
- Adds source and Qt regression coverage for ordering, shortcut identity and the PDF lifecycle contract.
- Preserves the 0.2.0 Library engine, placement/persistence, compiler, icons and central-packaging boundary.

---

# Texdillo Pad 0.2.0 — Root License & Library UX Parity

- Moves the GPLv3-or-later `LICENSE` from `texdillo_pad/` to the source root.
- Ports the converged JSTS Pad 0.2.4 / Timblee Pad 0.3.0 / Sheepy Pad 0.5.2 Library presentation model while retaining Texdillo's existing command engine.
- Embedded Left/Right Library now uses a compact catalogue dropdown, local × close, search, one alternating-row list, details, Insert and Add/Remove Favourite only.
- Full floating Library remains tabbed and retains Add/Edit/Remove Custom plus Import/Export.
- `Ctrl+L` replaces `Ctrl+Alt+L` and follows saved placement: floating-dialog toggle for Floating Only, transient sidebar hide/show for Left/Right.
- Sidebar × hides transiently without changing the checked/saved placement.
- Favourites is the initial catalogue only when the active LaTeX/BibTeX context has a visible favourite; otherwise All is used, and an emptied Favourites view falls back to All.
- Persists useful sidebar width between 220 and 800 px.
- Corrects the explicitly approved stale public README package paths and root-LICENSE path.
- Does not change command catalogue metadata, custom-command validation, transactional imports/exports, Ribbon layout, compiler, PDF view, icons or packaging boundary.

---

# Texdillo Pad 0.1.9 — Component/Python Package Identity Corrective

- Changes Suite/component application ID from `texdillopad` to `texdillo-pad`.
- Renames the internal Python package/import namespace from `texdillopad` to `texdillo_pad`.
- Keeps stable runtime identity `texdillopad` for the executable, desktop file/desktop ID, configuration paths, installed documentation path and existing command-collection compatibility.
- Updates root `main.py`, all Python imports/tests, Suite icon path and package-preserving frozen resource resolution to `texdillo_pad`.
- Removes the old `texdillopad/` Python package directory from the source tree.
- Preserves the locked public root README except for the authorised version change to 0.1.9.

---

# Texdillo Pad 0.1.8

- F1 Documentation opens the public source-root README contract, not the package-internal developer README.
- About relabels Preferences to Configuration and presents `Bruno Machado (brunonlinespace)` with only the handle linked to the publisher GitHub profile.
- Command Library opens All when the Favourites set is empty.
- Keyboard Shortcuts ports the Nuxpad 2.4.0 live menu-derived searchable/fuzzy implementation using native Qt widgets.
- Canonical repository moves to `https://github.com/pythoine/texdillo-pad`.
- Removes the hidden `QToolButton.render()` startup palette probe and derives the Ribbon section border from the native palette instead, reducing frozen/Wayland QtWidgets startup risk.
- Public README changes are limited to the explicitly authorised 0.1.8 version, repository/Links migration and Texdillo screenshot insertion.

# Texdillo Pad 0.1.7 — Frozen Resource Resolution Corrective

## 0.1.7 resource resolution

- Corrects the Portable/frozen package-root discrepancy that could cause generic frozen/AppImage builds to miss packaged application and command icons.
- Prefers the directory containing the imported `texdillopad.runtime_paths` module when it owns `assets/`.
- Supports package-preserving `_MEIPASS/texdillopad/assets/` layouts and retains flattened `_MEIPASS/assets/` only as a compatibility fallback.
- Centralises command-icon path construction through the canonical package root.
- Adds regression coverage that resolves the application logo plus all 68 light and 68 dark command icons in Portable and both supported frozen layouts.
- Keeps the central-packaging boundary intact and introduces no AppImage-specific runtime path.
- Preserves the locked root public README except for the authorised version update.

---

# Texdillo Pad 0.1.6 — AppMenu Organisation Corrective

## 0.1.6 AppMenu organisation

- Retains the native File / Edit / Build / Insert / View / Help top-level menu set.
- Groups File and Edit commands with logical separators rather than one long flat list.
- Groups Build into compile lifecycle, Live Preview / TeX Engine, and Diagnostics.
- Reorganises Insert into Structure, Text & Math, Lists, Objects, References and Command Library submenus.
- Reorganises View into Document View, Editor, Print View, Command Library and Toolbar submenus.
- Removes the redundant direct `View → Command Library Position…` menu entry; the Ribbon action remains unchanged and the AppMenu continues to expose Left Sidebar / Right Sidebar / Floating Only directly.
- Separates Help into local help, external support links and About.
- Keeps the same QActions, shortcuts, icons, check states, persistence, Ribbon layout and application behaviour.
- Preserves the locked root public README except for the authorised version update.

---

# Texdillo Pad 0.1.5 — Command Icon Family Corrective

## 0.1.5 icon family

- Replaces the former 61-key command artwork with 68 distinct action-specific glyphs per theme.
- Ships 68 light-UI and 68 dark-UI 64×64 RGBA PNG assets (136 command PNGs total).
- Light UI uses dark-charcoal transparent-background glyphs; dark UI uses silver/off-white transparent-background glyphs.
- Removes unrelated icon reuse for New Window, Rename, Save & Exit, Exit, Cut, Replace All, Ribbon Toolbar, AppMenu Only and other formerly shared mappings.
- Keeps the application logo, Ribbon geometry, menus, command labels, shortcuts, editor, compiler, PDF view and central-packaging boundary unchanged.
- Preserves the locked root public README except for the authorised version update.

---

# Texdillo Pad 0.1.4 — Pythoine Universal Technical Standards Compliance

## 0.1.4 source-contract compliance

- Replaces the root `runpy.run_path()` launcher with a normal callable import of `texdillopad.app.main`, making root `main.py` the canonical Portable/freezer analysis entry.
- Preserves dependency-free `python3 -S main.py --version` without importing PyQt6, requiring a display or creating preferences.
- Corrects Suite `desktop_id` to `texdillopad`, matching the basename of the application-owned `texdillopad.desktop`.
- Does not declare an `appstream_id` because no authoritative existing AppStream identity was present in the audited source; coordinated adoption remains pending.
- Adds standards-oriented manifest, entry-point, README-lock and appearance-independence QA.
- Adds `docs/PYTHOINE_UNIVERSAL_COMPLIANCE_0.1.4.md` distinguishing source compliance from native artifact validation.
- Preserves the root public README byte-for-byte after normalising only the authorised release-version occurrence.
- Makes no icon-artwork, Ribbon, editor, compiler, PDF, Command Library or theme redesign.

Native generic PyInstaller/AppImage/Windows/Flatpak acceptance remains separate evidence and is not claimed by this source release.

---

# Texdillo Pad 0.1.3 — Public README Reconciliation

## 0.1.3 public README reconciliation

- Re-edits the root public-facing `README.md` against the original 0.0.5 structure and style authority.
- Retains current public product truths: Suite Pythoine repository identity, Replace All, single-row Ribbon, AppMenu Only, Build → TeX Engine access, live-action shortcut discovery, current source layout and central packaging administration.
- Removes release-history, audit-remediation, implementation-detail and canonical-acceptance narrative from the public README.
- Preserves the exact former 0.1.2 public README as `docs/PUBLIC_README_0.1.2_ARCHIVE.md`.
- Adds `docs/PUBLIC_README_RECONCILIATION_0.1.3.md` documenting what remains public and what was relocated.
- Makes no editor, compiler, PDF, Ribbon, Command Library or file-handling behaviour changes.

Canonical validation requirements are unchanged from the 0.1.2 QA-closure candidate.

---

## Texdillo Pad 0.1.2 — Repository Identity Corrective


## 0.1.2 repository identity correction

- Corrects the canonical project repository to `https://github.com/pythoine/texdillo-pad/`.
- Updates the then-used repository-derived identity value to `io.github.suite_pythoine.TexdilloPad` (later identified as a desktop/AppStream conflation and corrected in 0.1.4).
- Updates About/Help links, Suite metadata, release QA expectations and architecture documentation accordingly.
- Keeps `brunonlinespace` as author/publisher/configuration ownership where it is not a repository identity.
- Removes the early-stage maturity disclaimer from the public root README.
- No editor, compiler, PDF, Ribbon, Command Library or file-handling behaviour changes.

Texdillo Pad 0.1.2 advances the 0.1.1 QA Closure & Test Effectiveness candidate. It adds no new product features; it corrects repository-derived identity and carries the 0.1.1 regression-strengthening work forward unchanged.

Carried forward from 0.1.1:

- Adds behavioural Qt tests for the actual missing-backing-file Save flow: Cancel, Recreate Original and Save Version As.
- Exercises Replace and Replace All through the live editor, including undo, Unicode/non-BMP text and replacement text containing the search term.
- Exercises UTF-16 correctness through actual Qt cursor, Find, highlighter and status-column paths.
- Verifies Fraction, Itemized List and Numbered List against real `QTextCursor` positions.
- Exercises compiler finalisation for success, LaTeX failure, bibliography-stage failure, cancellation and process error, including completion de-duplication and three-generation retention.
- Expands documentation-resolution tests to source/resource, executable-adjacent, installed share/doc, precedence and missing cases.
- Tests actual TeX-engine QActions, Ribbon combo changes, preference persistence, compile-path engine use and restart restoration.
- Tests AppMenu Only through the actual QAction, persistence across a fresh window and recovery through Ribbon Toolbar.
- Requires Keyboard Shortcuts rows to exactly equal the eligible live shortcut-bearing QAction registry.
- Verifies Ribbon overflow movement, wheel forwarding, one-row geometry and touch-pan threshold policy.
- Adds `qa/canonical_validate.py`: canonical 0.1.2 acceptance requires PyQt6/QtPdf and permits zero skipped tests.
- Supersedes the provisional 0.1.0 closure statement with `docs/AUDIT_CLOSURE_0.1.2.md`, including the previously omitted Insert-page package-QSS finding.

No new TeX engines, editor features, themes, command-library catalogue entries, packaging scripts, workspaces or SyncTeX functionality are introduced.

## Audit lineage

- **0.0.7 — State & File Safety:** implementation corrections for shared preferences, transactional imports, missing-backing-file recovery and testing-language truthfulness.
- **0.0.8 — Editor Correctness & Unicode:** implementation corrections for UTF-16 handling, Replace/Replace All and insertion carets.
- **0.0.9 — Compiler Integrity & Packaging Decoupling:** compiler retention, documentation resolution, Suite routing, source cleanliness and central packaging ownership.
- **0.1.0 — Interface Completeness:** AppMenu TeX-engine access, live-action shortcut discovery and initial Qt interface regression tests.
- **0.1.1 — QA Closure & Test Effectiveness:** behavioural regression strengthening and mandatory zero-skip canonical Qt validation.
- **0.1.2 — Repository Identity Corrective:** Suite Pythoine repository/desktop identity correction plus requested public README disclaimer removal.

0.1.2 remains an **experimental milestone**, not a stable-production declaration. Live touchscreen hardware, KDE Plasma global-menu integration, broad real-world LaTeX use and centrally produced package validation remain separate evidence requirements.
