"""Subject-based verification dispatch."""

from __future__ import annotations

from typing import Protocol

from solvex.core.models import (
    ParsedQuestion,
    SolutionResult,
    SolutionStatus,
    Subject,
    VerificationResult,
    VerificationStatus,
)
from solvex.engines.base.interface import SolveContext


class SubjectVerifier(Protocol):
    def verify(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult: ...


class VerificationService:
    """Runs independent checks only when an engine produced a usable result."""

    def __init__(self) -> None:
        self._verifiers: dict[Subject, SubjectVerifier] = {}

    def register(self, subject: Subject, verifier: SubjectVerifier) -> None:
        if subject in self._verifiers:
            raise ValueError(f"A verifier for {subject.value} is already registered.")
        self._verifiers[subject] = verifier

    def verify(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        context.check_cancelled()

        if solution.status not in (SolutionStatus.SUCCESS, SolutionStatus.PARTIAL):
            return VerificationResult(
                status=VerificationStatus.UNSUPPORTED,
                notes=["Solving did not produce a result, so there was nothing to verify."],
            )

        if question.subject is None:
            return VerificationResult(
                status=VerificationStatus.UNSUPPORTED,
                notes=["The subject could not be identified, so no verifier was selected."],
            )

        verifier = self._verifiers.get(question.subject)
        if verifier is None:
            return VerificationResult(
                status=VerificationStatus.UNSUPPORTED,
                notes=[
                    f"No independent verifier is registered for "
                    f"{question.subject.label.lower()} yet."
                ],
            )

        result = verifier.verify(question, solution, context)
        context.check_cancelled()
        return result
