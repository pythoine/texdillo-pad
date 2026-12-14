"""Portapad-derived Qt PDF preview surface used by Texdillo Pad."""
from __future__ import annotations

import math
import os
from contextlib import contextmanager
from pathlib import Path

from PyQt6.QtCore import QObject, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPainter
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

try:
    from PyQt6.QtPdf import QPdfDocument
    from PyQt6.QtPdfWidgets import QPdfView
    PDF_AVAILABLE = True
    PDF_IMPORT_ERROR = None
except ImportError as error:
    QPdfDocument = None
    QPdfView = QWidget
    PDF_AVAILABLE = False
    PDF_IMPORT_ERROR = error

from texdillo_pad.build_cleanup import PreviewStore

MIN_ZOOM = 0.10
MAX_ZOOM = 8.00
ZOOM_STEP = math.sqrt(2.0)
MAX_PRINT_RENDER_DIMENSION = 4096


class PreviewPdfView(QPdfView):
    """QPdfView with Portapad-style Ctrl+wheel zoom and page-key ownership."""
    zoom_steps = pyqtSignal(int)

    def wheelEvent(self, event) -> None:  # noqa: N802
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta:
                self.zoom_steps.emit(1 if delta > 0 else -1)
                event.accept()
                return
        super().wheelEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_PageDown, Qt.Key.Key_PageUp):
            owner = self.window()
            if hasattr(owner, "preview_page_step"):
                owner.preview_page_step(1 if event.key() == Qt.Key.Key_PageDown else -1)
                event.accept()
                return
        super().keyPressEvent(event)


class PdfRetirement(QObject):
    """Application-owned native leases; never call back into a closing window."""

    def __init__(self, store: PreviewStore) -> None:
        super().__init__(QApplication.instance())
        self.store = store
        self.documents = {}
        self._borrowed = {}
        self._close_started = set()
        self._in_close = set()
        self.closing = False
        self._drain_timer = QTimer(self)
        self._drain_timer.setSingleShot(True)
        self._drain_timer.timeout.connect(self._drain)

    def retire(self, document, path: Path | None) -> None:
        if document is None or getattr(document, "_texdillo_retired", False):
            return
        document._texdillo_retired = True
        self.documents[document] = path
        if not self._borrowed.get(document):
            self._start_close(document)

    def _start_close(self, document) -> None:
        if document in self._close_started:
            return
        self._close_started.add(document)
        # A document is never attached to the view at this point. Monitor
        # before close(), including synchronous Null notifications.
        document.statusChanged.connect(self._status_changed)
        self._in_close.add(document)
        try:
            document.close()
        finally:
            self._in_close.discard(document)
        self._drain()

    @contextmanager
    def borrow(self, document):
        self._borrowed[document] = self._borrowed.get(document, 0) + 1
        try:
            yield document
        finally:
            count = self._borrowed[document] - 1
            if count:
                self._borrowed[document] = count
            else:
                del self._borrowed[document]
                if document in self.documents:
                    self._start_close(document)

    def _status_changed(self, _status) -> None:
        self._drain_timer.start(0)

    def _drain(self) -> None:
        for document, path in tuple(self.documents.items()):
            if (document not in self._close_started or document in self._in_close
                    or document.status() != QPdfDocument.Status.Null):
                continue
            document.statusChanged.disconnect(self._status_changed)
            del self.documents[document]
            self._close_started.remove(document)
            document.deleteLater()
            if path is not None:
                self.store.unpin(path)
        self.store.retain(None)
        if self.closing and not self.documents and not self._borrowed:
            self.deleteLater()

    def shutdown(self) -> None:
        self.closing = True
        self.store.close()
        self._drain()
        # If the final event loop exits before Null, leave the private
        # temporary directory intact; OS teardown is not a release signal.


