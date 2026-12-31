#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from texdillo_pad.qa.manifest_contract import verify_source_manifest
from texdillo_pad.qa.readme_lock import verify_public_readme

root = Path(__file__).resolve().parents[2]
pkg = root / "texdillo_pad"
errors: list[str] = []


def need(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


init = text(pkg / "__init__.py")
main_window = text(pkg / "app.py")
help_source = text(pkg / "help_dialogs.py")
library_widgets = text(pkg / "library_widgets.py")
library_controller = text(pkg / "library_controller.py")
document_controller = text(pkg / "document_controller.py")
app = "\n".join((main_window, help_source, library_widgets, library_controller, document_controller, text(pkg / "dialog_helpers.py")))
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
launcher = text(root / "main.py")

# Identity and root contract.
need('APP_VERSION = "0.3.6"' in init, "version identity mismatch")
need('APP_ID = "texdillo-pad"' in init, "component/app ID mismatch")
need('PYTHON_PACKAGE = "texdillo_pad"' in init, "Python package identity mismatch")
need('RUNTIME_ID = "texdillopad"' in init, "stable runtime identity mismatch")
need(not (root / "texdillopad").exists(), "legacy Python package directory must be absent")
need(
    {p.name for p in root.iterdir()} == {"README.md", "LICENSE", "main.py", "suite-pythoine-component.json", "texdillo_pad"},
    "source root must contain only README.md, LICENSE, main.py, suite-pythoine-component.json and texdillo_pad/",
)
need((root / "LICENSE").is_file(), "root LICENSE missing")
need(not (pkg / "LICENSE").exists(), "LICENSE must not remain inside the Python package")
need("Friendly. Fast. Focused." in app, "Pad-family slogan mismatch")
need('"icon": "texdillo_pad/assets/icons/texdillopad.png"' in text(root / "suite-pythoine-component.json"), "Suite icon path must use the current Python package directory")
for path in root.rglob("*.py"):
    source = text(path)
    need("from " + "texdillopad" not in source and "import " + "texdillopad" not in source, f"legacy Python import namespace remains: {path.relative_to(root).as_posix()}")

# Pythoine Universal canonical entry point and locked public README.
need("runpy" not in launcher, "canonical main.py must not execute app.py through runpy")
need("from texdillo_pad.app import main as application_main" in launcher, "canonical main.py must use a normal callable application import")
need("return application_main()" in launcher, "canonical main.py must return the application entry result")
need((root / "main.py").stat().st_mode & 0o111 != 0, "root main.py must retain an executable bit")
for error in verify_public_readme(public_readme):
    errors.append(error)
version_probe = subprocess.run(
    [sys.executable, "-S", str(root / "main.py"), "--version"],
    cwd=root.parent,
    text=True,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    env={**__import__("os").environ, "PYTHONDONTWRITEBYTECODE": "1"},
)
need(version_probe.returncode == 0, f"dependency-free version probe failed: {version_probe.stderr.strip()}")
need(version_probe.stdout == "Texdillo Pad 0.3.6\n", f"dependency-free version output mismatch: {version_probe.stdout!r}")
need(version_probe.stderr == "", f"dependency-free version probe wrote stderr: {version_probe.stderr!r}")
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
for term in ("def documentation_candidates", "def find_documentation", '"share" / "doc" / RUNTIME_ID / "README.md"', "def documentation_path"):
    need(term in runtime_paths, f"packaging-independent documentation resolver missing: {term}")
need("self.paths.documentation_path()" in app, "Help → Documentation does not use runtime resolver")

# 0.1.7 package-relative resource resolution.
for term in ("def _resource_root", 'frozen / PYTHON_PACKAGE', 'candidate / "assets"', "def command_icon_path"):
    need(term in runtime_paths, f"0.1.7 resource-resolution contract missing: {term}")
need('getattr(sys, "_MEIPASS", None)' in runtime_paths, "legacy frozen-layout compatibility fallback missing")
need('return command_icon_path(self.paths.package_root, self._command_icon_variant(), icon_key)' in app, "command icons do not use canonical package-root resolver")
need((pkg / "docs/RESOURCE_RESOLUTION_0.1.7.md").is_file(), "0.1.7 resource-resolution record missing")
need((pkg / "tests/test_resource_resolution.py").is_file(), "0.1.7 resource-resolution regression tests missing")

# 0.1.0 interface completeness and 0.1.2 test-effectiveness closure retained; 0.1.3 public-documentation reconciliation retained.
for term in (
    'self.engine_menu = self.build_menu.addMenu("TeX Engine")',
    'self.engine_action_group.setExclusive(True)',
    'def set_engine(self, engine: str, *, save: bool = True, schedule: bool = True)',
    'self.set_engine(self.preferences.get("engine", "pdflatex"), save=False, schedule=False)',
    'engine = self.preferences.get("engine", "pdflatex")',
    'def _shortcut_catalog(self)',
    'def shortcut_rows(self)',
    'def show_shortcuts(self)',
    'QTableWidget',
    'shortcut_query_matches',
):
    need(term in app, f"retained interface-completeness contract missing: {term}")
shortcut_region = help_source.split("def shortcut_rows(self)", 1)[1].split("def show_about(self)", 1)[0]
need('("File", self.new_action)' not in shortcut_region, "manual shortcut catalogue returned")
need((pkg / "tests/test_interface_qt.py").is_file(), "bundled off-screen Qt interface regression suite missing")
need((pkg / "tests/test_qa_closure_qt.py").is_file(), "retained behavioural Qt QA-closure suite missing")
need((pkg / "tests/test_interface_contracts.py").is_file(), "interface source-contract regression suite missing")
need((pkg / "qa/canonical_validate.py").is_file(), "mandatory canonical Qt validation runner missing")
need((pkg / "docs/AUDIT_CLOSURE_0.1.0.md").is_file(), "historical 0.1.0 closure snapshot missing")
need((pkg / "docs/AUDIT_CLOSURE_0.1.2.md").is_file(), "0.1.2 final audit/test-closure record missing")
need((pkg / "docs/PUBLIC_README_0.1.2_ARCHIVE.md").is_file(), "archived 0.1.2 public README missing")
need((pkg / "docs/PUBLIC_README_RECONCILIATION_0.1.3.md").is_file(), "0.1.3 public README reconciliation record missing")
need((pkg / "docs/PYTHOINE_UNIVERSAL_COMPLIANCE_0.1.4.md").is_file(), "0.1.4 universal-standards compliance record missing")
need((pkg / "docs/COMMAND_ICON_FAMILY_0.1.5.md").is_file(), "0.1.5 command-icon inventory record missing")
need((pkg / "docs/APPMENU_ORGANISATION_0.1.6.md").is_file(), "0.1.6 AppMenu organisation record missing")
closure_011 = text(pkg / "docs/AUDIT_CLOSURE_0.1.2.md") if (pkg / "docs/AUDIT_CLOSURE_0.1.2.md").is_file() else ""
for term in (
    "Package-specific Ribbon QSS omitted the Insert page",
    "0.1.2 actual Save-path Qt tests",
    "mandatory zero-skip canonical Qt validation",
    "implementation-closed by 0.1.0",
):
    need(term in closure_011, f"0.1.2 closure record incomplete: {term}")
canonical = text(pkg / "qa/canonical_validate.py") if (pkg / "qa/canonical_validate.py").is_file() else ""
for term in ("require_qt", "canonical release validation permits no skipped tests", "Qt off-screen functional tests", "CANONICAL VALIDATION: PASS"):
    need(term in canonical, f"canonical validation contract missing: {term}")
need("Texdillo Pad is still early-stage software" not in public_readme, "removed early-stage README disclaimer returned")
need("## Testing status and known maturity" not in public_readme, "removed README maturity-disclaimer section returned")
need("Build → TeX Engine" in public_readme, "public README does not document AppMenu TeX-engine access")
need("generated from the live shortcut-bearing application actions" in public_readme, "public README does not document live-action shortcut discovery")
# 0.1.8 corrective contracts.
for term in (
    'GITHUB_URL = "https://github.com/pythoine/texdillo-pad"',
    'PUBLISHER_GITHUB_URL = "https://github.com/brunonlinespace/"',
    '<b>Configuration:</b>',
    'Bruno Machado (<a href=',
    'def _shortcut_catalog(self)',
    'Search commands or shortcuts',
    'shortcut_query_matches',
    'QTableWidget',
):
    need(term in app, f"0.1.8 corrective contract missing: {term}")
need('probe.render(pixmap)' not in app, "unsafe hidden QToolButton.render() startup probe returned")
need('package_root / "README.md"' not in runtime_paths, "F1 documentation must not prefer package-internal README")
need('package_root.parent / "README.md"' in runtime_paths, "F1 public root README resolver missing")
need("https://raw.githubusercontent.com/pythoine/.github/main/screenshots/texdillo-pad/screenshot-texdillo-pad.png" in public_readme, "authorised Texdillo screenshot missing from public README")
for term in (
    "- Texdillo Pad: <https://github.com/pythoine/texdillo-pad>",
    "- Issues: <https://github.com/pythoine/texdillo-pad/issues>",
    "- Suite Pythoine: <https://github.com/pythoine/suite>",
    "- Publisher: <https://github.com/brunonlinespace/>",
):
    need(term in public_readme, f"authorised public README Links entry missing: {term}")
need("GitHub profile:" not in public_readme, "obsolete GitHub profile Links label remains")

# 0.1.9 component/Python-package identity separation.
need((pkg / "docs/IDENTITY_PACKAGE_0.1.9.md").is_file(), "0.1.9 identity/package record missing")
need((pkg / "tests/test_identity_package_019.py").is_file(), "0.1.9 identity/package regression tests missing")
for term in (
    'APP_ID = "texdillo-pad"',
    'PYTHON_PACKAGE = "texdillo_pad"',
    'RUNTIME_ID = "texdillopad"',
):
    need(term in init, f"0.1.9 identity contract missing: {term}")
need('frozen / PYTHON_PACKAGE' in runtime_paths, "frozen package-preserving lookup must use Python package name")
need('base / ORGANIZATION_NAME / RUNTIME_ID' in runtime_paths, "Linux config root must retain stable runtime identity")
need('config_path=config_root / f"{RUNTIME_ID}.json"' in runtime_paths, "config filename must retain stable runtime identity")
need('COMMAND_COLLECTION_FORMAT = "texdillopad-command-collection"' in command_io, "command collection compatibility identity changed")

need("def _missing_backing_choice(self, original: Path) -> str" in app, "testable missing-backing decision boundary missing")
need("def should_start_touch_pan" in app, "testable Ribbon touch-pan policy helper missing")

# 0.1.6 AppMenu organisation: keep six top-level menus and group existing actions semantically.
for term in (
    'self.file_menu = bar.addMenu("&File")',
    'self.edit_menu = bar.addMenu("&Edit")',
    'self.build_menu = bar.addMenu("&Build")',
    'self.insert_menu = bar.addMenu("&Insert")',
    'self.view_menu = bar.addMenu("&View")',
    'self.help_menu = bar.addMenu("&Help")',
    'self.insert_structure_menu = self.insert_menu.addMenu("Structure")',
    'self.insert_text_math_menu = self.insert_menu.addMenu("Text && Math")',
    'self.insert_lists_menu = self.insert_menu.addMenu("Lists")',
    'self.insert_objects_menu = self.insert_menu.addMenu("Objects")',
    'self.insert_references_menu = self.insert_menu.addMenu("References")',
    'self.insert_library_menu = self.insert_menu.addMenu("Command Library")',
    'self.document_view_menu = self.view_menu.addMenu("Document View")',
    'self.editor_view_menu = self.view_menu.addMenu("Editor")',
    'self.print_view_menu = self.view_menu.addMenu("Print View")',
    'self.library_sidebar_menu = self.view_menu.addMenu("Command Library")',
    'self.toolbar_menu = self.view_menu.addMenu("Toolbar")',
):
    need(term in app, f"0.1.6 AppMenu organisation contract missing: {term}")
menu_region = app.split("def _build_menus(self) -> None:", 1)[1].split("def _build_ribbon(self) -> None:", 1)[0]
need("self.view_menu.addAction(self.library_position_action)" not in menu_region, "redundant direct Command Library Position action returned to View menu")
need("self.library_position_action" not in menu_region, "Command Library Position should remain Ribbon-only in 0.1.6 AppMenu")

# 0.2.1 Pad-family Command Library UX parity and root licence contract.
for term in (
    'sidebar_mode: bool = False',
    'self.category_combo = QComboBox(self)',
    'self.close_sidebar_button.setText("×")',
    'self.close_sidebar_button.clicked.connect(self.window.close_command_library_sidebar)',
    'if not self.sidebar_mode:',
    'def _has_current_language_favourites(self)',
    'return "Favourites" if self._has_current_language_favourites() else "All"',
    'self.command_library_action = self._action("Command Library…", self.toggle_command_library_visibility, "Ctrl+L"',
    'self.command_library_sidebar = CommandLibraryPanel(self, sidebar_mode=True)',
    'def close_command_library_sidebar(self)',
    'def set_command_library_sidebar_hidden(self, hidden: bool)',
    'def _command_library_splitter_moved(self, _position: int, _index: int)',
    'command_library_sidebar_width',
):
    need(term in app + preferences, f"0.2.1 Command Library parity contract missing: {term}")
close_region = app.split("def close_command_library_sidebar(self)", 1)[1].split("def set_command_library_sidebar_hidden", 1)[0] if "def close_command_library_sidebar(self)" in app else ""
need("_save_preferences" not in close_region, "sidebar close must remain transient and must not rewrite saved placement")
need('self.add_custom_button: QPushButton | None = None' in app and 'if not self.sidebar_mode:' in app, "compact sidebar must omit custom-management controls")
need('"command_library_sidebar_width": 300' in preferences, "persisted Command Library width default missing")
need('max(220, min(800, library_width))' in preferences, "Command Library width clamp missing")
need("Ctrl+Alt+L" not in app, "obsolete Command Library shortcut remains")
need((pkg / "docs/LIBRARY_UX_0.2.0.md").is_file(), "0.2.0 Library UX record missing")
need((pkg / "tests/test_library_ux_020.py").is_file(), "0.2.1 Library UX source tests missing")
need((pkg / "tests/test_library_ux_020_qt.py").is_file(), "0.2.1 Library UX Qt tests missing")
need("LICENSE\nmain.py" in public_readme, "public README source tree does not show root LICENSE")
need("texdillo_pad/requirements.txt" in public_readme and "texdillo_pad/qa/static-qa.sh" in public_readme, "public README package paths are stale")
need("See `LICENSE` for the complete license text." in public_readme, "public README license path is stale")


# 0.2.1 Library alphabetical ordering remains current.
need('sorted(("Favourites", "All", *COMMAND_CATEGORIES), key=str.casefold)' in app, "0.2.1 Library category ordering contract missing")
need('key=lambda spec: (spec.label.casefold(), spec.category.casefold(), spec.key.casefold())' in app, "0.2.1 Library row ordering contract missing")
need('sorted({spec.category for spec in BUILTIN_COMMANDS} | {"Custom"}, key=str.casefold)' in latex_commands, "0.2.1 canonical category ordering missing")
need((pkg / "docs/CORRECTIVE_0.2.1.md").is_file(), "0.2.1 corrective record missing")
need((pkg / "tests/test_corrective_021.py").is_file(), "0.2.1 corrective source tests missing")
need((pkg / "tests/test_corrective_021_qt.py").is_file(), "0.2.1 corrective Qt tests missing")

# Embedded Diagnostics: permanent splitter pane, not the dock or PDF workarounds.
diagnostics = text(pkg / "diagnostics.py")
for term in ("diagnostics_dock", "_request_diagnostics_visibility", "_probe_diagnostics_layout_settle"):
    need(term not in app, f"obsolete Diagnostics runtime surface remains: {term}")
need('"show_diagnostics"' not in preferences, "obsolete Diagnostics visibility preference remains")
need('"F4"' in app and "show_diagnostics_action" in app, "Diagnostics shortcut/action missing")
need("compact_errors" in diagnostics and "compact_errors" not in compiler, "Diagnostics parser ownership mismatch")
need("QtPdf" not in diagnostics and "QDockWidget" not in diagnostics, "Diagnostics must not depend on PDF or dock widgets")
need("suspend_for_layout_change" not in preview and "resume_after_layout_change" not in preview, "obsolete PDF layout workaround remains")
need("QStackedWidget" not in preview and "setCurrentWidget" not in preview, "stack-driven PDF lifecycle returned")
need("self.view.setDocument(self._empty_document)" in preview and "class PdfRetirement(QObject)" in preview, "PDF detachment/retirement contract missing")
need("self.preview_store = PreviewStore()" in app and "self.preview.shutdown()" in app, "independent preview shutdown missing")
need((pkg / "docs/CORRECTIVE_0.2.5.md").is_file(), "0.2.5 historical corrective record missing")
for variant in ("light", "dark"):
    need((pkg / "assets/icons/commands" / variant / "diagnostics.png").exists(), f"Diagnostics icon missing in {variant} family")
need("Compiler diagnostics" in public_readme and "| Diagnostics |" in public_readme, "public README lacks embedded Diagnostics")
need("Diagnostics visibility" not in public_readme, "public README documents obsolete Diagnostics preference")
need((pkg / "docs/CORRECTIVE_0.2.6.md").is_file(), "0.2.6 corrective record missing")
need((pkg / "docs/CORRECTIVE_0.2.7.md").is_file(), "0.2.7 corrective record missing")
need("class DiagnosticsPanel(QWidget)" in diagnostics and "super().__init__(parent)" in diagnostics, "Diagnostics must be an embedded child")
need("self.diagnostics_splitter = QSplitter(Qt.Orientation.Vertical, central)" in app and "self.diagnostics_splitter.addWidget(self.workspace_splitter)" in app and "self.diagnostics_splitter.addWidget(self.diagnostics_dialog)" in app, "Diagnostics splitter ownership missing")
need((pkg / "tests/test_corrective_024.py").is_file(), "Diagnostics isolation tests missing")
need((pkg / "tests/test_corrective_024_qt.py").is_file(), "Diagnostics Qt tests missing")

need((pkg / "docs/CORRECTIVE_0.2.8.md").is_file(), "0.2.8 corrective record missing")
need((pkg / "docs/FEATURE_MATRIX.md").is_file(), "current feature matrix missing")
need("Python 3.10 or later" in public_readme, "Python minimum missing")
need("preference_lock" in preferences, "interprocess preference transaction missing")
need("LatexHighlighter" in diagnostics and "EDITOR_SCHEMES" in diagnostics, "shared Diagnostics appearance missing")

# WP01 source and output integrity.
need("read_source_snapshot" in document_controller and "snapshot.signature" in document_controller,
     "document load does not consume a coherent source snapshot")
need("encode_source_text" in compiler and "request.source_hash" in compiler,
     "compiler does not verify encoding-correct snapshot identity")
need("atomic_export_pdf" in main_window and "shutil.copy2(source, target)" not in main_window,
     "PDF export must use atomic output helper")
need((pkg / "docs/CORRECTIVE_0.3.0.md").is_file(), "WP01 corrective record missing")

# WP02 recursive bibliography and warning ownership.
need((pkg / "docs/CORRECTIVE_0.3.1.md").is_file(), "WP02 corrective record missing")
need("inspect_bibliography" in compiler and "assess_final_log" in compiler,
     "WP02 build inspection missing")
need("successful_build_label" in main_window and "warning_for(request)" in main_window,
     "WP02 request-owned warning presentation missing")

# 0.3.6 usability corrective.
host_dependencies = text(pkg / "host_dependencies.py")
dependency_dialog = text(pkg / "dependency_dialog.py")
for term in ("bar.setVisible(not ribbon_visible or bar.isNativeMenuBar())",
             "self.addAction(action)", "self.runtime_dependencies_action",
             "def request_manual_compile", "def refresh_runtime_dependencies"):
    need(term in main_window, f"0.3.6 usability contract missing: {term}")
need("find_tools(ENGINE_NAMES)" in compiler and 'env.insert("PATH", runtime_path())' in compiler,
     "compiler and dependency inventory must share host executable discovery")
need("MiKTeX.MiKTeX" in host_dependencies and "pkexec" in host_dependencies,
     "native host dependency installation routes missing")
need("confirm_message" in dependency_dialog and "-no-shell-escape" in dependency_dialog,
     "explicit install approval/private compile verification missing")
need((pkg / "docs/CORRECTIVE_0.3.6.md").is_file(), "0.3.6 corrective record missing")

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
        "id": "texdillo-pad",
        "name": "Texdillo Pad",
        "version": "0.3.6",
        "component_kind": "editor",
        "extensions": [".tex", ".sty", ".cls", ".bib"],
        "portable_command": ["main.py"],
        "desktop_id": "texdillopad",
        "publisher_id": "brunonlinespace",
        "repository": "https://github.com/pythoine/texdillo-pad",
        "tagline": "Friendly. Fast. Focused.",
        "capabilities": {"routing": True, "open": True, "create": True},
    }
    for key, value in expected.items():
        need(cm.get(key) == value, f"Suite manifest mismatch for {key}: {cm.get(key)!r} != {value!r}")
    need("appstream_id" not in cm, "AppStream identity must not be fabricated without authoritative/coordinated evidence")

