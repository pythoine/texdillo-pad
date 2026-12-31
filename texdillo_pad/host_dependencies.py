"""Discover host TeX executables and select an explicit native installation route.

No network access, package installation or process launch occurs on import or
during discovery. The GUI owns consent and process execution.
"""
from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

ENGINE_NAMES = ("pdflatex", "xelatex", "lualatex")
BIBLIOGRAPHY_NAMES = ("bibtex", "biber")
TOOL_NAMES = (*ENGINE_NAMES, *BIBLIOGRAPHY_NAMES)
TOOL_LABELS = dict(zip(TOOL_NAMES, ("pdfLaTeX", "XeLaTeX", "LuaLaTeX", "BibTeX", "Biber")))
MIKTEX_URL = "https://miktex.org/howto/install-miktex"
TEXLIVE_URL = "https://tug.org/texlive/"
DEBIAN_PACKAGES = ("texlive-latex-base", "texlive-latex-recommended", "texlive-xetex",
                   "texlive-luatex", "texlive-bibtex-extra", "biber")
FEDORA_PACKAGES = ("texlive-scheme-medium", "texlive-xetex", "texlive-luatex",
                   "texlive-bibtex", "texlive-biblatex", "biber")


def _windows_registry_paths() -> list[str]:
    """Read current PATH values without restarting or modifying the registry."""
    import winreg

    result = []
    for hive, key in (
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        (winreg.HKEY_CURRENT_USER, "Environment"),
    ):
        try:
            with winreg.OpenKey(hive, key) as handle:
                value, _kind = winreg.QueryValueEx(handle, "Path")
            if isinstance(value, str):
                result.extend(os.path.expandvars(value).split(os.pathsep))
        except OSError:
            continue
    return result


def _windows_known_paths() -> list[str]:
    result = []
    for variable, suffix in (
        ("LOCALAPPDATA", Path("Programs/MiKTeX/miktex/bin")),
        ("ProgramFiles", Path("MiKTeX/miktex/bin")),
        ("ProgramFiles(x86)", Path("MiKTeX/miktex/bin")),
    ):
        base = os.environ.get(variable)
        if base:
            root = Path(base) / suffix
            result.extend(str(root / arch) for arch in ("x64", "arm64"))
            result.append(str(root))
    drive = os.environ.get("SystemDrive", "C:") + os.sep
    root = Path(drive) / "texlive"
    try:
        years = sorted((folder for folder in root.iterdir()
                        if folder.name.isdigit() and len(folder.name) == 4), reverse=True)
    except OSError:
        years = []
    for year in years:
        result.extend(str(year / "bin" / arch) for arch in ("windows", "win32"))
    return result


def search_directories() -> tuple[str, ...]:
    """Process PATH first, then freshly installed Windows distribution paths."""
    paths = os.environ.get("PATH", "").split(os.pathsep)
    if sys.platform == "win32":
        paths.extend(_windows_registry_paths())
        paths.extend(_windows_known_paths())
    seen = set()
    result = []
    for raw in paths:
        value = raw.strip().strip('"')
        if not value or not os.path.isabs(value):
            continue
        key = os.path.normcase(os.path.normpath(value))
        if key not in seen:
            seen.add(key)
            result.append(value)
    return tuple(result)


def find_tools(names: tuple[str, ...] = TOOL_NAMES) -> dict[str, str]:
    """Find real executables without searching the document/current folder."""
    directories = search_directories()
    result = {}
    for name in names:
        for directory in directories:
            # Windows shutil.which on older Python can implicitly prepend CWD.
            # These native tools are .exe files; test the exact absolute path.
            if sys.platform == "win32":
                candidate = Path(directory) / (name + ".exe")
                try:
                    path = str(candidate) if candidate.is_file() else None
                except OSError:
                    path = None
            else:
                path = shutil.which(name, path=directory)
            if path:
                result[name] = path
                break
    return result


def runtime_path() -> str:
    return os.pathsep.join(search_directories())


