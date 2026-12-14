# Texdillo Pad 0.1.9 — component and Python package identity

0.1.9 separates three identities that had previously shared `texdillopad`.

| Role | 0.1.8 | 0.1.9 |
|---|---|---|
| Suite/component app ID | `texdillopad` | `texdillo-pad` |
| Python package/import namespace | `texdillopad` | `texdillo_pad` |
| Stable runtime identity | `texdillopad` | `texdillopad` |
| Linux desktop ID/file | `texdillopad` / `texdillopad.desktop` | unchanged |
| Executable | `texdillopad` | unchanged |
| Linux config | `~/.config/brunonlinespace/texdillopad/texdillopad.json` | unchanged |
| Windows config | `%APPDATA%\brunonlinespace\TexdilloPad\texdillopad.json` | unchanged |
| Repository | `https://github.com/pythoine/texdillo-pad` | unchanged |

The source package directory is now `texdillo_pad/`, and root `main.py` imports `texdillo_pad.app`. Generic frozen builds preserve package data under `_MEIPASS/texdillo_pad/`; the flattened `_MEIPASS/assets/` compatibility fallback remains. The old `texdillopad/` Python package directory is not shipped.

This release deliberately does not rename the executable, desktop file/icon name, configuration paths, command-collection extension/format or other compatibility-facing runtime identifiers.
