#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
pkg = root / "texdillopad"
errors: list[str] = []


def need(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


init = text(pkg / "__init__.py")
app = text(pkg / "app.py")
compiler = text(pkg / "compiler.py")
file_io = text(pkg / "file_io.py")
preview = text(pkg / "pdf_preview.py")
preferences = text(pkg / "preferences.py")
command_io = text(pkg / "command_io.py")
code_editor = text(pkg / "code_editor.py")
latex_commands = text(pkg / "latex_commands.py")
utf16 = text(pkg / "utf16_positions.py")
runtime_paths = text(pkg / "runtime_paths.py")
public_readme = text(root / "README.md")

# Identity and root contract.
need('APP_VERSION = "0.1.1"' in init, "version identity mismatch")
need(
    {p.name for p in root.iterdir()} == {"README.md", "main.py", "suite-pythoine-component.json", "texdillopad"},
    "source root must contain only README.md, main.py, suite-pythoine-component.json and texdillopad/",
)
need("Friendly. Fast. Focused." in app, "Pad-family slogan mismatch")
need("QKeySequence" in app.split("from PyQt6.QtGui import", 1)[1].split("\n", 1)[0], "QKeySequence startup fix regressed")
need("QPdfDocument" in preview and "QPdfView" in preview, "Qt PDF preview dependency missing")
need("from PyQt6.QtPrintSupport import QPrintDialog, QPrinter" in app, "print dependency missing")
need("-no-shell-escape" in compiler, "safe TeX shell-escape policy regressed")
need('ENGINE_NAMES = ("pdflatex", "xelatex", "lualatex")' in compiler, "TeX engine contract mismatch")
need('SUPPORTED_SUFFIXES = (".tex", ".sty", ".cls", ".bib")' in file_io, "canonical source suffix contract mismatch")

# Established UI and prior audit-closure contracts.
for term in (
    "RIBBON_BUTTON_SIZE = 52",
    "RIBBON_ICON_SIZE = 32",
    "Source + Print View",
    "Command Library",
    'new_page("Insert")',
    "def _build_menus(self)",
    "bar.setVisible(True)",
    "dialog.setModal(False)",
    '"toolbar_mode": "ribbon"',
    "AppMenu Only",
    'self.toolbar_menu = self.view_menu.addMenu("Toolbar")',
    "self.ribbon.setVisible(ribbon_visible)",
    "grid.addWidget(control, 0, target_column",
    "ScrollBarAsNeeded",
):
    need(term in (app + preferences), f"established UI/state contract missing: {term}")
need("grid.addWidget(control, row, col" not in app, "two-row Ribbon placement returned")
need("bar.setNativeMenuBar(False)" not in app, "Plasma/global-menu behavior regressed")
need((pkg / "preferences.py").is_file(), "shared preference store module missing")
for term in ("class PreferenceStore", "get_preference_store", "custom_baseline", "favourites_baseline", "os.replace"):
    need(term in preferences, f"0.0.7 preference persistence contract missing: {term}")
need("list(merged.values())[:MAX_CUSTOM_COMMANDS]" not in app, "silent Command Library merge truncation returned")
need("def plan_command_import" in command_io and "No commands were imported." in command_io, "transactional command import planner missing")
for term in ("Save Version As…", "Recreate Original", "Original File Missing", "backing_file_status"):
    need(term in app, f"0.0.7 missing-backing-file guard missing: {term}")

# 0.0.8 editor correctness.
need((pkg / "utf16_positions.py").is_file(), "UTF-16 helper module missing")
for term in ("def utf16_length", "def python_index_to_utf16", "def utf16_index_to_python", "utf-16-le"):
    need(term in utf16, f"UTF-16 helper contract missing: {term}")
need("python_index_to_utf16" in code_editor and "utf16_index_to_python" in code_editor, "editor does not use canonical UTF-16 helpers")
need("python_index_to_utf16" in app and "utf16_index_to_python" in app, "application cursor/status paths do not use canonical UTF-16 helpers")
need('self.replace_all_action = self._action("Replace All…"' in app, "separate Replace All action missing")
replace_region = app.split("def replace_text(self)", 1)[1].split("def go_to_line(self)", 1)[0] if "def replace_text(self)" in app and "def go_to_line(self)" in app else ""
need(".setPlainText(" not in replace_region, "Replace/Replace All must not rebuild the document with setPlainText")
need("def render_cursor_template" in latex_commands, "marker-based insertion renderer missing")
for label in ("Fraction", "Itemized List", "Numbered List"):
    need(f'self.{"fraction" if label=="Fraction" else "itemize" if label=="Itemized List" else "enumerate"}_action = self._action("{label}", lambda: self.insert_template' in app, f"{label} marker-template action missing")

# 0.0.9 packaging decoupling.
need(not (pkg / "packaging").exists(), "application-local packaging/ directory must be absent")
need(not (pkg / "portable").exists(), "application-local portable packaging helper directory must be absent")
for path in pkg.rglob("*"):
    if not path.is_file():
        continue
    rel = path.relative_to(root).as_posix()
    lower = path.name.lower()
    if lower.endswith(".spec") or "build-appimage" in lower or "pyinstaller" in rel.lower():
        errors.append(f"application-local packaging/build artifact remains: {rel}")
need("TEXDILLOPAD_APPIMAGE_THEME" not in app, "obsolete AppImage-specific theme override remains")
need(' / "packaging" / ' not in app and '"packaging"' not in runtime_paths, "runtime still depends on deleted packaging tree")
need("Platform packaging is administered centrally" in public_readme, "central packaging policy missing from public README")
need("not included in the Texdillo Pad source tree" in public_readme, "public README does not state packaging absence")

# 0.0.9 compiler retention and documentation resolution.
need((pkg / "build_cleanup.py").is_file(), "compiler build-cleanup helper missing")
build_cleanup = text(pkg / "build_cleanup.py")
need("def prune_build_generations" in build_cleanup and 'glob("build-*")' in build_cleanup, "build generation pruning helper incomplete")
need("prune_build_generations(self._root, keep=3)" in compiler, "compiler finalisation does not prune to newest three")
emit_region = compiler.split("def _emit_finished", 1)[1].split("@staticmethod", 1)[0] if "def _emit_finished" in compiler else ""
need("prune_build_generations" in emit_region, "pruning is not in common completion path")
need("self._finish_emitted" in compiler, "compiler completion de-duplication guard missing")
for term in ("def documentation_candidates", "def find_documentation", '"share" / "doc" / APP_ID / "README.md"', "def documentation_path"):
    need(term in runtime_paths, f"packaging-independent documentation resolver missing: {term}")
need("self.paths.documentation_path()" in app, "Help → Documentation does not use runtime resolver")

# 0.1.0 interface completeness retained; 0.1.1 closes test effectiveness.
for term in (
    'self.engine_menu = self.build_menu.addMenu("TeX Engine")',
    'self.engine_action_group.setExclusive(True)',
    'def set_engine(self, engine: str, *, save: bool = True, schedule: bool = True)',
    'self.set_engine(self.preferences.get("engine", "pdflatex"), save=False, schedule=False)',
    'engine = self.preferences.get("engine", "pdflatex")',
    'def shortcut_rows(self)',
    'self.findChildren(QAction)',
    'texdillopad_menu_group',
):
    need(term in app, f"0.1.1 interface-completeness contract missing: {term}")
shortcut_region = app.split("def shortcut_rows(self)", 1)[1].split("def show_about(self)", 1)[0] if "def shortcut_rows(self)" in app and "def show_about(self)" in app else ""
need('rows = [' not in shortcut_region, "Keyboard Shortcuts returned to a manual row list")
need('("File", self.new_action)' not in shortcut_region, "manual shortcut catalogue returned")
need((pkg / "tests/test_interface_qt.py").is_file(), "bundled off-screen Qt interface regression suite missing")
need((pkg / "tests/test_qa_closure_qt.py").is_file(), "0.1.1 behavioural Qt QA-closure suite missing")
need((pkg / "tests/test_interface_contracts.py").is_file(), "interface source-contract regression suite missing")
need((pkg / "qa/canonical_validate.py").is_file(), "mandatory canonical Qt validation runner missing")
need((pkg / "docs/AUDIT_CLOSURE_0.1.0.md").is_file(), "historical 0.1.0 closure snapshot missing")
need((pkg / "docs/AUDIT_CLOSURE_0.1.1.md").is_file(), "0.1.1 final audit/test-closure record missing")
closure_011 = text(pkg / "docs/AUDIT_CLOSURE_0.1.1.md") if (pkg / "docs/AUDIT_CLOSURE_0.1.1.md").is_file() else ""
for term in (
    "Package-specific Ribbon QSS omitted the Insert page",
    "0.1.1 actual Save-path Qt tests",
    "mandatory zero-skip canonical Qt validation",
    "implementation-closed by 0.1.0",
):
    need(term in closure_011, f"0.1.1 closure record incomplete: {term}")
canonical = text(pkg / "qa/canonical_validate.py") if (pkg / "qa/canonical_validate.py").is_file() else ""
for term in ("require_qt", "canonical release validation permits no skipped tests", "Qt off-screen functional tests", "CANONICAL VALIDATION: PASS"):
    need(term in canonical, f"canonical validation contract missing: {term}")
need("Texdillo Pad 0.1.1 should be considered **young, experimental software**" in public_readme, "0.1.1 experimental caveat missing")
need("Build → TeX Engine" in public_readme, "public README does not document AppMenu TeX-engine access")
need("generated from the live shortcut-bearing application actions" in public_readme, "public README does not document live-action shortcut discovery")
need("zero skipped Qt tests" in public_readme, "public README does not state mandatory zero-skip canonical Qt validation")

need("def _missing_backing_choice(self, original: Path) -> str" in app, "testable missing-backing decision boundary missing")
need("def should_start_touch_pan" in app, "testable Ribbon touch-pan policy helper missing")

# Source runtime dependencies only.
runtime_req = pkg / "requirements.txt"
need(runtime_req.is_file(), "missing runtime requirements")
if runtime_req.is_file():
    active = [line.strip() for line in text(runtime_req).splitlines() if line.strip() and not line.lstrip().startswith("#")]
    need(active == ["PyQt6>=6.8,<6.12"], f"unexpected runtime requirements: {active!r}")

# Suite Pythoine routing must match runtime support.
cm_path = root / "suite-pythoine-component.json"
need(cm_path.is_file(), "missing Suite Pythoine component manifest")
if cm_path.is_file():
    cm = json.loads(text(cm_path))
    expected = {
        "id": "texdillopad",
        "name": "Texdillo Pad",
        "version": "0.1.1",
        "component_kind": "editor",
        "extensions": [".tex", ".sty", ".cls", ".bib"],
        "portable_command": ["main.py"],
        "desktop_id": "io.github.brunonlinespace.TexdilloPad",
        "publisher_id": "brunonlinespace",
        "repository": "https://github.com/brunonlinespace/texdillopad",
        "tagline": "Friendly. Fast. Focused.",
        "capabilities": {"routing": True, "open": True, "create": True},
    }
    for key, value in expected.items():
        need(cm.get(key) == value, f"Suite manifest mismatch for {key}: {cm.get(key)!r} != {value!r}")

# App-owned icon/desktop identity remains.
command_root = pkg / "assets/icons/commands"
for variant in ("light", "dark"):
    icons = sorted((command_root / variant).glob("*.png")) if (command_root / variant).is_dir() else []
    need(len(icons) >= 61, f"{variant} command icon family incomplete: {len(icons)}")
need((pkg / "assets/icons/texdillopad.png").is_file(), "application logo missing")
desktop = pkg / "assets/texdillopad.desktop"
need(desktop.is_file(), "canonical application desktop metadata missing")
if desktop.is_file():
    d = text(desktop)
    need("Exec=texdillopad %F" in d, "desktop Exec mismatch")
    need("Icon=texdillopad" in d, "desktop icon mismatch")

# Generated/source debris is forbidden, not ignored.
for path in root.rglob("*"):
    rel = path.relative_to(root).as_posix()
    parts = set(path.parts)
    if "__pycache__" in parts or path.suffix in {".pyc", ".pyo"}:
        errors.append(f"generated Python cache shipped: {rel}")
    if path.is_dir() and path.name in {"build", "dist"}:
        errors.append(f"generated build directory shipped: {rel}")

# Manifest must inventory every shipped file except itself.
manifest = pkg / "SOURCE_MANIFEST.sha256"
need(manifest.is_file(), "source manifest missing")
if manifest.is_file():
    expected: dict[str, str] = {}
    for line in text(manifest).splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        expected[rel] = digest
    actual: dict[str, str] = {}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel == "texdillopad/SOURCE_MANIFEST.sha256":
            continue
        actual[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    need(set(expected) == set(actual), "source manifest file list mismatch")
    for rel, digest in actual.items():
        need(expected.get(rel) == digest, f"source manifest hash mismatch: {rel}")

# Public truthfulness.
need("has not yet been extensively tested" in public_readme, "public README limited-testing notice missing")
need("centrally produced package validation still require testing" in public_readme, "public README package-validation caveat missing")
need("Building the AppImage" not in public_readme, "obsolete in-tree AppImage build instructions remain")

# Syntax all Python sources without importing GUI dependencies.
for path in root.rglob("*.py"):
    rel = path.relative_to(root).as_posix()
    try:
        compile(text(path), str(path), "exec")
    except Exception as exc:
        errors.append(f"Python syntax failure in {rel}: {exc}")

if errors:
    print("RELEASE CHECK: FAIL")
    for error in errors:
        print(" -", error)
    raise SystemExit(1)
print("RELEASE CHECK: PASS")
