"""Compact and full Command Library presentation widgets."""
from __future__ import annotations

import html
from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QTabWidget, QToolButton, QVBoxLayout, QWidget
from texdillo_pad.latex_commands import COMMAND_CATEGORIES, CommandSpec, validate_custom_command, library_categories
from texdillo_pad.library_records import invalid_records
from texdillo_pad.dialog_helpers import app_dialog_title, show_message
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from texdillo_pad.app import TexdilloPadWindow


class CustomCommandDialog(QDialog):
    """Editor for one user-defined LaTeX/BibTeX insertion snippet."""

    def __init__(self, window: "TexdilloPadWindow", spec: CommandSpec | None = None) -> None:
        super().__init__(window)
        self.window = window
        self.original = spec
        self.result_spec: CommandSpec | None = None
        self.setWindowTitle(app_dialog_title("Edit Custom Command" if spec else "Add Custom Command"))
        self.setWindowIcon(window.windowIcon())
        self.setMinimumSize(620, 500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        form = QFormLayout()
        self.label_edit = QLineEdit(self)
        self.category_edit = QLineEdit(self)
        self.category_edit.setPlaceholderText("Custom")
        self.language_combo = QComboBox(self)
        self.language_combo.addItems(["LaTeX", "BibTeX", "LaTeX + BibTeX"])
        self.description_edit = QLineEdit(self)
        form.addRow("Name:", self.label_edit)
        form.addRow("Category:", self.category_edit)
        form.addRow("Available in:", self.language_combo)
        form.addRow("Description:", self.description_edit)
        layout.addLayout(form)

        help_label = QLabel(
            "Insertion text can use [[selection]] for the current selection and "
            "[[cursor]] for the final caret position. These markers are removed when inserted.",
            self,
        )
        help_label.setWordWrap(True)
        layout.addWidget(help_label)
        self.template_edit = QPlainTextEdit(self)
        self.template_edit.setPlaceholderText(r"\command{[[selection]][[cursor]]}")
        layout.addWidget(self.template_edit, 1)

        if spec is not None:
            self.label_edit.setText(spec.label)
            self.category_edit.setText(spec.category)
            self.description_edit.setText(spec.description)
            self.template_edit.setPlainText(spec.template)
            languages = set(spec.languages)
            self.language_combo.setCurrentIndex(2 if languages == {"latex", "bib"} else (1 if languages == {"bib"} else 0))

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.accepted.connect(self._accept_validated)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept_validated(self) -> None:
        language_index = self.language_combo.currentIndex()
        languages = ("latex", "bib") if language_index == 2 else (("bib",) if language_index == 1 else ("latex",))
        try:
            self.result_spec = validate_custom_command(
                key=self.original.key if self.original else None,
                label=self.label_edit.text(),
                category=self.category_edit.text(),
                description=self.description_edit.text(),
                template=self.template_edit.toPlainText(),
                languages=languages,
            )
        except ValueError as error:
            show_message(self, QMessageBox.Icon.Warning, "Invalid Custom Command", str(error))
            return
        self.accept()


class CommandLibraryPanel(QWidget):
    """Searchable Command Library shared by compact sidebar and floating dialog."""

    CATEGORIES = tuple(sorted(("Favourites", "All", *COMMAND_CATEGORIES), key=str.casefold))

    def __init__(
        self,
        window: "TexdilloPadWindow",
        parent: QWidget | None = None,
        *,
        sidebar_mode: bool = False,
    ) -> None:
        super().__init__(parent or window)
        self.window = window
        self.sidebar_mode = bool(sidebar_mode)
        self._lists: dict[str, QListWidget] = {}
        self._selected_key: str | None = None
        self._categories = self.CATEGORIES
        self.setMinimumWidth(220)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6 if self.sidebar_mode else 8, 6 if self.sidebar_mode else 8, 6 if self.sidebar_mode else 8, 6 if self.sidebar_mode else 8)
        layout.setSpacing(6 if self.sidebar_mode else 8)

        if self.sidebar_mode:
            catalogue_row = QHBoxLayout()
            self.category_combo = QComboBox(self)
            self.category_combo.addItems(self.CATEGORIES)
            self.category_combo.setToolTip("Command Library catalogue")
            catalogue_row.addWidget(self.category_combo, 1)
            self.close_sidebar_button = QToolButton(self)
            self.close_sidebar_button.setText("×")
            self.close_sidebar_button.setToolTip("Close Command Library sidebar")
            self.close_sidebar_button.setFixedSize(22, 22)
            self.close_sidebar_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.close_sidebar_button.clicked.connect(self.window.close_command_library_sidebar)
            catalogue_row.addWidget(self.close_sidebar_button)
            layout.addLayout(catalogue_row)

        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("Search commands, categories or descriptions")
        self.search_input.setClearButtonEnabled(True)
        layout.addWidget(self.search_input)

        if self.sidebar_mode:
            self.catalogue_list = QListWidget(self)
            self.catalogue_list.setAlternatingRowColors(True)
            self.catalogue_list.currentItemChanged.connect(lambda _current, _previous: self._selection_changed())
            self.catalogue_list.itemDoubleClicked.connect(lambda _item: self.insert_selected())
            layout.addWidget(self.catalogue_list, 1)
        else:
            self.tabs = QTabWidget(self)
            self.tabs.setDocumentMode(True)
            self.tabs.setUsesScrollButtons(True)
            layout.addWidget(self.tabs, 1)
            for category in self.CATEGORIES:
                list_widget = QListWidget(self.tabs)
                list_widget.setAlternatingRowColors(True)
                list_widget.currentItemChanged.connect(lambda _current, _previous: self._selection_changed())
                list_widget.itemDoubleClicked.connect(lambda _item, selected=list_widget: self._insert_from_list(selected))
                self.tabs.addTab(list_widget, category)
                self.tabs.tabBar().setTabData(self.tabs.count() - 1, category)
                self._lists[category] = list_widget

        self.details = QLabel("", self)
        self.details.setTextFormat(Qt.TextFormat.PlainText)
        self.details.setWordWrap(True)
        self.details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.details)

        primary = QHBoxLayout()
        self.insert_button = QPushButton("Insert", self)
        self.favourite_button = QPushButton("Add to My Favourites", self)
        self.insert_button.clicked.connect(self.insert_selected)
        self.favourite_button.clicked.connect(self.toggle_selected_favourite)
        primary.addWidget(self.insert_button)
        primary.addWidget(self.favourite_button)
        layout.addLayout(primary)

        self.add_custom_button: QPushButton | None = None
        self.edit_custom_button: QPushButton | None = None
        self.remove_custom_button: QPushButton | None = None
        self.import_button: QPushButton | None = None
        self.export_button: QPushButton | None = None
        if not self.sidebar_mode:
            custom = QHBoxLayout()
            self.add_custom_button = QPushButton("Add Custom…", self)
            self.edit_custom_button = QPushButton("Edit Custom…", self)
            self.remove_custom_button = QPushButton("Remove Custom", self)
            self.add_custom_button.clicked.connect(self.window.add_custom_command)
            self.edit_custom_button.clicked.connect(self.edit_selected_custom)
            self.remove_custom_button.clicked.connect(self.remove_selected_custom)
            custom.addWidget(self.add_custom_button)
            custom.addWidget(self.edit_custom_button)
            custom.addWidget(self.remove_custom_button)
            layout.addLayout(custom)

            transfer = QHBoxLayout()
            self.import_button = QPushButton("Import…", self)
            self.export_button = QPushButton("Export…", self)
            self.import_button.clicked.connect(self.window.import_commands)
            self.export_button.clicked.connect(self.window.export_commands)
            transfer.addWidget(self.import_button)
            transfer.addWidget(self.export_button)
            layout.addLayout(transfer)

        self._set_category_silently(self._default_category())
        self.search_input.textChanged.connect(self.refresh)
        if self.sidebar_mode:
            self.category_combo.currentIndexChanged.connect(lambda _index: self.refresh())
        else:
            self.tabs.currentChanged.connect(lambda _index: self.refresh())
        self.refresh()

    def _has_current_language_favourites(self) -> bool:
        language = self.window.current_source_language()
        favourites = self.window.favourite_commands
        return any(
            spec.key in favourites and language in spec.languages
            for spec in self.window.command_specs()
        )

    def _default_category(self) -> str:
        return "Favourites" if self._has_current_language_favourites() else "All"

    def _set_category_silently(self, category: str) -> None:
        target = category if category in self._categories else "All"
        if self.sidebar_mode:
            index = self.category_combo.findText(target)
            if index >= 0:
                blocked = self.category_combo.blockSignals(True)
                self.category_combo.setCurrentIndex(index)
                self.category_combo.blockSignals(blocked)
            return
        for index in range(self.tabs.count()):
            if self.tabs.tabBar().tabData(index) == target:
                blocked = self.tabs.blockSignals(True)
                self.tabs.setCurrentIndex(index)
                self.tabs.blockSignals(blocked)
                break

    def _current_category(self) -> str:
        if self.sidebar_mode:
            value = self.category_combo.currentText()
            return value if value in self._categories else "All"
        index = self.tabs.currentIndex()
        return self.tabs.tabBar().tabData(index) if index >= 0 else "All"

    def _current_list(self) -> QListWidget | None:
        if self.sidebar_mode:
            return self.catalogue_list
        return self._lists.get(self._current_category())

    @staticmethod
    def _key_from_list(list_widget: QListWidget | None) -> str | None:
        if list_widget is None or list_widget.currentItem() is None:
            return None
        key = list_widget.currentItem().data(Qt.ItemDataRole.UserRole)
        return str(key) if isinstance(key, str) else None

    def current_key(self) -> str | None:
        return self._key_from_list(self._current_list())

    def _selection_changed(self) -> None:
        key = self.current_key()
        if key is not None:
            self._selected_key = key
        self._update_details()

    def _matches_category(self, spec: CommandSpec, category: str) -> bool:
        if category == "All":
            return True
        if category == "Favourites":
            return spec.key in self.window.favourite_commands
        if category == "Custom":
            return not spec.builtin
        return spec.category.casefold() == category.casefold()

    def _fill_list(self, list_widget: QListWidget, category: str) -> None:
        query = self.search_input.text().strip().casefold()
        language = self.window.current_source_language()
        selected_key = self._selected_key
        list_widget.blockSignals(True)
        list_widget.clear()
        for spec in self.window.command_specs():
            if language not in spec.languages or not self._matches_category(spec, category):
                continue
            haystack = f"{spec.key} {spec.label} {spec.category} {spec.description} {spec.template}".casefold()
            if query and query not in haystack:
                continue
            favourite = spec.key in self.window.favourite_commands
            marker = "★" if favourite else "☆"
            item = QListWidgetItem(f"{marker}  {spec.label} — {spec.description}")
            item.setData(Qt.ItemDataRole.UserRole, spec.key)
            item.setToolTip("<qt>" + html.escape(f"{spec.category}: {spec.description}") + "</qt>")
            list_widget.addItem(item)
            if spec.key == selected_key:
                list_widget.setCurrentItem(item)
        list_widget.blockSignals(False)
        if list_widget.currentItem() is None and list_widget.count():
            list_widget.setCurrentRow(0)

    def _refresh_categories(self) -> None:
        categories = library_categories(self.CATEGORIES, self.window.command_specs())
        if categories == self._categories:
            return
        previous = self._current_category()
        self._categories = categories
        if self.sidebar_mode:
            with QSignalBlocker(self.category_combo):
                self.category_combo.clear()
                self.category_combo.addItems(categories)
                self._set_category_silently(previous)
        else:
            with QSignalBlocker(self.tabs):
                for index in range(self.tabs.count() - 1, -1, -1):
                    self.tabs.removeTab(index)
                for name in tuple(self._lists):
                    if name not in categories:
                        self._lists.pop(name).deleteLater()
                for name in categories:
                    widget = self._lists.get(name)
                    if widget is None:
                        widget = QListWidget(self.tabs)
                        widget.setAlternatingRowColors(True)
                        widget.currentItemChanged.connect(lambda _current, _previous: self._selection_changed())
                        widget.itemDoubleClicked.connect(lambda _item, selected=widget: self._insert_from_list(selected))
                        self._lists[name] = widget
                    index = self.tabs.addTab(widget, name.replace("&", "&&") if name not in self.CATEGORIES else name)
                    self.tabs.tabBar().setTabData(index, name)
                self._set_category_silently(previous)

    def refresh(self) -> None:
        self._refresh_categories()
        if self._current_category() == "Favourites" and not self._has_current_language_favourites():
            self._set_category_silently("All")
        if self.sidebar_mode:
            self._fill_list(self.catalogue_list, self._current_category())
        else:
            for category, list_widget in self._lists.items():
                self._fill_list(list_widget, category)
        self._selection_changed()

    def _update_details(self) -> None:
        key = self.current_key()
        spec = self.window.command_spec_for_key(key) if key else None
        enabled = spec is not None and self.window.current_source_language() in spec.languages
        invalid = bool(spec and spec.template.count("[[cursor]]") > 1)
        self.insert_button.setEnabled(enabled and not invalid)
        self.favourite_button.setEnabled(spec is not None)
        custom = bool(spec is not None and not spec.builtin)
        if self.edit_custom_button is not None:
            self.edit_custom_button.setEnabled(custom)
        if self.remove_custom_button is not None:
            self.remove_custom_button.setEnabled(custom)
        if spec is None:
            self.details.setText("No command selected.")
            self.favourite_button.setText("Add to My Favourites")
            return
        source_names = ", ".join("BibTeX" if value == "bib" else "LaTeX" for value in spec.languages)
        self.details.setText(
            f"{spec.label}  •  {spec.category}  •  {source_names}\n"
            f"{spec.description}\nInsertion: {spec.insertion_preview}"
            + ("\nInvalid template: edit to retain at most one cursor marker." if invalid else "")
        )
        self.favourite_button.setText(
            "Remove from My Favourites" if spec.key in self.window.favourite_commands else "Add to My Favourites"
        )

    def _insert_from_list(self, list_widget: QListWidget) -> None:
        key = self._key_from_list(list_widget)
        if key:
            self.window.insert_library_command(key)

    def insert_selected(self) -> None:
        key = self.current_key()
        if key:
            self.window.insert_library_command(key)

    def toggle_selected_favourite(self) -> None:
        key = self.current_key()
        if key:
            self.window.toggle_command_favourite(key)

    def edit_selected_custom(self) -> None:
        key = self.current_key()
        if key:
            self.window.edit_custom_command(key)

    def remove_selected_custom(self) -> None:
        key = self.current_key()
        if key:
            self.window.remove_custom_command(key)


class CommandLibraryDialog(QDialog):
    """Modeless floating wrapper around the shared command library."""

    def __init__(self, window: "TexdilloPadWindow") -> None:
        super().__init__(window)
        self.window = window
        self.setWindowTitle(app_dialog_title("Command Library"))
        self.setWindowIcon(window.windowIcon())
        self.setModal(False)
        self.setMinimumSize(780, 560)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        self.recovery_button = QPushButton("Review Invalid Commands…", self)
        self.recovery_button.clicked.connect(self._review_invalid)
        self.recovery_button.setVisible(bool(invalid_records(window.preferences.get("custom_commands", []))))
        layout.addWidget(self.recovery_button)
        self.panel = CommandLibraryPanel(window, self, sidebar_mode=False)
        layout.addWidget(self.panel, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)

    def _review_invalid(self) -> None:
        self.window.review_invalid_commands()

    def refresh(self) -> None:
        self.recovery_button.setVisible(bool(invalid_records(self.window.preferences.get("custom_commands", []))))
        self.panel.refresh()
