"""Background solve worker."""

from __future__ import annotations

import logging
import threading

from PySide6.QtCore import QObject, QRunnable, Signal

from solvex.core.exceptions import SolveCancelled
from solvex.core.models import AssistanceMode, Subject
from solvex.services.question_service import QuestionService

logger = logging.getLogger(__name__)


class SolveWorkerSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)
    cancelled = Signal()


class SolveWorker(QRunnable):
    """A single solve request executed on Qt's thread pool."""

    def __init__(
        self,
        service: QuestionService,
        text: str,
        mode: AssistanceMode,
        subject_hint: Subject | None,
        attempt: str = "",
    ) -> None:
        super().__init__()
        self.signals = SolveWorkerSignals()
        self._service = service
        self._text = text
        self._mode = mode
        self._subject_hint = subject_hint
        self._attempt = attempt
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        try:
            if self._mode is AssistanceMode.CHECK:
                outcome = self._service.check(
                    self._text,
                    self._attempt,
                    subject_hint=self._subject_hint,
                    cancel_event=self._cancel_event,
                )
            else:
                outcome = self._service.solve(
                    self._text,
                    mode=self._mode,
                    subject_hint=self._subject_hint,
                    cancel_event=self._cancel_event,
                )
        except SolveCancelled:
            self.signals.cancelled.emit()
        except Exception:
            logger.exception("Unhandled failure while solving")
            self.signals.failed.emit(
                "SOLVEX hit an unexpected problem while solving this question. "
                "Try again or rephrase it."
            )
        else:
            self.signals.finished.emit(outcome)
