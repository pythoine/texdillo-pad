# Texdillo Pad 0.1.8 — corrective release

0.1.8 is a focused corrective built from exact 0.1.7.

## Scope

- F1 Documentation resolves the public source-root `README.md`, never the package-internal developer README.
- About relabels `Preferences` to `Configuration` and presents `Bruno Machado (brunonlinespace)` with only `brunonlinespace` linked to `https://github.com/brunonlinespace/`; the former dedicated profile-link line is removed.
- Command Library opens `All` when there are no favourites; when favourites exist the normal Favourites-first behaviour remains available.
- Keyboard Shortcuts ports Nuxpad 2.4.0's modeless live menu-derived inventory, native search field, native menu filter, alternating two-column table and token-based fuzzy shortcut matching. No custom QSS is applied.
- Canonical project repository is `https://github.com/pythoine/texdillo-pad`.
- Public README uses the authorised Texdillo screenshot URL and Links order: Texdillo Pad, Issues, Suite Pythoine, Publisher.
- The Ribbon's startup border-colour lookup no longer renders a hidden `QToolButton` into a pixmap. It derives the colour directly from the native palette, removing a platform/style render path implicated by the reported frozen Fedora/Wayland SIGABRT.

## Crash evidence

The supplied coredump records `SIGABRT` inside bundled `libQt6Widgets.so.6` on Fedora/Wayland but does not contain a symbolic Python/Qt call stack sufficient to prove a single root cause. 0.1.8 therefore removes the unnecessary hidden-widget render probe as a defensive startup correction and adds source regression coverage that prevents its return. Native AppImage retest remains required.
