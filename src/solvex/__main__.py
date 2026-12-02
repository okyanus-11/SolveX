"""Launch the SOLVEX desktop application."""

from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from solvex import __version__


def _ocr_self_test() -> int:
    """Exercise the bundled OCR path without opening a window."""

    try:
        from PIL import Image, ImageDraw, ImageFont

        from solvex.documents.service import DocumentService

        with tempfile.TemporaryDirectory(prefix="solvex-ocr-") as directory:
            path = Path(directory) / "ocr-smoke.png"
            image = Image.new("RGB", (1000, 240), "white")
            draw = ImageDraw.Draw(image)
            try:
                font = ImageFont.truetype("arial.ttf", 84)
            except OSError:
                font = ImageFont.load_default()  # type: ignore
            draw.text((35, 55), "SOLVEX 42", fill="black", font=font)
            image.save(path)
            document = DocumentService().extract(path)
            return 0 if any(character.isalnum() for character in document.text) else 1
    except Exception:
        return 1


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)

    version_output = os.environ.get("SOLVEX_VERSION_OUTPUT")
    if version_output:
        Path(version_output).write_text(f"SOLVEX {__version__}", encoding="utf-8")
        return 0

    if "--version-file" in arguments:
        index = arguments.index("--version-file")
        if index + 1 >= len(arguments):
            return 2
        Path(arguments[index + 1]).write_text(f"SOLVEX {__version__}", encoding="utf-8")
        return 0

    if "--version" in arguments:
        if sys.stdout is not None:
            print(f"SOLVEX {__version__}")
        return 0

    from solvex.logging_setup import configure_logging

    configure_logging()
    if "--ocr-self-test" in arguments:
        return _ocr_self_test()

    from PySide6.QtCore import QTimer

    from solvex.app.application import create_application
    from solvex.app.dependencies import build_services
    from solvex.core.configuration import app_data_dir
    from solvex.ui.main_window import MainWindow

    app = create_application()
    database_path = app_data_dir() / "solvex.sqlite3"
    window = MainWindow(build_services(database_path=database_path))
    window.show()

    if "--smoke-test" in arguments:
        QTimer.singleShot(250, app.quit)

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
