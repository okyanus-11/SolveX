"""Helpers for constructing consistent solution results."""

from __future__ import annotations

from collections.abc import Sequence

from solvex.core.models import (
    ExplanationStep,
    FinalAnswer,
    ParsedQuestion,
    SolutionResult,
    SolutionStatus,
    VerificationResult,
    VerificationStatus,
)


def pending_verification() -> VerificationResult:
    """A placeholder used by engines before the verifier runs."""

    return VerificationResult(
        status=VerificationStatus.UNVERIFIED,
        method=None,
        checks=[],
        notes=["Independent verification has not run yet."],
    )


def build_solution(
    question: ParsedQuestion,
    engine_id: str,
    *,
    status: SolutionStatus,
    answer: FinalAnswer,
    steps: Sequence[ExplanationStep] = (),
    method: str | None = None,
    assumptions: Sequence[str] = (),
    warnings: Sequence[str] = (),
    confidence: float | None = None,
    processing_time: float = 0.0,
    verification: VerificationResult | None = None,
) -> SolutionResult:
    return SolutionResult(
        question_id=question.id,
        engine_id=engine_id,
        status=status,
        final_answer=answer,
        explanation_steps=list(steps),
        method=method,
        assumptions=list(assumptions),
        warnings=list(warnings),
        verification=verification if verification is not None else pending_verification(),
        confidence=confidence,
        processing_time=processing_time,
    )


def failed_result(
    question: ParsedQuestion,
    engine_id: str,
    message: str,
    *,
    processing_time: float = 0.0,
) -> SolutionResult:
    return build_solution(
        question,
        engine_id,
        status=SolutionStatus.FAILED,
        answer=FinalAnswer(display="Not solved", kind="failed"),
        warnings=[message],
        verification=VerificationResult(
            status=VerificationStatus.UNSUPPORTED,
            notes=["Solving did not complete, so no verification was run."],
        ),
        processing_time=processing_time,
    )


def unsupported_result(
    question: ParsedQuestion,
    engine_id: str,
    message: str,
    *,
    method: str | None = None,
    processing_time: float = 0.0,
    warnings: Sequence[str] = (),
) -> SolutionResult:
    return build_solution(
        question,
        engine_id,
        status=SolutionStatus.UNSUPPORTED,
        answer=FinalAnswer(display="Not supported yet", kind="unsupported"),
        method=method,
        warnings=[message, *warnings],
        verification=VerificationResult(
            status=VerificationStatus.UNSUPPORTED,
            notes=["No result was produced, so there was nothing to verify."],
        ),
        processing_time=processing_time,
    )