def _os_release() -> dict[str, str]:
    try:
        return dict(os.freedesktop_os_release())
    except (AttributeError, OSError):
        return {}


def _system_executable(name: str) -> str | None:
    # Never resolve a privileged package manager from a document or user PATH.
    for directory in ("/usr/bin", "/bin"):
        path = shutil.which(name, path=directory)
        if path:
            return path
    return None


def _winget() -> str | None:
    base = os.environ.get("LOCALAPPDATA")
    if base:
        candidate = Path(base) / "Microsoft/WindowsApps/winget.exe"
        try:
            if candidate.is_file():
                return str(candidate)
        except OSError:
            pass
    # WinGet can also be available as a normal executable on PATH.
    return find_tools(("winget",)).get("winget")


@dataclass(frozen=True)
class InstallPlan:
    distribution: str
    program: str | None
    arguments: tuple[str, ...]
    description: str
    help_url: str
    packages: tuple[str, ...] = ()


def installation_plan() -> InstallPlan:
    """Fixed package identities; never construct a shell command from input."""
    if sys.platform == "win32":
        console = find_tools(("miktex-console",)).get("miktex-console")
        if console:
            return InstallPlan("MiKTeX Console", console, (),
                               "Manage the installed MiKTeX distribution. Check for updates, "
                               "enable installation of missing packages, and install Biber if needed. "
                               "Close MiKTeX Console when finished.",
                               "https://miktex.org/howto/miktex-console")
        program = _winget()
        return InstallPlan(
            "MiKTeX", program,
            ("install", "--id", "MiKTeX.MiKTeX", "--exact", "--source", "winget",
             "--interactive", "--disable-interactivity"),
            "Install MiKTeX using Windows Package Manager. Complete the MiKTeX installer "
            "and enable installation of missing packages. Use MiKTeX Console if Biber is missing. If WinGet is unavailable or "
            "cannot complete the installation, use the official installer.",
            MIKTEX_URL,
        )
    if sys.platform.startswith("linux"):
        info = _os_release()
        family = {info.get("ID", ""), *info.get("ID_LIKE", "").split()}
        if "fedora" in family:
            manager, packages = "dnf", FEDORA_PACKAGES
        elif family & {"debian", "ubuntu"}:
            manager, packages = "apt-get", DEBIAN_PACKAGES
        else:
            return InstallPlan("TeX Live", None, (),
                               "Install TeX Live using your distribution's software manager. "
                               "Include the three LaTeX engines, BibTeX and Biber; then refresh.",
                               TEXLIVE_URL)
        executable = _system_executable(manager)
        elevated = os.geteuid() == 0
        authorization = _system_executable("pkexec") if not elevated else None
        program = executable if elevated else authorization if executable else None
        args = ("install", "-y", *packages)
        if not elevated and program and executable:
            args = (executable, *args)
        return InstallPlan("TeX Live", program, args,
                           f"Install TeX Live and bibliography tools through {manager}. "
                           "Your system may ask for administrator authentication. "
                           "If installation is unavailable, use your software manager "
                           "to install the listed packages and then refresh.",
                           TEXLIVE_URL, packages)
    return InstallPlan("TeX distribution", None, (),
                       "Install a TeX distribution for your operating system, then refresh.",
                       TEXLIVE_URL)


def installer_environment() -> dict[str, str]:
    """Launch native package tools outside bundled Python/Qt library paths."""
    env = dict(os.environ)
    if not sys.platform.startswith("linux"):
        env["PATH"] = runtime_path()
        return env
    for key in ("LD_LIBRARY_PATH", "LD_PRELOAD", "PYTHONHOME", "PYTHONPATH", "QT_PLUGIN_PATH",
                "QT_QPA_PLATFORM_PLUGIN_PATH", "QML_IMPORT_PATH", "QML2_IMPORT_PATH",
                "GCONV_PATH", "APPIMAGE", "APPDIR"):
        env.pop(key, None)
    # Use the host system's search path, not the AppImage's bundled programs.
    env["PATH"] = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
    return env
