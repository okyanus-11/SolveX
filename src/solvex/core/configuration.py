"""Filesystem locations used by the application."""

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "SOLVEX"


def _local_app_data_root() -> Path:
    windows_root = os.environ.get("LOCALAPPDATA")
    if windows_root:
        return Path(windows_root)
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))


def app_data_dir() -> Path:
    """Return the per-user application data directory without creating it."""

    return _local_app_data_root() / APP_NAME


def log_dir() -> Path:
    """Return the per-user log directory without creating it."""

    return app_data_dir() / "logs"


def ensure_log_dir() -> Path:
    """Create and return the log directory."""

    directory = log_dir()
    directory.mkdir(parents=True, exist_ok=True)
    return directory
