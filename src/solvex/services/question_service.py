"""Application service that connects user input to the orchestrator."""

from __future__ import annotations

import logging
import threading

from solvex.core.models import AssistanceMode, SolveOutcome, Subject
from solvex.core.orchestrator import Orchestrator
from solvex.core.question_parser import QuestionParser
from solvex.database.repositories import HistoryRepository

logger = logging.getLogger(__name__)


class QuestionService:
    """The only solving entry point used by the presentation layer."""

    def __init__(
        self,
        parser: QuestionParser,
        orchestrator: Orchestrator,
        history: HistoryRepository | None = None,
    ) -> None:
        self._parser = parser
        self._orchestrator = orchestrator
        self._history = history

    def solve(
        self,
        text: str,
        mode: AssistanceMode = AssistanceMode.LEARN,
        subject_hint: Subject | None = None,
        cancel_event: threading.Event | None = None,
        source_type: str = "text",
    ) -> SolveOutcome:
        question = self._parser.parse(text, subject_hint=subject_hint)
        outcome = self._orchestrator.process(question, mode, cancel_event)
        if self._history is not None:
            try:
                self._history.save_outcome(outcome, source_type=source_type)
            except Exception:
                # A local storage failure must never hide a correctly computed answer.
                logger.exception("Could not save the solved question to history")
        return outcome
