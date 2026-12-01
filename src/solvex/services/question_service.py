"""Application service that connects user input to the orchestrator."""

from __future__ import annotations

import threading

from solvex.core.models import AssistanceMode, SolveOutcome, Subject
from solvex.core.orchestrator import Orchestrator
from solvex.core.question_parser import QuestionParser


class QuestionService:
    """The only solving entry point used by the presentation layer."""

    def __init__(self, parser: QuestionParser, orchestrator: Orchestrator) -> None:
        self._parser = parser
        self._orchestrator = orchestrator

    def solve(
        self,
        text: str,
        mode: AssistanceMode = AssistanceMode.LEARN,
        subject_hint: Subject | None = None,
        cancel_event: threading.Event | None = None,
    ) -> SolveOutcome:
        question = self._parser.parse(text, subject_hint=subject_hint)
        return self._orchestrator.process(question, mode, cancel_event)
