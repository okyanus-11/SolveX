"""Background worker for local PDF and image extraction."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, Signal

from solvex.core.exceptions import SolveCancelled
from solvex.documents.service import DocumentInputError, DocumentService

logger = logging.getLogger(__name__)


class DocumentWorkerSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)
    cancelled = Signal()


class DocumentWorker(QRunnable):
    """Extract a document without blocking the interface thread."""

    def __init__(self, service: DocumentService, path: Path) -> None:
        super().__init__()
        self.signals = DocumentWorkerSignals()
        self._service = service
        self._path = path
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        try:
            document = self._service.extract(self._path, cancel_event=self._cancel_event)
        except SolveCancelled:
            self.signals.cancelled.emit()
        except DocumentInputError as error:
            self.signals.failed.emit(str(error))
        except Exception:
            logger.exception("Unhandled document extraction failure")
            self.signals.failed.emit(
                "SOLVEX could not read this document. Try a clearer image or a text-based PDF."
            )
        else:
            self.signals.finished.emit(document)
