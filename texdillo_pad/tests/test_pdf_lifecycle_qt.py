"""Native lifecycle cases isolated in child processes; a Qt abort fails its case.

Use QT_QPA_PLATFORM=wayland (or xcb) in a real desktop session. Otherwise
use the offscreen plugin. These are tests, not claims of desktop certification.
"""
from __future__ import annotations

import os
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PyQt6.QtCore import QObject, QTimer, pyqtSignal, QT_VERSION_STR, PYQT_VERSION_STR, qVersion
    from PyQt6.QtGui import QPdfWriter, QPainter
    from PyQt6.QtPdf import QPdfDocument
    from PyQt6.QtPrintSupport import QPrinter
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
    from texdillo_pad.pdf_preview import PDF_AVAILABLE, PdfPreview, PdfRetirement
    from texdillo_pad.build_cleanup import PreviewStore
    from texdillo_pad.app import TexdilloPadWindow
except ImportError:
    PDF_AVAILABLE = False

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(PDF_AVAILABLE, "PyQt6/QtPdf unavailable")
class NativePdfLifecycleTests(unittest.TestCase):
    def run_worker(self, case):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(ROOT),
                       XDG_CONFIG_HOME=tmp, APPDATA=tmp)
            result = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", case],
                                    cwd=ROOT, env=env, capture_output=True, text=True, timeout=240)
        print(result.stdout, end="", flush=True)
        self.assertEqual(result.returncode, 0, f"{case}: exit {result.returncode}\n{result.stdout}\n{result.stderr}")

    def test_100_replacements_and_invalid_candidates(self):
        self.run_worker("replacement")

    def test_100_clear_load_cycles(self):
        self.run_worker("clear")

    def test_view_modes_diagnostics_and_output(self):
        self.run_worker("window")

    def test_retirement_order_and_deferred_shutdown(self):
        self.run_worker("retirement")

    def test_cancel_and_final_window_close(self):
        self.run_worker("shutdown")


def fixture(path):
    writer = QPdfWriter(str(path))
    painter = QPainter(writer)
    assert painter.isActive()
    painter.drawText(100, 100, "Texdillo native regression")
    painter.end()
    del writer
    return path


def pump_until(app, predicate):
    for _ in range(1500):
        app.processEvents()
        if predicate():
            return
        QTest.qWait(10)
    raise AssertionError("Timed out waiting for native PDF lifecycle")


def accept(app, preview, store, path, number):
    target = store.stage(path, number)
    assert preview.load_pdf(target, token=number)[0]
    pump_until(app, lambda: preview.current_path() == target and preview.is_ready())
    assert preview.view.document() is preview.document
    assert target.is_file()
    return target


def replacement(app, source, broken, clear):
    store = PreviewStore()
    preview = PdfPreview(store=store)
    preview.resize(600, 500)
    preview.show()
    app.processEvents()
    view = preview.view
    assert view.isVisible()
    for n in range(1, 101):
        current = accept(app, preview, store, source, n * 2)
        assert preview.view is view and view.isVisible()
        assert preview.placeholder.isHidden()
        if clear:
            preview.clear()
            assert preview.document is None and not preview.is_ready()
            assert view.document() is preview._empty_document
            assert not preview.placeholder.isHidden()
        else:
            invalid = store.stage(broken, n * 2 + 1)
            started, _ = preview.load_pdf(invalid, token=-n)
            if started:
                pump_until(app, lambda: preview._candidate is None)
            assert preview.current_path() == current and current.exists()
            assert preview.is_ready()
        app.processEvents()
        assert view.isVisible()
    if not clear:
        obsolete = store.stage(source, 202)
        assert preview.load_pdf(obsolete, token=202, validator=lambda _token: False)[0]
        pump_until(app, lambda: preview._candidate is None)
        assert preview.current_path() == current
        cancelled = store.stage(source, 203)
        assert preview.load_pdf(cancelled, token=203)[0]
        preview.cancel_candidate()
        app.processEvents()
        assert preview.current_path() == current and view.document() is preview.document
    preview.shutdown()
    preview.close()
    pump_until(app, lambda: not store.root.exists())


