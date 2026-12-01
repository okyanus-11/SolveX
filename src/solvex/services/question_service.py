"""Application service that connects user input to the orchestrator."""

from __future__ import annotations

import logging
import threading

from solvex.checking.checker import AnswerChecker
from solvex.core.models import AssistanceMode, SolveOutcome, Subject
from solvex.core.orchestrator import Orchestrator
from solvex.core.question_parser import QuestionParser
from solvex.database.repositories import HistoryRepository
from solvex.explanation.builder import ExplanationBuilder

logger = logging.getLogger(__name__)


class QuestionService:
    """The only solving entry point used by the presentation layer."""

    def __init__(
        self,
        parser: QuestionParser,
        orchestrator: Orchestrator,
        history: HistoryRepository | None = None,
        explanations: ExplanationBuilder | None = None,
    ) -> None:
        self._parser = parser
        self._orchestrator = orchestrator
        self._history = history
        self._explanations = explanations or ExplanationBuilder()
        self._checker = AnswerChecker()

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
        self._save(outcome, source_type)
        return outcome

    def check(
        self,
        text: str,
        attempt: str,
        subject_hint: Subject | None = None,
        cancel_event: threading.Event | None = None,
        source_type: str = "text",
    ) -> SolveOutcome:
        """Solve the question, compare the final answer, and explain the comparison."""

        question = self._parser.parse(text, subject_hint=subject_hint)
        base = self._orchestrator.process(question, AssistanceMode.LEARN, cancel_event)
        report = self._checker.check(base, attempt)
        explanation = self._explanations.build_check(base.question, base.solution, report)
        outcome = SolveOutcome(
            question=base.question,
            solution=base.solution,
            explanation=explanation,
            check=report,
        )
        self._save(outcome, source_type)
        return outcome

    def _save(self, outcome: SolveOutcome, source_type: str) -> None:
        if self._history is None:
            return
        try:
            self._history.save_outcome(outcome, source_type=source_type)
        except Exception:
            # A local storage failure must never hide a correctly computed answer.
            logger.exception("Could not save the solved question to history")
