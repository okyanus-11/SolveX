"""Qt application construction."""

from __future__ import annotations

import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from solvex import __version__
from solvex.core.configuration import APP_NAME


def create_application() -> QApplication:
    """Create or return the QApplication with SOLVEX identity and styling defaults."""

    existing = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing

    app = QApplication([sys.argv[0]])
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    return app
