"""Background worker for an explicitly requested AI explanation."""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, QRunnable, Signal, Slot

from solvex.ai.service import AIError, AIExplainer
from solvex.core.models import SolveOutcome

logger = logging.getLogger(__name__)


class AIWorkerSignals(QObject):
    finished = Signal(str, str)
    failed = Signal(str)


class AIWorker(QRunnable):
    def __init__(self, explainer: AIExplainer, outcome: SolveOutcome) -> None:
        super().__init__()
        self._explainer = explainer
        self._outcome = outcome
        self.signals = AIWorkerSignals()

    @Slot()
    def run(self) -> None:
        try:
            explanation = self._explainer.explain(self._outcome)
        except AIError as error:
            self.signals.failed.emit(str(error))
        except Exception:
            logger.exception("The optional AI explanation failed")
            self.signals.failed.emit("The AI explanation could not be generated.")
        else:
            self.signals.finished.emit(explanation.text, explanation.model)
