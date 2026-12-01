"""Coordinates the complete question-processing lifecycle."""

from __future__ import annotations

import logging
import threading

from solvex.core.engine_registry import EngineRegistry
from solvex.core.exceptions import SolveCancelled
from solvex.core.models import (
    AssistanceMode,
    ParsedQuestion,
    SolutionResult,
    SolutionStatus,
    SolveOutcome,
    VerificationResult,
    VerificationStatus,
)
from solvex.engines.base.interface import SolveContext
from solvex.engines.base.results import (
    failed_result,
    unsupported_result,
)
from solvex.explanation.builder import ExplanationBuilder
from solvex.verification.verifier import VerificationService

logger = logging.getLogger(__name__)


class Orchestrator:
    """Selects engines and runs solving, verification, and explanation in order."""

    def __init__(
        self,
        registry: EngineRegistry,
        verifier: VerificationService,
        explanations: ExplanationBuilder,
    ) -> None:
        self._registry = registry
        self._verifier = verifier
        self._explanations = explanations

    def process(
        self,
        question: ParsedQuestion,
        mode: AssistanceMode,
        cancel_event: threading.Event | None = None,
    ) -> SolveOutcome:
        context = SolveContext(mode=mode, cancel_event=cancel_event)
        context.check_cancelled()

        if question.subject is None:
            solution = unsupported_result(
                question,
                "orchestrator",
                "SOLVEX could not identify a supported academic subject in this question. "
                "Try a clear mathematics question, or choose Mathematics explicitly.",
            )
            return self._outcome(question, solution, mode)

        engine = self._registry.find(question.subject, question.problem_type)
        if engine is None:
            solution = unsupported_result(
                question,
                "orchestrator",
                f"No solver engine is available for {question.subject.label.lower()} yet.",
            )
            return self._outcome(question, solution, mode)

        validation_errors = engine.validate(question)
        if validation_errors:
            solution = unsupported_result(
                question,
                engine.capabilities.engine_id,
                " ".join(validation_errors),
            )
            return self._outcome(question, solution, mode)

        try:
            solution = engine.solve(question, context)
        except SolveCancelled:
            raise
        except Exception:
            logger.exception("Engine %s failed unexpectedly", engine.capabilities.engine_id)
            solution = failed_result(
                question,
                engine.capabilities.engine_id,
                "The selected solver failed unexpectedly. Try rephrasing the question.",
            )

        if solution.status in (SolutionStatus.SUCCESS, SolutionStatus.PARTIAL):
            context.check_cancelled()
            try:
                verification = self._verifier.verify(question, solution, context)
            except SolveCancelled:
                raise
            except Exception:
                logger.exception("Verification failed unexpectedly")
                verification = VerificationResult(
                    status=VerificationStatus.UNSUPPORTED,
                    notes=["Verification could not be completed because of an internal error."],
                )
            solution = solution.model_copy(update={"verification": verification})

        return self._outcome(question, solution, mode)

    def _outcome(
        self, question: ParsedQuestion, solution: SolutionResult, mode: AssistanceMode
    ) -> SolveOutcome:
        explanation = self._explanations.build(question, solution, mode)
        return SolveOutcome(question=question, solution=solution, explanation=explanation)
