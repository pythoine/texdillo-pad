"""Native runtime-dependency setup and nonblocking verification dialog."""
from __future__ import annotations

import tempfile
from pathlib import Path

from PyQt6.QtCore import QProcess, QProcessEnvironment, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel,
    QPlainTextEdit, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from texdillo_pad.dialog_helpers import app_dialog_title, confirm_message
from texdillo_pad.host_dependencies import (
    ENGINE_NAMES, TOOL_NAMES, TOOL_LABELS, find_tools, installation_plan,
    installer_environment, runtime_path,
)

VERIFY_SOURCE = "\\documentclass{article}\n\\begin{document}\nTexdillo Pad test.\n\\end{document}\n"


class RuntimeDependenciesDialog(QDialog):
    """Keep setup local to this dialog; never install from a live build."""
    refreshed = pyqtSignal()
    busy_changed = pyqtSignal(bool)

    def __init__(self, parent, *, can_install=lambda: True):
        super().__init__(parent)
        self.setWindowTitle(app_dialog_title("Runtime Dependencies"))
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.resize(760, 490)
        self.can_install = can_install
        self.tools = {}
        self.plan = installation_plan()
        self._stage = ""
        self._jobs = []
        self._temp = None
        self._current = ""
        self._timed_out = False
        self._cancelled = False
        self._log = ""
        self._install_result = ""
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self._read_output)
        self.process.finished.connect(self._finished)
        self.process.errorOccurred.connect(self._error)
        self.process.started.connect(self.process.closeWriteChannel)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._timeout)

        layout = QVBoxLayout(self)
        info = QLabel("A TeX distribution is needed to compile and preview documents. "
                      "You can continue editing without it.")
        info.setWordWrap(True)
        layout.addWidget(info)
        self.table = QTableWidget(len(TOOL_NAMES), 3)
        self.table.setHorizontalHeaderLabels(["Tool", "Availability", "Executable"])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        self.instructions = QLabel()
        self.instructions.setTextFormat(Qt.TextFormat.PlainText)
        self.instructions.setWordWrap(True)
        layout.addWidget(self.instructions)
        self.summary = QLabel()
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(120)
        self.log.setPlaceholderText("Installation and verification output")
        layout.addWidget(self.log)
        row = QHBoxLayout()
        self.install_button = QPushButton()
        self.install_button.clicked.connect(self.install)
        self.help_button = QPushButton("Installation Guide")
        self.help_button.clicked.connect(self.open_guide)
        self.refresh_button = QPushButton("Refresh & Verify")
        self.refresh_button.clicked.connect(self.verify)
        self.close_button = QPushButton("Close")
        self.close_button.clicked.connect(self.reject)
        self.cancel_button = QPushButton("Stop Verification")
        self.cancel_button.clicked.connect(self.cancel_verification)
        self.cancel_button.hide()
        row.addWidget(self.install_button)
        row.addWidget(self.help_button)
        row.addStretch(1)
        row.addWidget(self.refresh_button)
        row.addWidget(self.cancel_button)
        row.addWidget(self.close_button)
        layout.addLayout(row)
        self.refresh()

    @property
    def busy(self):
        return bool(self._stage)

    def refresh(self):
        self.tools = find_tools()
        self.plan = installation_plan()
        for row, name in enumerate(TOOL_NAMES):
            path = self.tools.get(name, "")
            for column, text in enumerate((TOOL_LABELS[name], "Found" if path else "Missing", path or "—")):
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                self.table.setItem(row, column, item)
        self.instructions.setText(self.plan.description +
                                  ("\nPackages: " + ", ".join(self.plan.packages) if self.plan.packages else ""))
        install_label = "Manage MiKTeX…" if self.plan.distribution == "MiKTeX Console" else "Install TeX Tools…"
        self.install_button.setText(install_label if self.plan.program else "Open Installer Guide")
        self.summary.setText(f"{len(self.tools)} of {len(TOOL_NAMES)} tools found. "
                             "Refresh & Verify tests the installed tools.")
        self.refreshed.emit()

    def open_guide(self):
        if not QDesktopServices.openUrl(QUrl(self.plan.help_url)):
            self.summary.setText("Could not open the installation guide: " + self.plan.help_url)

    def _set_stage(self, stage):
        before = self.busy
        self._stage = stage
        for button in (self.install_button, self.help_button, self.refresh_button, self.close_button):
            button.setEnabled(not self.busy)
        self.cancel_button.setVisible(stage in ("verify", "next_verification"))
        if before != self.busy:
            self.busy_changed.emit(self.busy)

    def _append(self, text):
        self._log = (self._log + text)[-64_000:]
        self.log.setPlainText(self._log)
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def _read_output(self):
        self._append(bytes(self.process.readAllStandardOutput()).decode(errors="replace"))

    def _launch(self, program, arguments, environment, working_directory):
        self.process.setProgram(program)
        self.process.setArguments(list(arguments))
        self.process.setWorkingDirectory(str(working_directory))
        env = QProcessEnvironment()
        for key, value in environment.items():
            env.insert(key, value)
        self.process.setProcessEnvironment(env)
        self.process.start()

    def install(self):
        if self.busy:
            return
        self.refresh()
        if not self.plan.program:
            self.open_guide()
            return
        if not self.can_install():
            self.summary.setText("A compilation is in progress. Wait for it to finish or stop it, then retry.")
            return
        if not confirm_message(self, "Install TeX Tools",
                               self.plan.description + "\n\nContinue with the native installation?"):
            return
        # Confirmation runs its own event loop; recheck in case a scheduled
        # live compile began while the native confirmation was being displayed.
        if not self.can_install():
            self.summary.setText("A compilation started. Wait for it to finish or stop it, then retry.")
            return
        # No shell, no implicit permission escalation on Windows, and no
        # package-manager invocation before an explicit confirmation.
        self._install_result = ""
        self._timed_out = False
        self._log = ""
        self._set_stage("install")
        self.summary.setText("Installing TeX tools. Complete any native installer or authorization prompts.")
        self._append("Starting " + self.plan.distribution + " installation.\n")
        self._launch(self.plan.program, self.plan.arguments, installer_environment(), Path.home())

    def verify(self):
        if self.busy:
            return
        if not self.can_install():
            self.summary.setText("A compilation is in progress. Wait for it to finish or stop it, then retry.")
            return
        self._install_result = ""
        self._begin_verification()

    def _begin_verification(self):
        self.refresh()
        self._jobs = [name for name in TOOL_NAMES if name in self.tools]
        self._verified = 0
        self._failed = 0
        self._cancelled = False
        try:
            self._temp = tempfile.TemporaryDirectory(prefix="texdillo-runtime-")
            root = Path(self._temp.name)
            for name in self._jobs:
                if name in ENGINE_NAMES:
                    directory = root / name
                    directory.mkdir()
                    (directory / "check.tex").write_text(VERIFY_SOURCE, encoding="ascii")
        except OSError as error:
            if self._temp:
                self._temp.cleanup()
                self._temp = None
            self.summary.setText(self._install_result + " Could not prepare verification: " + str(error))
            self._set_stage("")
            return
        self._set_stage("verify")
        self._next_job()

    def _next_job(self):
        if not self._jobs:
            if self._temp:
                self._temp.cleanup()
                self._temp = None
            missing = len(TOOL_NAMES) - len(self.tools)
            self.summary.setText((self._install_result + " " if self._install_result else "") +
                                 ("Verification stopped. " if self._cancelled else "") +
                                 f"Verified {self._verified}; failed {self._failed}; missing {missing}.")
            self._set_stage("")
            self.refreshed.emit()
            return
        self._current = self._jobs.pop(0)
        self._timed_out = False
        self.summary.setText("Verifying " + TOOL_LABELS[self._current] + "…")
        self._append("\n===== " + TOOL_LABELS[self._current] + " verification =====\n")
        root = Path(self._temp.name)
        if self._current in ENGINE_NAMES:
            root = root / self._current
            args = ("-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "check.tex")
        else:
            args = ("--version",)
        env = installer_environment()
        env["PATH"] = runtime_path()
        # Verification must use the test directory, not the user's source tree.
        for key in ("TEXINPUTS", "BIBINPUTS", "BSTINPUTS"):
            env.pop(key, None)
        self.timer.start(120_000)
        self._launch(self.tools[self._current], args, env, root)

    def cancel_verification(self):
        if self._stage not in ("verify", "next_verification"):
            return
        self._cancelled = True
        self._jobs.clear()
        if self._stage == "verify":
            self.process.kill()

    def _timeout(self):
        if self._stage == "verify":
            self._timed_out = True
            self.process.kill()

    def _error(self, error):
        if error == QProcess.ProcessError.FailedToStart and self.busy:
            self._append("\nCould not start process: " + self.process.errorString() + "\n")
            self._complete(False)

    def _finished(self, code, status):
        self._read_output()
        if self.busy:
            self._complete(code == 0 and status == QProcess.ExitStatus.NormalExit and not self._timed_out)

    def _complete(self, success):
        self.timer.stop()
        if self._stage == "install":
            self._install_result = ("Installer completed." if success else
                                    "Installer did not complete. See output or use Installation Guide.")
            self._append("\n" + self._install_result + "\n")
            # Recheck even on failure: some tools may already have been installed.
            self._stage = "verifying_after_install"
            QTimer.singleShot(0, self._begin_verification)
        elif self._stage == "verify":
            if success and self._current in ENGINE_NAMES:
                try:
                    with (Path(self._temp.name) / self._current / "check.pdf").open("rb") as pdf:
                        success = pdf.read(5) == b"%PDF-"
                except OSError:
                    success = False
            row = TOOL_NAMES.index(self._current)
            if self._cancelled:
                self.table.item(row, 1).setText("Not verified")
            else:
                self.table.item(row, 1).setText("Verified" if success else "Failed")
                self._verified += int(success)
                self._failed += int(not success)
                if not success:
                    self._append("\nVerification failed." + (" Timed out." if self._timed_out else "") + "\n")
            self._stage = "next_verification"
            QTimer.singleShot(0, self._continue_verification)

    def _continue_verification(self):
        self._stage = "verify"
        self._next_job()

    def reject(self):
        # Do not kill a system package-manager transaction halfway through.
        if not self.busy:
            super().reject()

    def closeEvent(self, event):  # noqa: N802
        if self.busy:
            event.ignore()
        else:
            super().closeEvent(event)
