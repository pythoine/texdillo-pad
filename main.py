#!/usr/bin/env python3
"""Canonical Texdillo Pad source and freezer entry point."""
from __future__ import annotations

import sys


def main() -> int:
    if "--version" in sys.argv[1:]:
        from texdillo_pad import APP_NAME, APP_VERSION

        print(f"{APP_NAME} {APP_VERSION}")
        return 0

    from texdillo_pad.app import main as application_main

    return application_main()


if __name__ == "__main__":
    raise SystemExit(main())
