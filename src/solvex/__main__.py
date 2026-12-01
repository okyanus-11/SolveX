"""Launch the SOLVEX desktop application."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from PySide6.QtCore import QTimer

from solvex import __version__
from solvex.app.application import create_application
from solvex.app.dependencies import build_services
from solvex.core.configuration import app_data_dir
from solvex.logging_setup import configure_logging
from solvex.ui.main_window import MainWindow


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)

    if "--version" in arguments:
        print(f"SOLVEX {__version__}")
        return 0

    configure_logging()
    app = create_application()
    database_path = app_data_dir() / "solvex.sqlite3"
    window = MainWindow(build_services(database_path=database_path))
    window.show()

    if "--smoke-test" in arguments:
        QTimer.singleShot(250, app.quit)

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
