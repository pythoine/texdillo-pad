# Texdillo Pad 0.2.1 feature matrix

| Area | 0.2.1 status |
|---|---|
| Source formats | `.tex`, `.sty`, `.cls`, `.bib` |
| Compile engines | pdfLaTeX, XeLaTeX, LuaLaTeX from host `PATH` |
| PDF print view | Qt PDF source/preview split with resident QPdfView + overlay placeholder; Source Only / Source + Print View / Print View Only |
| Ribbon | File / Home / Insert / View / Help; single horizontal command row with overflow scrolling |
| AppMenu | Native File / Edit / Build / Insert / View / Help retained; commands grouped with semantic submenus and separators |
| Toolbar modes | Persistent Ribbon Toolbar / AppMenu Only |
| Engine control | Ribbon combo plus Build → TeX Engine submenu, synchronised bidirectionally |
| Keyboard Shortcuts | Generated from the live shortcut-bearing QAction registry |
| Command Library | Alphabetical compact Left/Right insertion sidebar; alphabetical full tabbed floating manager; context-aware Favourites/All default; placement-aware Ctrl+L; remembered sidebar width |
| State/file safety | 0.0.7 shared preference persistence, transactional command import, missing-backing-file recovery |
| Unicode/editor correctness | 0.0.8 UTF-16 position conversion, one-match Replace, Replace All, deterministic insertion carets |
| Compiler retention | 0.0.9 common-path pruning to newest three build generations |
| Packaging ownership | Central administration; no AppImage/Windows/PyInstaller builders in this source tree |
| Universal entry point | Root `main.py`; normal callable import; dependency-free `--version` |
| Component/app ID | `texdillo-pad` |
| Python package | `texdillo_pad` |
| Stable runtime ID | `texdillopad` (executable/config/document compatibility) |
| Linux desktop ID | `texdillopad` (matches `texdillopad.desktop`) |
| AppStream ID | Pending authoritative/coordinated metadata adoption; not fabricated in 0.1.4 |
| Branding | Approved transparent Texdillo tuxedo-armadillo black-notebook logo; 68+68 action-specific monochrome command icons |
| Status | Experimental; not extensively tested across real-world LaTeX projects or live touchscreen/desktop environments |
| QA closure | Canonical validator requires PyQt6/QtPdf and zero skipped Qt tests; behavioural coverage for original audit findings |

## Deferred beyond 0.2.1

SyncTeX navigation, project/workspace management, master-document selection, completion databases and other new feature work remain outside this audit-closure milestone.
