"""PyInstaller entry point for the Windows desktop build."""

from __future__ import annotations

import multiprocessing

from solvex.__main__ import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
