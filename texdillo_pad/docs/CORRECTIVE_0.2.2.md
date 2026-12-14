# Texdillo Pad 0.2.2 — Diagnostics Dock Stability Corrective

## Trigger

A Fedora Portable 0.2.1 report confirmed that switching Diagnostics off still made the application very slow and had previously produced a SIGABRT. The earlier trace entered `QPdfView::event` through `QAbstractScrollAreaPrivate::layoutChildren_helper` while widget visibility/layout events were being compressed.

## Root interaction

Diagnostics is a bottom `QDockWidget`. Qt `QMainWindow` enables animated docks by default. Hiding/showing the bottom dock therefore drives the central widget through multiple intermediate geometries. Texdillo's central workspace contains `QPdfView`, so each animation step can recalculate the PDF scroll-area layout and scrollbar state.

0.2.1 removed Texdillo's own direct `QPdfView` hide/show path, but did not remove this separate `QMainWindow` dock-animation resize loop.

## Corrective

`TexdilloPadWindow.__init__()` now calls `self.setAnimated(False)` immediately after `QMainWindow` construction and before any docks are created. Diagnostics and Document Outline retain their existing `QDockWidget` implementation, positions and visibility preferences; only the animation is disabled.

This makes dock visibility changes snap in one layout transition instead of repeatedly resizing the PDF workspace. The 0.2.1 resident-`QPdfView` lifecycle correction remains unchanged.

## Non-scope

No change to Diagnostics content, compiler output, PDF engine, print-view controls, Library, Ribbon/AppMenu, icons, packaging, or user configuration paths.