# App-owned icon/desktop identity remains.
command_root = pkg / "assets/icons/commands"
command_sets: dict[str, set[str]] = {}
for variant in ("light", "dark"):
    icons = sorted((command_root / variant).glob("*.png")) if (command_root / variant).is_dir() else []
    command_sets[variant] = {path.stem for path in icons}
    need(len(icons) == 68, f"{variant} command icon family must contain exactly 68 assets with Diagnostics restored: {len(icons)}")
need(command_sets.get("light") == command_sets.get("dark"), "light/dark command icon basename sets differ")
need((pkg / "assets/icons/texdillopad.png").is_file(), "application logo missing")
desktop = pkg / "assets/texdillopad.desktop"
need(desktop.is_file(), "canonical application desktop metadata missing")
if desktop.is_file():
    d = text(desktop)
    need("Exec=texdillopad %F" in d, "desktop Exec mismatch")
    need("Icon=texdillopad" in d, "desktop icon mismatch")
    if cm_path.is_file():
        need(json.loads(text(cm_path)).get("desktop_id") == desktop.stem, "Suite desktop_id must match the application-owned .desktop basename")

# Generated/source debris is forbidden, not ignored.
for path in root.rglob("*"):
    rel = path.relative_to(root).as_posix()
    parts = set(path.parts)
    if "__pycache__" in parts or path.suffix in {".pyc", ".pyo"}:
        errors.append(f"generated Python cache shipped: {rel}")
    if path.is_dir() and path.name in {"build", "dist"}:
        errors.append(f"generated build directory shipped: {rel}")

