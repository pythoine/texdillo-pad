# Texdillo Pad 0.2.0 — Library UX parity and root LICENSE

## Authorities

The Library shell was compared against the supplied JSTS Pad 0.2.4, Timblee Pad 0.3.0 and Sheepy Pad 0.5.2 sources. Their converged contract is used here without replacing Texdillo Pad's LaTeX/BibTeX command engine.

## Embedded sidebar

Left/Right Sidebar uses `CommandLibraryPanel(..., sidebar_mode=True)` and contains a catalogue combo, local × close, search field, one alternating-row catalogue, details, Insert, and Add/Remove Favourite. Add/Edit/Remove Custom and Import/Export are intentionally absent.

The local × sets transient hidden state only. It does not rewrite `command_library_sidebar_position`. `Ctrl+L` restores/hides that same configured sidebar.

## Floating Library

Floating Only uses the full modeless tabbed Library. It retains custom-command creation/edit/removal and collection import/export. In Floating Only, `Ctrl+L` toggles this dialog.

## Catalogue default

Favourites is selected only when the current source language has at least one visible favourite. Otherwise All is selected. Removing the last visible favourite while Favourites is active falls back immediately to All.

## Geometry

The sidebar remains outside the source/print splitter. User-resized width is remembered as `command_library_sidebar_width`, clamped to 220–800 px.

## Engine preservation

Built-in command metadata, language filtering, favourites storage, custom-command validation, stable custom IDs, 200-command limit, transactional collection imports and export format are unchanged.

## Source-root licence

`LICENSE` now lives at source root beside `README.md`, `main.py` and `suite-pythoine-component.json`; `texdillo_pad/LICENSE` is removed.
