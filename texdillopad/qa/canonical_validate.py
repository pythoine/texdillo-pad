#!/usr/bin/env python3
from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROGRAM_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PROGRAM_ROOT.parent
TEST_ROOT = PROGRAM_ROOT / "tests"


def require_qt() -> None:
    try:
        from PyQt6.QtPdf import QPdfDocument  # noqa: F401
        from PyQt6.QtPdfWidgets import QPdfView  # noqa: F401
        from PyQt6.QtPrintSupport import QPrinter  # noqa: F401
        from PyQt6.QtWidgets import QApplication  # noqa: F401
    except Exception as error:
        print(f"CANONICAL VALIDATION: FAIL — PyQt6/QtPdf runtime unavailable: {error}")
        raise SystemExit(2)


def module_suite(paths: list[Path]) -> unittest.TestSuite:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    sys.path.insert(0, str(PROJECT_ROOT))
    sys.path.insert(0, str(TEST_ROOT))
    for path in paths:
        suite.addTests(loader.loadTestsFromName(path.stem))
    return suite


def run_group(label: str, paths: list[Path]) -> tuple[int, int]:
    suite = module_suite(paths)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.failures or result.errors or result.unexpectedSuccesses:
        print(f"{label}: FAIL")
        raise SystemExit(1)
    if result.skipped:
        print(f"{label}: FAIL — canonical release validation permits no skipped tests")
        for test, reason in result.skipped:
            print(f" - {test}: {reason}")
        raise SystemExit(1)
    print(f"{label}: {result.testsRun} passed, 0 skipped")
    return result.testsRun, len(result.skipped)


def main() -> int:
    require_qt()
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    gate = subprocess.run([sys.executable, str(PROGRAM_ROOT / "qa" / "release_check.py")], env=env)
    if gate.returncode != 0:
        return gate.returncode

    all_tests = sorted(TEST_ROOT.glob("test_*.py"))
    qt_tests = [path for path in all_tests if path.stem.endswith("_qt")]
    pure_tests = [path for path in all_tests if path not in qt_tests]
    pure_count, _ = run_group("Pure/unit tests", pure_tests)
    qt_count, _ = run_group("Qt off-screen functional tests", qt_tests)
    print("Static/source release gate: PASS")
    print(f"Canonical test total: {pure_count + qt_count} passed, 0 skipped")
    print("Live touchscreen hardware: NOT PERFORMED")
    print("KDE Plasma global-menu validation: NOT PERFORMED")
    print("Centrally produced package validation: NOT PERFORMED")
    print("CANONICAL VALIDATION: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
