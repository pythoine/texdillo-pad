"""Help, About and live shortcut catalogue presentation."""
from __future__ import annotations

import html
import re
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QAction, QDesktopServices, QKeySequence, QPixmap
from PyQt6.QtWidgets import QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QMenu, QMessageBox, QTableWidget, QTableWidgetItem, QVBoxLayout
from texdillo_pad import APP_NAME, APP_VERSION
from texdillo_pad.dialog_helpers import app_dialog_title, show_message


GITHUB_URL = "https://github.com/pythoine/texdillo-pad"


PUBLISHER_GITHUB_URL = "https://github.com/brunonlinespace/"


ISSUES_URL = GITHUB_URL + "/issues"


_SHORTCUT_TOKEN_RE = re.compile(r"[a-z0-9]+|[^\w\s+]", re.IGNORECASE)


_SHORTCUT_TOKEN_ALIASES = {
    "control": "ctrl",
    "ctrl": "ctrl",
    "ctl": "ctrl",
}


def shortcut_tokens(value: str) -> tuple[str, ...]:
    """Return comparable shortcut tokens without imposing modifier order."""
    return tuple(
        _SHORTCUT_TOKEN_ALIASES.get(token, token)
        for token in _SHORTCUT_TOKEN_RE.findall(value.casefold())
    )


def shortcut_query_matches(query: str, shortcut_tokens_value: tuple[str, ...]) -> bool:
    """Match aliases, optional plus signs and reordered shortcut modifiers."""
    query_tokens = shortcut_tokens(query)
    return bool(query_tokens) and all(
        token in shortcut_tokens_value for token in query_tokens
    )


def open_documentation(self) -> None:
    readme = self.paths.documentation_path()
    if readme is not None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(readme)))
    else:
        show_message(
            self, QMessageBox.Icon.Information, "Documentation",
            "Texdillo Pad documentation was not found in any supported application documentation location.",
        )


def _shortcut_catalog(self) -> dict[str, list[tuple[str, QAction]]]:
    """Return the live menu-derived shortcut catalogue, following Nuxpad 2.4.0."""
    def collect(menu: QMenu) -> list[tuple[str, QAction]]:
        entries: list[tuple[str, QAction]] = []
        for action in menu.actions():
            submenu = action.menu()
            if submenu is not None:
                entries.extend(collect(submenu))
                continue
            if action.isSeparator():
                continue
            shortcut = action.shortcut().toString(
                QKeySequence.SequenceFormat.NativeText
            ).strip()
            if shortcut:
                entries.append((action.text(), action))
        return entries

    return {
        "File": collect(self.file_menu),
        "Edit": collect(self.edit_menu),
        "Build": collect(self.build_menu),
        "Insert": collect(self.insert_menu),
        "View": collect(self.view_menu),
        "Help": collect(self.help_menu),
    }


def shortcut_rows(self) -> list[tuple[str, str, str]]:
    """Return the live, de-duplicated shortcut inventory used by the dialog."""
    rows: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    for menu_name, entries in self._shortcut_catalog().items():
        for label, action in entries:
            shortcut = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
            clean_label = label.replace("&", "").replace("…", "").strip()
            key = (clean_label, shortcut)
            if not shortcut or not clean_label or key in seen:
                continue
            seen.add(key)
            rows.append((menu_name, clean_label, shortcut))
    rows.sort(key=lambda row: row[1].casefold())
    return rows


