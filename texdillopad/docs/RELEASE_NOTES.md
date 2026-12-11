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
