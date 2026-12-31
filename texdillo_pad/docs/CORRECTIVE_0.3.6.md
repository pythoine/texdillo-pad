# Texdillo Pad 0.3.6 — Usability Corrective

Parent: issued 0.3.5, SHA-256 `3a19ee14f24b9ef1d226ee9373008aea5040aa25159699601c27f97271f0cb7c`.

## Approved scope

- Make unavailable host TeX tools visible before the user attempts compilation.
- Offer installation and verification from inside Texdillo Pad, while keeping the distribution external.
- Make the local AppMenu and Ribbon mutually exclusive; retain the Qt-native/global menu where the platform actually exports one.
- Save/restore the existing toolbar-mode preference. Keep shortcuts active when the local bar and off-tab Ribbon buttons are hidden.
- Do not change PDF presentation, output, retirement/leases, Diagnostics, editing, Library, source IO, compiler pipeline, bibliography requirements or shell-escape policy.

## User workflow

1. If tools are missing, the status bar supplies an **Install TeX Tools…** or **Missing TeX Tools…** button. The Build group on the Home Ribbon, Help Ribbon, native Build and Help menus also expose **Runtime Dependencies…**.
2. The dialog lists pdfLaTeX, XeLaTeX, LuaLaTeX, BibTeX and Biber independently, with discovered executable paths. Missing engines have a warning icon in the Ribbon selector and an explicit label in the native Build menu. The selected preference is not silently changed. Manual Compile/Full Build with a missing selected engine opens the dialog instead of attempting compilation; live builds wait for discovery. Source editing does not require TeX.
3. **Install TeX Tools…** requests approval and then launches the supported native installer. Windows uses WinGet's exact MiKTeX package; complete the native interactive installer, allow missing-package installation in MiKTeX's settings, and use MiKTeX Console for missing components such as Biber. An existing MiKTeX installation is managed through its own Console. If WinGet is missing or fails, the official Installation Guide remains available.
4. On Debian/Ubuntu derivatives and Fedora-family Linux, the dialog requests native package installation through the system's apt-get or dnf and PolicyKit authentication (unless already running as root). The exact packages are shown. No sudo password is collected by Texdillo, no shell command is assembled, and no installation runs automatically. If a supported package manager/PolicyKit is missing or the distribution is not recognised, use the official guide or your software manager; then refresh. Immutable distributions are not automatically supported.
5. The dialog re-discovers tools and runs verification immediately after the native installer exits, including on unsuccessful exit. **Refresh & Verify** can also be used after separately installing tools. The three LaTeX engines compile an independent, minimal private test document with shell escape disabled; a successful exit must also produce a PDF signature. BibTeX and Biber run version probes. Each verification has a two-minute timeout; it can be stopped without terminating an active system installation. Missing tools and failed verifications remain explicit. This is a basic toolchain check, not proof that all packages required by arbitrary documents are present.
6. On Windows the current system/user registry PATH and standard MiKTeX/TeX Live locations are checked in addition to inherited PATH, without rewriting machine/user environment variables or requiring a Texdillo restart. Compiler subprocesses receive the same refreshed search path. Unix uses absolute host PATH entries. Existing custom installs can be exposed via the normal host PATH.
7. On a local menu desktop, Ribbon mode hides the menu bar; View → Toolbar → Ribbon Toolbar restores the Ribbon from AppMenu Only. Native/global-menu export is not forcibly disabled. User preferences use the existing transaction store.

## Non-goals and validation limits

No embedded TeX distribution, external installer downloads by the application itself, application-owned packaging/build folders, new trust prompts for source documents, or dark PDF preview. The version-only locked public README remains unchanged in substance; this corrective record describes the new installer assistance, not a bundled TeX distribution. Native Windows WinGet/MiKTeX and Linux privileged package-manager transactions must be tested on those hosts; offscreen tests use simulated installation and actual QProcess completion, not privileged installation. KDE Plasma global-menu export must be confirmed on a real desktop. Known inherited native PDF/Diagnostics issues remain outside this corrective.

Official installation references:
- Windows: https://miktex.org/howto/install-miktex and https://miktex.org/howto/miktex-console
- WinGet: https://learn.microsoft.com/windows/package-manager/winget/install
- TeX Live: https://tug.org/texlive/