def show_shortcuts(self) -> None:
    """Show the Nuxpad-style live shortcut inventory with fuzzy filtering."""
    if self.shortcuts_dialog is not None:
        self.shortcuts_dialog.show()
        self.shortcuts_dialog.raise_()
        self.shortcuts_dialog.activateWindow()
        return

    dialog = QDialog(self)
    dialog.setObjectName("keyboardShortcutsDialog")
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
    dialog.setWindowTitle(app_dialog_title("Keyboard Shortcuts"))
    dialog.setWindowIcon(self.windowIcon())
    dialog.setModal(False)
    dialog.resize(700, 560)

    outer = QVBoxLayout(dialog)
    filter_row = QHBoxLayout()

    search = QLineEdit(dialog)
    search.setPlaceholderText("Search commands or shortcuts")
    search.setClearButtonEnabled(True)
    search.setAccessibleName("Search keyboard shortcuts")

    catalog = self._shortcut_catalog()
    category = QComboBox(dialog)
    category.setObjectName("keyboardShortcutsMenu")
    category.setAccessibleName("Shortcut menu")
    category.addItems(["All", *catalog.keys()])
    category.setCurrentIndex(0)

    filter_row.addWidget(search, 1)
    filter_row.addWidget(QLabel("Menu:", dialog))
    filter_row.addWidget(category)
    outer.addLayout(filter_row)

    rows = []
    seen: set[tuple[str, str]] = set()
    for menu_name, entries in catalog.items():
        for label, action in entries:
            shortcut = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
            clean_label = label.replace("&", "").replace("…", "").strip()
            if not shortcut or not clean_label or (clean_label, shortcut) in seen:
                continue
            seen.add((clean_label, shortcut))
            rows.append(
                (
                    menu_name,
                    clean_label,
                    shortcut,
                    clean_label.casefold(),
                    shortcut_tokens(shortcut),
                )
            )
    rows.sort(key=lambda row: row[1].casefold())

    table = QTableWidget(len(rows), 2, dialog)
    dialog.table = table
    table.setAlternatingRowColors(True)
    table.setHorizontalHeaderLabels(["Command", "Shortcut"])
    table.horizontalHeader().setStretchLastSection(True)
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    for row_index, (_menu_name, label, shortcut, _label_search, _shortcut_tokens_value) in enumerate(rows):
        table.setItem(row_index, 0, QTableWidgetItem(label))
        table.setItem(row_index, 1, QTableWidgetItem(shortcut))
    table.resizeColumnsToContents()
    outer.addWidget(table, 1)

    no_matches = QLabel("No matching shortcuts.", dialog)
    no_matches.setAlignment(Qt.AlignmentFlag.AlignCenter)
    no_matches.hide()
    outer.addWidget(no_matches)

    def apply_filter() -> None:
        query = search.text().strip().casefold()
        selected = category.currentText()
        any_visible = False
        for row_index, (menu_name, _label, _shortcut, label_search, shortcut_tokens_value) in enumerate(rows):
            row_visible = (
                (selected == "All" or selected == menu_name)
                and (
                    not query
                    or query in label_search
                    or shortcut_query_matches(query, shortcut_tokens_value)
                )
            )
            table.setRowHidden(row_index, not row_visible)
            any_visible = any_visible or row_visible
        table.setVisible(any_visible)
        no_matches.setVisible(not any_visible)

    search.textChanged.connect(apply_filter)
    category.currentTextChanged.connect(apply_filter)
    apply_filter()

    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, dialog)
    ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
    if ok_button is not None:
        ok_button.setText("OK")
    buttons.accepted.connect(dialog.close)
    outer.addWidget(buttons)

    dialog.finished.connect(lambda _result: setattr(self, "shortcuts_dialog", None))
    self.shortcuts_dialog = dialog
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()
    search.setFocus(Qt.FocusReason.ShortcutFocusReason)


def show_about(self) -> None:
    if self.about_dialog is not None:
        self.about_dialog.show()
        self.about_dialog.raise_()
        self.about_dialog.activateWindow()
        return

    dialog = QDialog(self)
    dialog.setWindowTitle(app_dialog_title("About"))
    dialog.setWindowIcon(self.windowIcon())
    dialog.setModal(False)
    dialog.setMinimumWidth(390)

    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(24, 22, 24, 18)
    layout.setSpacing(10)

    if self.paths.icon_path.is_file():
        logo = QLabel(dialog)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pixmap = QPixmap(str(self.paths.icon_path))
        if not pixmap.isNull():
            logo.setPixmap(
                pixmap.scaled(
                    112,
                    112,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            layout.addWidget(logo)

    application_name = QLabel(f"<h2>{APP_NAME}</h2>", dialog)
    application_name.setTextFormat(Qt.TextFormat.RichText)
    application_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(application_name)

    version = QLabel(f"Version {APP_VERSION}", dialog)
    version.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(version)

    tagline = QLabel("<b>Friendly. Fast. Focused.</b>", dialog)
    tagline.setTextFormat(Qt.TextFormat.RichText)
    tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(tagline)

    description = QLabel(
        "A lightweight Pad-family LaTeX editor combining syntax-aware source "
        "editing, asynchronous TeX compilation and an integrated PDF print view.",
        dialog,
    )
    description.setWordWrap(True)
    description.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(description)

    preferences_path = html.escape(str(self.paths.config_path))
    details = QLabel(
        f"<a href='{GITHUB_URL}'>{GITHUB_URL}</a><br>"
        "Built on Python and PyQt6; combining Ricopad-inspired Ribbon authoring, "
        "Sheepy Pad-inspired source/process handling and Portapad-inspired PDF preview.<br>"
        f"<b>Configuration:</b> {preferences_path}<br><br>"
        f"Copyright © 2026 Bruno Machado (<a href='{PUBLISHER_GITHUB_URL}'>brunonlinespace</a>)<br>"
        "Licensed under the GNU General Public License v3 or later.",
        dialog,
    )
    details.setTextFormat(Qt.TextFormat.RichText)
    details.setAlignment(Qt.AlignmentFlag.AlignCenter)
    details.setOpenExternalLinks(True)
    details.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
    layout.addWidget(details)

    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, dialog)
    ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
    if ok_button is not None:
        ok_button.setText("OK")
    buttons.accepted.connect(dialog.close)
    layout.addWidget(buttons)
    dialog.finished.connect(lambda _result: setattr(self, "about_dialog", None))
    self.about_dialog = dialog
    dialog.show()
