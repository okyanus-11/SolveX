"""Local structured logging for diagnostics, with no question content by default."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from solvex.core.configuration import ensure_log_dir

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_configured = False


def configure_logging(level: int = logging.INFO) -> Path:
    """Configure console and rotating file logging once and return the log path."""

    global _configured
    log_file = ensure_log_dir() / "solvex.log"
    if _configured:
        return log_file

    formatter = logging.Formatter(_LOG_FORMAT)
    root = logging.getLogger()
    root.setLevel(level)

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.setLevel(level)

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)

    root.addHandler(console)
    root.addHandler(file_handler)
    _configured = True
    logging.getLogger(__name__).info("Logging initialised at %s", log_file)
    return log_file
