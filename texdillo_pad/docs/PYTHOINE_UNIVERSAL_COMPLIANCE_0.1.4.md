# Texdillo Pad 0.1.4 — Pythoine Universal Technical Standards compliance record

This record applies the supplied Pythoine Universal Technical Standards Chunks 1–3 to the exact Texdillo Pad 0.1.4 source. It distinguishes source-contract evidence from native artifact evidence.

| Requirement | 0.1.4 status | Evidence / disposition |
|---|---|---|
| Canonical root `main.py` | CORRECTED IN 0.1.4 | Root launcher uses a deferred normal import of `texdillopad.app.main`; no `runpy.run_path()` or alternate source execution. |
| `portable_command == ["main.py"]` | COMPLIANT | Suite component manifest. |
| Dependency-free `--version` | COMPLIANT | Automated subprocess probes use `python3 -S`, foreign CWD and spaces/non-ASCII source paths; no GUI/config side effects. |
| Generic freezer analysis entry | SOURCE-COMPLIANT / NATIVE PENDING | Source architecture is directly analysable; actual generic PyInstaller Linux/Windows builds remain unexecuted here. |
| Runtime requirements | COMPLIANT | `texdillopad/requirements.txt` contains only `PyQt6>=6.8,<6.12`; build tools are not application runtime requirements. |
| Runtime resources | SOURCE-COMPLIANT / NATIVE PENDING | Application/package-relative resolver and `_MEIPASS` support retained; frozen/install completeness requires native artifacts. |
| Complete `SOURCE_MANIFEST.sha256` | COMPLIANT | Release gate enforces complete set/hash parity and rejects malformed, duplicate, absolute, escaping and ambiguous paths. |
| Component ID/name/version/publisher | COMPLIANT | `texdillopad`, `Texdillo Pad`, 0.1.4, `brunonlinespace`. |
| Linux `desktop_id` | CORRECTED IN 0.1.4 | `desktop_id` is `texdillopad`, matching `texdillopad.desktop`. |
| AppStream identity | PENDING SHARED/COORDINATED CONTRACT | No authoritative AppStream metadata existed in the audited source. 0.1.4 does not fabricate `appstream_id`. |
| Repository | COMPLIANT | `https://github.com/pythoine/texdillo-pad`. |
| External TeX executables | PENDING SHARED CONTRACT | Runtime uses `pdflatex`, `xelatex`, `lualatex`, `biber`, `bibtex`; the supplied standards require a common technology/capability declaration, but no final shared application schema is supplied. No Texdillo-specific schema is invented. |
| App-owned appearance/resources | SOURCE-COMPLIANT | No factory QSS, factory iconset, app-specific factory theme variable or application-local packaging tree. Existing logo, command icons and editor colour schemes remain application-owned. |
| Public README lock | COMPLIANT | Root README is checked against the locked 0.1.3 authority after normalising only the authorised version occurrence. |
| Generic PyInstaller Linux | PENDING NATIVE VALIDATION | Not built in this source-validation environment. |
| AppImage Fedora | PENDING NATIVE VALIDATION | Not built/launched here. |
| AppImage Linux Mint | PENDING NATIVE VALIDATION | Not built/launched here. |
| Windows OneFile / OneDir | PENDING NATIVE VALIDATION | Not built/launched on Windows here. |
| Flatpak | PENDING NATIVE VALIDATION WHERE SUPPORTED | No native Flatpak build/install/run evidence produced here. |
| Live native-appearance parity | PENDING NATIVE VALIDATION | Source shows application-owned appearance; Portable/package parity requires actual target artifacts. |

## Preserved identities and behaviour

0.1.4 does not rename the component, Python package, configuration namespace, desktop file, executable command, repository, artwork or supported document extensions. No icon artwork is changed. The editor, compiler pipeline, PDF view, Ribbon/AppMenu model, Command Library and user preference behaviour are outside this corrective scope.

## External executables

Texdillo Pad deliberately discovers these host tools at runtime: `pdflatex`, `xelatex`, `lualatex`, `biber`, and `bibtex`. Their future formal declaration belongs to a documented shared Pythoine technology/capability schema. Until that contract exists and is consumed generically, the absence of an invented application-only metadata field is intentional.

## Native evidence boundary

A passing source gate certifies only the application source contract. It does not certify a generic PyInstaller artifact, AppImage, Windows EXE or Flatpak. Those targets require actual builds, launches and functional comparison against the accepted baseline under the supplied standards.
