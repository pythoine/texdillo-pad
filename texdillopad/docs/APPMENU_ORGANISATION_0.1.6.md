# Texdillo Pad 0.1.6 — AppMenu organisation

0.1.6 changes menu organisation only. It retains the native six-menu top level and the existing shared QActions.

## File

New / New Window / Open; Save / Save As / Rename; Open Containing Folder; Export Compiled PDF / Print; Save and Exit / Exit.

## Edit

Undo / Redo; Cut / Copy / Paste; Select All / Duplicate Line or Selection / Toggle Comment; Find / Replace / Replace All / Go To Line.

## Build

Compile / Full Build / Stop Compile; Live Preview; TeX Engine; Diagnostics.

## Insert

- Structure: Section, Subsection, Subsubsection
- Text & Math: Bold, Emphasis, Inline Math, Display Math, Fraction
- Lists: Itemized List, Numbered List
- Objects: Figure, Table
- References: Citation, Reference, Label
- Command Library: Command Library, Add Custom Command, Import Commands, Export Commands

## View

- Document View: Source Only, Source + Print View, Print View Only
- Editor: Line Numbers, Word Wrap, Document Outline, Editing Field Theme
- Print View: Continuous Pages, Fit Width, Fit Page, Zoom Out, 100%, Zoom In
- Command Library: Left Sidebar, Right Sidebar, Floating Only
- Toolbar: Ribbon Toolbar, AppMenu Only

The direct `Command Library Position…` action remains on the Ribbon but is intentionally not duplicated in the AppMenu.

## Help

Documentation / Keyboard Shortcuts; GitHub Repository / Report an Issue; About.

No shortcuts, icons, action callbacks, check states, persistence or Ribbon geometry change in this release.