class PdfPreview(QWidget):
    """One resident view, an empty attachment and independently validated PDFs."""
    ready_changed = pyqtSignal(bool)
    page_changed = pyqtSignal(int, int)
    zoom_changed = pyqtSignal(int)
    candidate_finished = pyqtSignal(object, bool, str)

    def __init__(self, parent=None, *, store: PreviewStore | None = None) -> None:
        super().__init__(parent)
        self.store = store if store is not None else PreviewStore()
        self._closing = False
        self._transitioning = False
        self._retirement = PdfRetirement(self.store) if PDF_AVAILABLE else None
        self._empty_document = None
        self._path: Path | None = None
        self._candidate = None
        self._candidate_path: Path | None = None
        self._candidate_token = None
        self._candidate_validator = None
        self._candidate_status_timer = QTimer(self)
        self._candidate_status_timer.setSingleShot(True)
        self._candidate_status_timer.timeout.connect(self._process_candidate_status)
        self._candidate_timer = QTimer(self)
        self._candidate_timer.setSingleShot(True)
        self._candidate_timer.timeout.connect(self._candidate_timeout)
        self._last_error = ""
        self._continuous = True
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.setMinimumWidth(220)
        self.document = None  # committed active document, not the empty attachment
        self.view = None
        if PDF_AVAILABLE:
            self.view = PreviewPdfView(self)
            layout.addWidget(self.view)
            # A real empty document avoids unverified setDocument(None) behavior.
            # It owns no backing file and lives with the view.
            self._empty_document = QPdfDocument(self.view)
            self.view.setDocument(self._empty_document)
            self.view.setPageMode(QPdfView.PageMode.MultiPage)
            self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
            self.view.zoom_steps.connect(self.zoom_by_steps)
            self.view.zoomFactorChanged.connect(self._on_zoom_changed)
            self.view.pageNavigator().currentPageChanged.connect(self._on_page_changed)

        self.placeholder = QLabel(
            "Compile a .tex document to display its print view here.", self
        )
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder.setWordWrap(True)
        self.placeholder.setAutoFillBackground(True)
        self.placeholder.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.placeholder.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.placeholder.setGeometry(self.rect())
        self.placeholder.raise_()
        if not PDF_AVAILABLE:
            self.placeholder.setText(
                "Qt PDF is unavailable. Install PyQt6 with QtPdf support to use the print view."
            )

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "placeholder"):
            self.placeholder.setGeometry(self.rect())

    def _on_zoom_changed(self, _factor: float) -> None:
        if not self._transitioning and not self._closing and self.view is not None:
            self.zoom_changed.emit(round(self.view.zoomFactor() * 100))

    def is_ready(self) -> bool:
        return bool(
            PDF_AVAILABLE
            and not self._closing
            and not self._transitioning
            and self.document is not None
            and self.document.status() == QPdfDocument.Status.Ready
            and self.document.pageCount() > 0
        )

    def current_path(self) -> Path | None:
        return self._path

    def protected_paths(self) -> set[Path]:
        retiring = self._retirement.documents.values() if self._retirement is not None else ()
        return {path for path in (self._path, self._candidate_path, *retiring) if path is not None}

    def cancel_candidate(self) -> None:
        self._candidate_timer.stop()
        self._candidate_status_timer.stop()
        candidate = self._candidate
        path = self._candidate_path
        self._candidate = None
        self._candidate_path = None
        self._candidate_token = None
        self._candidate_validator = None
        if candidate is not None:
            candidate.statusChanged.disconnect(self._candidate_status_changed)
            self._retirement.retire(candidate, path)

    def _detach_active(self) -> None:
        old, old_path = self.document, self._path
        if old is None:
            return
        self.view.setDocument(self._empty_document)
        self.document, self._path = None, None
        self._retirement.retire(old, old_path)

    def clear(self, message: str | None = None) -> None:
        if self._closing or self._transitioning:
            return
        self._transitioning = True
        try:
            self.cancel_candidate()
            self._detach_active()
            if message:
                self.placeholder.setText(message)
            self.placeholder.show()
            self.placeholder.raise_()
        finally:
            self._transitioning = False
        self.ready_changed.emit(False)
        self.page_changed.emit(0, 0)

    def shutdown(self) -> None:
        if self._closing:
            return
        self._closing = True
        self.cancel_candidate()
        self._detach_active()
        if self._retirement is not None:
            self._retirement.shutdown()
            self._retirement = None
        else:
            self.store.close()

    def load_pdf(self, path: str | os.PathLike[str], *, token=None, validator=None) -> tuple[bool, str]:
        if not PDF_AVAILABLE or self.view is None or self._closing or self._transitioning:
            return False, "Qt PDF is unavailable."
        target = Path(path)
        if not target.is_file():
            return False, "The compiled PDF could not be found."
        self.store.pin(target)
        self.cancel_candidate()
        candidate = QPdfDocument(self._retirement)
        self._candidate = candidate
        self._candidate_path = target
        self._candidate_token = token
        self._candidate_validator = validator
        # Do not close, detach or hide the active document while validating a candidate.
        candidate.statusChanged.connect(self._candidate_status_changed)
        error = candidate.load(str(target))
        no_error = getattr(QPdfDocument.Error, "None_", getattr(QPdfDocument.Error, "None", None))
        data_pending = getattr(QPdfDocument.Error, "DataNotYetAvailable", object())
        if error not in (no_error, data_pending):
            self.cancel_candidate()
            return False, f"The compiled PDF could not be loaded ({error})."
        self._candidate_timer.start(15000)
        self._queue_candidate_status(candidate)
        return True, ""

    def _candidate_status_changed(self, _status) -> None:
        self._queue_candidate_status(self.sender())

    def _queue_candidate_status(self, candidate) -> None:
        # Context-bound queued processing: callbacks for cancelled/replaced documents do nothing.
        if not self._closing and candidate is not None and candidate is self._candidate:
            self._candidate_status_timer.start(0)

    def _candidate_timeout(self) -> None:
        if self._candidate is not None:
            self._reject_candidate("PDF loading timed out.")

    def _reject_candidate(self, message: str) -> None:
        token = self._candidate_token
        self.cancel_candidate()
        self.candidate_finished.emit(token, False, message)

    def _process_candidate_status(self) -> None:
        candidate = self._candidate
        if candidate is None or self._closing or self._transitioning:
            return
        status = candidate.status()
        if status == QPdfDocument.Status.Error:
            self._reject_candidate("The compiled PDF could not be loaded by Qt PDF.")
        elif status == QPdfDocument.Status.Ready:
            if candidate.pageCount() <= 0:
                self._reject_candidate("The compiled PDF contains no pages.")
                return
            if self._candidate_validator is not None and not self._candidate_validator(self._candidate_token):
                self._reject_candidate("Build result is obsolete.")
                return
            if self._candidate_path is None or not self._candidate_path.is_file():
                self._reject_candidate("The compiled PDF could not be found.")
                return
            token = self._candidate_token
            path = self._candidate_path
            old = self.document
            old_path = self._path
            self._transitioning = True
            try:
                self._candidate_timer.stop()
                self._candidate_status_timer.stop()
                candidate.statusChanged.disconnect(self._candidate_status_changed)
                self.view.setDocument(candidate)
                self.document = candidate
                self._path = path
                self._candidate = None
                self._candidate_path = None
                self._candidate_token = None
                self._candidate_validator = None
                self.placeholder.hide()
                if self.view.zoomMode() != QPdfView.ZoomMode.FitToWidth:
                    self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
                self._retirement.retire(old, old_path)
            finally:
                self._transitioning = False
            self.candidate_finished.emit(token, True, "")
            if not self._closing and self.document is candidate:
                self.ready_changed.emit(True)
                self._on_page_changed(self.view.pageNavigator().currentPage())
                self._on_zoom_changed(self.view.zoomFactor())

    def _on_page_changed(self, _page: int) -> None:
        if self._transitioning or self._closing:
            return
        total = self.document.pageCount() if self.document is not None else 0
        page = self.view.pageNavigator().currentPage() if total else 0
        self.page_changed.emit(max(1, min(page + 1, total)) if total else 0, total)

    def fit_width(self) -> None:
        if self.view is not None:
            self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)

    def fit_page(self) -> None:
        if self.view is not None:
            self.view.setZoomMode(QPdfView.ZoomMode.FitInView)

    def actual_size(self) -> None:
        self.set_zoom(1.0)

    def set_zoom(self, factor: float) -> None:
        if self.view is None or not self.is_ready():
            return
        factor = max(MIN_ZOOM, min(MAX_ZOOM, float(factor)))
        self.view.setZoomMode(QPdfView.ZoomMode.Custom)
        self.view.setZoomFactor(factor)

    def zoom_by_steps(self, steps: int) -> None:
        if self.view is None or not self.is_ready():
            return
        factor = self.view.zoomFactor() * (ZOOM_STEP ** int(steps))
        self.set_zoom(factor)

    def set_continuous(self, continuous: bool) -> None:
        self._continuous = bool(continuous)
        if self.view is not None and not self._closing:
            mode = QPdfView.PageMode.MultiPage if self._continuous else QPdfView.PageMode.SinglePage
            if self.view.pageMode() != mode:
                self.view.setPageMode(mode)

    def page_step(self, amount: int) -> None:
        if self.view is None or not self.is_ready():
            return
        navigator = self.view.pageNavigator()
        current = navigator.currentPage()
        target = max(0, min(self.document.pageCount() - 1, current + int(amount)))
        navigator.jump(target, navigator.currentLocation(), navigator.currentZoom())

    def render_to_printer(self, printer: QPrinter) -> tuple[bool, str]:
        if not self.is_ready() or self.document is None:
            return False, "There is no compiled PDF to print."
        document = self.document
        with self._retirement.borrow(document):
            return self._render_document_to_printer(document, printer)

    def _render_document_to_printer(self, document, printer: QPrinter) -> tuple[bool, str]:
        page_count = document.pageCount()
        first = printer.fromPage() or 1
        last = printer.toPage() or page_count
        first = max(1, min(first, page_count))
        last = max(first, min(last, page_count))
        painter = QPainter()
        try:
            if not painter.begin(printer):
                raise RuntimeError("Could not initialise the printer.")
            resolution = max(1, printer.resolution())
            for page_number in range(first - 1, last):
                if page_number > first - 1 and not printer.newPage():
                    raise RuntimeError("The printer could not start a new page.")
                paint_rect = printer.pageLayout().paintRectPixels(resolution)
                page_size = document.pagePointSize(page_number)
                dimensions = (
                    paint_rect.width(), paint_rect.height(), page_size.width(), page_size.height()
                )
                if any(not math.isfinite(float(v)) for v in dimensions) or min(dimensions) <= 0:
                    raise RuntimeError(f"Page {page_number + 1} has invalid print dimensions.")
                scale = min(
                    paint_rect.width() / page_size.width(),
                    paint_rect.height() / page_size.height(),
                )
                target_width = page_size.width() * scale
                target_height = page_size.height() * scale
                render_width = max(1, int(round(target_width)))
                render_height = max(1, int(round(target_height)))
                largest = max(render_width, render_height)
                if largest > MAX_PRINT_RENDER_DIMENSION:
                    reduction = MAX_PRINT_RENDER_DIMENSION / largest
                    render_width = max(1, int(round(render_width * reduction)))
                    render_height = max(1, int(round(render_height * reduction)))
                image = document.render(page_number, QSize(render_width, render_height))
                if image.isNull():
                    raise RuntimeError(f"Page {page_number + 1} could not be rendered.")
                x = paint_rect.x() + (paint_rect.width() - target_width) / 2
                y = paint_rect.y() + (paint_rect.height() - target_height) / 2
                painter.drawImage(QRectF(x, y, target_width, target_height), image)
            return True, ""
        except Exception as error:
            return False, str(error) or "The print job could not be completed."
        finally:
            if painter.isActive():
                painter.end()
