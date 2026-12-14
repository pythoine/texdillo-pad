"""Asynchronous TeX compilation controller using Sheepy-style QProcess handling."""
from __future__ import annotations

import os
import hashlib
import shutil
import tempfile
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, pyqtSignal

from texdillo_pad.build_cleanup import prune_build_generations
from texdillo_pad.bibliography import inspect_bibliography
from texdillo_pad.build_warnings import assess_final_log, log_identity, CLEAR, INCOMPLETE, UNRESOLVED
from texdillo_pad.compile_coordinator import CompileRequest
from texdillo_pad.compiler_log import BoundedCompilerLog
from texdillo_pad.file_io import encode_source_text


ENGINE_NAMES = ("pdflatex", "xelatex", "lualatex")
MAX_LOG_CHARS = 256_000
MAX_PREVIEW_PDF_BYTES = 512 * 1024 * 1024


class LatexCompiler(QObject):
    compile_started = pyqtSignal(str, bool)
    compile_finished = pyqtSignal(bool, str, str, bool)
    status_message = pyqtSignal(str)
    request_finished = pyqtSignal(object, bool, str, str, bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self._read_output)
        self.process.readyReadStandardError.connect(self._read_error)
        self.process.finished.connect(self._process_finished)
        self.process.errorOccurred.connect(self._process_error)
        self._stage_timer = QTimer(self)
        self._stage_timer.setSingleShot(True)
        self._stage_timer.timeout.connect(self._start_next_stage)
        self._temp = tempfile.TemporaryDirectory(prefix="texdillopad-")
        self._root = Path(self._temp.name)
        self._generation = 0
        self._build_dir: Path | None = None
        self._snapshot: Path | None = None
        self._source_dir: Path | None = None
        self._jobname = "texdillopad-preview"
        self._engine = ""
        self._engine_path = ""
        self._full = False
        self._log = BoundedCompilerLog(MAX_LOG_CHARS)
        self._pipeline: list[tuple[str, list[str], Path]] = []
        self._current_stage = ""
        self._cancelled = False
        self._request: CompileRequest | None = None
        self._busy = False
        self._finish_emitted = False
        self._warning_result: tuple[CompileRequest | None, str] | None = None
        self._final_log_previous: tuple | None = None

    @staticmethod
    def available_engines() -> dict[str, str]:
        return {name: path for name in ENGINE_NAMES if (path := shutil.which(name))}

    @staticmethod
    def available_bibliography_tools() -> dict[str, str]:
        result = {}
        for name in ("biber", "bibtex"):
            path = shutil.which(name)
            if path:
                result[name] = path
        return result

    def is_running(self) -> bool:
        return self._busy or self.process.state() != QProcess.ProcessState.NotRunning

    def stop(self) -> None:
        if not self.is_running():
            return
        self._cancelled = True
        self._stage_timer.stop()
        self._pipeline.clear()
        self._append_log("\nCompilation stopped.\n")
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.terminate()
            if not self.process.waitForFinished(1200):
                self.process.kill()
                self.process.waitForFinished(500)
        if self.process.state() == QProcess.ProcessState.NotRunning and not self._finish_emitted:
            self._emit_finished(False, "")

    def close(self) -> None:
        self.stop()
        self._temp.cleanup()

    def compile_snapshot(
        self,
        text: str,
        source_path: Path | None,
        *,
        engine: str = "pdflatex",
        full: bool = False,
        force: bool = False,
        request: CompileRequest | None = None,
    ) -> bool:
        if self.is_running():
            return False
        self._request = request
        self._busy = True
        self._full = bool(full)
        self._cancelled = False
        self._log.clear()
        self._pipeline = []
        self._finish_emitted = False
        self._warning_result = None
        self._final_log_previous = None
        self.compile_started.emit(engine, full)
        engines = self.available_engines()
        if engine not in engines:
            self._append_log(f"{engine} was not found on the host system.\n")
            self._emit_finished(False, "")
            return True
        self._generation += 1
        build_dir = self._root / f"build-{self._generation:06d}"
        try:
            build_dir.mkdir(mode=0o700)
            self._build_dir = build_dir
            self._snapshot = build_dir / f"{self._jobname}.tex"
            payload = encode_source_text(text, request.encoding, request.bom, request.newline) if request else encode_source_text(text)
            if request is not None and hashlib.sha256(payload).hexdigest() != request.source_hash:
                raise OSError("Compilation snapshot no longer matches the request identity.")
            self._snapshot.write_bytes(payload)
        except (OSError, UnicodeError) as error:
            self._append_log(f"Could not create compiler snapshot: {error}\n")
            self._emit_finished(False, "")
            return True
        self._source_dir = request.working_directory if request else source_path.parent if source_path else Path.cwd()
        self._engine = engine
        self._engine_path = engines[engine]

        engine_args = self._engine_arguments()
        self._pipeline.append(("LaTeX pass 1", [self._engine_path, *engine_args], self._source_dir))
        if self._full:
            # A bibliography stage is selected after pass 1, once .bcf/.aux exist.
            self._pipeline.append(("__bibliography__", [], build_dir))
            self._pipeline.append(("LaTeX pass 2", [self._engine_path, *engine_args], self._source_dir))
            self._pipeline.append(("LaTeX pass 3", [self._engine_path, *engine_args], self._source_dir))

        self._start_next_stage()
        return True

    def _engine_arguments(self) -> list[str]:
        assert self._build_dir is not None and self._snapshot is not None
        return [
            "-interaction=nonstopmode",
            "-file-line-error",
            "-halt-on-error",
            "-no-shell-escape",
            f"-output-directory={self._build_dir}",
            str(self._snapshot),
        ]

    def _environment(self) -> QProcessEnvironment:
        env = QProcessEnvironment.systemEnvironment()
        source = str(self._source_dir or Path.cwd())
        for key in ("TEXINPUTS", "BIBINPUTS", "BSTINPUTS"):
            previous = env.value(key)
            value = source + os.pathsep + previous if previous else source + os.pathsep
            env.insert(key, value)
        return env

    def _start_next_stage(self) -> None:
        if self._cancelled:
            return
        if not self._pipeline:
            self._finish_pipeline()
            return
        stage, command, cwd = self._pipeline.pop(0)
        if stage == "__bibliography__":
            if self._insert_bibliography_stage():
                self._start_next_stage()
            return
        self._current_stage = stage
        if stage == "LaTeX pass 3":
            self._final_log_previous = log_identity(self._build_dir / f"{self._jobname}.log")
        self._append_log(f"\n===== {stage} =====\n$ {' '.join(command)}\n")
        self.process.setWorkingDirectory(str(cwd))
        self.process.setProcessEnvironment(self._environment())
        self.process.setProgram(command[0])
        self.process.setArguments(command[1:])
        self.process.start()

    def _insert_bibliography_stage(self) -> bool:
        assert self._build_dir is not None
        try:
            required, required_by = inspect_bibliography(self._build_dir, self._jobname)
        except OSError as error:
            self._append_log(f"\n! Full Build could not read bibliography control files: {error}\n")
            self._pipeline.clear()
            self._emit_finished(False, "")
            return False
        if required is None:
            self._append_log("\nBibliography inspection: no stage required.\n")
            return True
        tools = self.available_bibliography_tools()
        label = {"biber": "Biber", "bibtex": "BibTeX"}[required]
        self._append_log(f"\nBibliography inspection: {label} required by {required_by!r}.\n")
        if required not in tools:
            self._append_log(f"\n! Full Build requires {label}, but the executable was not found.\n")
            self._pipeline.clear()
            self._emit_finished(False, "")
            return False
        self._pipeline.insert(0, (label, [tools[required], self._jobname], self._build_dir))
        return True

    def _read_output(self) -> None:
        self._append_log(bytes(self.process.readAllStandardOutput()).decode(errors="replace"))

    def _read_error(self) -> None:
        self._append_log(bytes(self.process.readAllStandardError()).decode(errors="replace"))

    def _append_log(self, text: str) -> None:
        self._log.append(text)

    def _process_error(self, error) -> None:
        if self._cancelled or self._finish_emitted:
            return
        self._append_log(f"\nTexdillo Pad could not start or continue {self._current_stage}.\n")
        self._pipeline.clear()
        if self.process.state() == QProcess.ProcessState.NotRunning:
            self._emit_finished(False, "")
        else:
            self.process.kill()

    def _process_finished(self, exit_code: int, _status) -> None:
        if self._finish_emitted:
            return
        self._read_output()
        self._read_error()
        if self._cancelled:
            self._emit_finished(False, "")
            return
        if exit_code != 0 or _status == QProcess.ExitStatus.CrashExit:
            self._append_log(f"\n{self._current_stage} exited with code {exit_code}.\n")
            self._emit_finished(False, "")
            return
        if self._pipeline:
            self._stage_timer.start(0)
        else:
            self._finish_pipeline()

    def _finish_pipeline(self) -> None:
        assert self._build_dir is not None
        pdf = self._build_dir / f"{self._jobname}.pdf"
        if not pdf.is_file():
            self._append_log("\nCompilation completed without producing a PDF.\n")
            self._emit_finished(False, "")
            return
        try:
            if pdf.stat().st_size > MAX_PREVIEW_PDF_BYTES:
                self._append_log("\nThe generated PDF exceeds the 512 MiB preview safety limit.\n")
                self._emit_finished(False, "")
                return
        except OSError as error:
            self._append_log(f"\nCould not inspect generated PDF: {error}\n")
            self._emit_finished(False, "")
            return
        if self._full:
            assessment = (assess_final_log(self._build_dir / f"{self._jobname}.log", self._final_log_previous)
                          if self._current_stage == "LaTeX pass 3" else INCOMPLETE)
            self._warning_result = (self._request, assessment)
            if assessment == UNRESOLVED:
                self._append_log("\nLaTeX Warning: Unresolved citations or references remain after the final pass.\n")
            elif assessment == INCOMPLETE:
                self._append_log("\nLaTeX Warning: Final-pass reference assessment incomplete; check Diagnostics.\n")
            else:
                self._append_log("\nFull Build: no recognised unresolved-reference warnings in the final log.\n")
        self._emit_finished(True, str(pdf))

    def warning_for(self, request: CompileRequest) -> str:
        """Only expose the successful assessment belonging to this request."""
        if self._warning_result is not None and self._warning_result[0] == request:
            return self._warning_result[1]
        return INCOMPLETE if request.full else CLEAR

    def _emit_finished(self, success: bool, pdf_path: str) -> None:
        if self._finish_emitted:
            return
        self._finish_emitted = True
        self._stage_timer.stop()
        # Every terminal build outcome shares the same retention policy.
        prune_build_generations(self._root, keep=3)
        log = self._log.text()
        request, full, cancelled = self._request, self._full, self._cancelled
        self._current_stage = ""
        self._busy = False
        self.compile_finished.emit(success, pdf_path, log, full)
        self.request_finished.emit(request, success, pdf_path, log, cancelled)