# Manifest must inventory every shipped file except itself, with strict path validation.
for error in verify_source_manifest(root):
    errors.append(error)

# Pythoine Universal appearance/packaging independence.
for term in ("TEXDILLOPAD_APPIMAGE_THEME", "TEXDILLOPAD_APPIMAGE_ICONSET", "packaging/appimage/styles"):
    need(term not in app + runtime_paths, f"factory-owned appearance dependency remains in runtime source: {term}")
need(not (pkg / "packaging").exists(), "application-local packaging infrastructure must remain absent")
need(not (pkg / "assets" / "styles").exists(), "unexpected legacy build-only stylesheet directory present")

# Public truthfulness.
need("has not yet been extensively tested" not in public_readme, "removed public README limited-testing disclaimer returned")
need("still early-stage software" not in public_readme, "removed public README early-stage disclaimer returned")
need("Building the AppImage" not in public_readme, "obsolete in-tree AppImage build instructions remain")
need("## 0.1.2 repository identity correction" not in public_readme, "release-specific repository-correction section returned to public README")
need("Multi-window preference persistence now merges" not in public_readme, "implementation-remediation detail returned to public README")
need("Command Library imports are transactional" not in public_readme, "internal import-remediation detail returned to public README")
need("Canonical 0.1.2 release validation" not in public_readme, "release-specific canonical-validation narrative returned to public README")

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