def window_case(app, source, root):
    window = TexdilloPadWindow()
    window.live_preview_action.setChecked(False)
    window.live_timer.stop()
    window.set_view_mode("split", save=False)
    window.show()
    app.processEvents()
    view = window.preview.view
    with patch.object(window.compiler, "compile_snapshot", return_value=True):
        window.set_view_mode("source", save=False)
        window.compile_document(full=False, force=True)
        request = window.compile_state.active
        window._compile_finished(request, True, str(source), "fixture", False)
        pump_until(app, lambda: window.compile_state.active is None)
    assert window.preview.is_ready() and not view.isVisible()
    window.set_view_mode("split", save=False)
    app.processEvents()
    doc = window.preview.document
    path = window.preview.current_path()
    for n in range(100):
        window.set_view_mode("source", save=False)
        window.set_view_mode("preview", save=False)
        window.set_view_mode("split", save=False)
        window.preview.set_continuous(n % 2 == 0)
        window.preview.fit_page()
        window.preview.fit_width()
        window.preview.set_zoom(1.1)
        window.preview.page_step(1)
        app.processEvents()
        assert window.preview.document is doc and window.preview.view is view
        size = view.viewport().size()
        window.show_diagnostics_action.trigger()
        app.processEvents()
        assert window.diagnostics_dialog.isVisible()
        assert view.document() is doc and window.preview.view is view
        sizes = window.diagnostics_splitter.sizes()
        window.diagnostics_splitter.setSizes([max(1, sum(sizes) - 220), 220])
        app.processEvents()
        assert view.document() is doc
        window.show_diagnostics_action.trigger()
        app.processEvents()
        assert view.viewport().size() == size and view.document() is doc
    output = root / "printed.pdf"
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(output))
    assert window.preview.render_to_printer(printer)[0]
    assert output.stat().st_size > 0
    # A source revision change during modal selection must abort while the
    # selected PDF is still leased. This is not a real printer dialog test.
    def choose(*_args, **_kwargs):
        window.compile_state.edit()
        assert path.is_file()
        return str(root / "unexpected.pdf"), ""
    with patch("texdillo_pad.app.QFileDialog.getSaveFileName", side_effect=choose), \
         patch("texdillo_pad.app.show_message") as message:
        window.export_pdf()
        message.assert_called_once()
    assert not (root / "unexpected.pdf").exists()
    assert path.exists()
    window.editor.document().setModified(False)
    store = window.preview_store
    window.close()
    pump_until(app, lambda: not store.root.exists())


def retirement_case(app, source):
    # Delayed status delivery is explicitly simulated; actual QPdfDocument
    # release is exercised separately in replacement/clear/window cases.
    class DelayedDocument(QObject):
        statusChanged = pyqtSignal(object)
        def __init__(self, parent):
            super().__init__(parent)
            self.value = QPdfDocument.Status.Ready
            self.close_count = 0
        def status(self):
            return self.value
        def close(self):
            assert self.receivers(self.statusChanged) > 0
            self.close_count += 1
            self.value = QPdfDocument.Status.Unloading
            self.statusChanged.emit(self.value)
        def release(self):
            self.value = QPdfDocument.Status.Null
            self.statusChanged.emit(self.value)

    store = PreviewStore()
    manager = PdfRetirement(store)
    path = store.stage(source, 1)
    store.pin(path)
    doc = DelayedDocument(manager)
    with manager.borrow(doc):
        manager.retire(doc, path)
        manager.retire(doc, path)
        assert doc.close_count == 0 and path.exists()
        manager.shutdown()
        assert path.exists()
    assert doc.close_count == 1 and path.exists()
    app.processEvents()
    assert path.exists()
    doc.release()
    pump_until(app, lambda: not store.root.exists())


def shutdown_case(app, source):
    first = TexdilloPadWindow()
    second = TexdilloPadWindow()
    first.live_preview_action.setChecked(False)
    second.live_preview_action.setChecked(False)
    first.show()
    second.show()
    app.processEvents()
    active = accept(app, second.preview, second.preview_store, source, 1)
    candidate = first.preview_store.stage(source, 1)
    assert first.preview.load_pdf(candidate, token=1)[0]
    first.show_diagnostics_action.trigger()
    first.editor.document().setModified(False)
    first_store = first.preview_store
    first.close()
    pump_until(app, lambda: not first_store.root.exists())
    assert second.preview.is_ready() and active.exists()
    # Exit the real final-window event loop with a pending candidate.
    second_store = second.preview_store
    candidate = second_store.stage(source, 2)
    second.editor.document().setModified(False)
    QTimer.singleShot(0, second.close)
    assert second.preview.load_pdf(candidate, token=2)[0]
    assert app.exec() == 0
    # If native release is deferred beyond final event-loop exit, the store
    # deliberately remains. This does not certify the final cleanup branch.
    if second_store.root.exists():
        print("Final-window release deferred; private preview directory retained", flush=True)


def worker(case):
    app = QApplication([])
    print(f"{case}: OS={platform.platform()} Python={platform.python_version()} "
          f"PyQt={PYQT_VERSION_STR} Qt-build={QT_VERSION_STR} Qt-runtime={qVersion()} "
          f"QPA={app.platformName()}", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = fixture(root / "fixture.pdf")
        broken = root / "invalid.pdf"
        broken.write_bytes(b"not a PDF")
        if case in {"replacement", "clear"}:
            replacement(app, source, broken, case == "clear")
        elif case == "window":
            window_case(app, source, root)
        elif case == "retirement":
            retirement_case(app, source)
        elif case == "shutdown":
            shutdown_case(app, source)
        else:
            raise ValueError(case)
    print(f"{case}: PASS", flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        worker(sys.argv[2])
    else:
        unittest.main()
