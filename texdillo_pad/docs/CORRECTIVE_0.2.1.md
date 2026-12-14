# Texdillo Pad 0.2.1 corrective

Texdillo Pad 0.2.1 is a narrow corrective built directly from 0.2.0.

## Command Library ordering

All user-visible Command Library catalogues now use one case-insensitive alphabetical contract.

- Catalogue/category labels are alphabetised, including All, Favourites and Custom.
- Built-in, custom and favourite command rows are alphabetised by displayed command label.
- The compact sidebar and full floating Library consume the same sorted command source.
- Persisted/imported/exported custom-command ordering is label-first so reopening or round-tripping a collection does not reintroduce category-first ordering.

This does not change command keys, templates, categories, favourites, custom-command validation, import conflict handling or the 200-command limit.

## Diagnostics shortcut

Diagnostics now uses `F4`. The previous `Ctrl+`` shortcut is removed. Because Keyboard Shortcuts is generated from live actions, it picks up F4 automatically.

## Qt PDF lifecycle corrective

A Fedora Portable crash report for 0.2.0 showed SIGABRT in `QApplicationPrivate::compressEvent`, reached through `QWidgetPrivate::setVisible`, `QAbstractScrollAreaPrivate::layoutChildren_helper` and `QPdfView::event`.

Texdillo previously placed `QPdfView` inside a `QStackedWidget` and switched between the PDF widget and a placeholder whenever document status changed. 0.2.1 removes that application-level hide/show cycle. The native placeholder and QPdfView now share one overlay layout; QPdfView stays resident while only the lightweight placeholder is shown/hidden. Page-mode and fit-mode changes are also avoided while no PDF is ready.

This retains QPdfDocument/QPdfView, continuous/single-page mode, fit/zoom, navigation and printing. It is a lifecycle corrective, not a replacement PDF renderer.

Live confirmation on the affected Fedora/PyQt6 environment is still required before the native crash can be declared fully closed.
