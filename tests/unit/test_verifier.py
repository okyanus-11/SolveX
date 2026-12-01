from __future__ import annotations

from solvex.app.dependencies import build_services
from solvex.core.models import (
    AssistanceMode,
    VerificationStatus,
)
from solvex.engines.base.interface import SolveContext


def _outcome(text: str):
    services = build_services()
    return services, services.question_service.solve(text, AssistanceMode.LEARN)


def test_tampered_quadratic_root_fails_verification() -> None:
    services, outcome = _outcome("x^2 - 5x + 6 = 0")
    tampered = outcome.solution.model_copy(
        update={
            "final_answer": outcome.solution.final_answer.model_copy(update={"values": ["1", "3"]})
        }
    )
    verification = services.verification.verify(outcome.question, tampered, SolveContext())
    assert verification.status is VerificationStatus.FAILED


def test_tampered_arithmetic_answer_fails_verification() -> None:
    services, outcome = _outcome("2/3 + 5/6")
    tampered = outcome.solution.model_copy(
        update={"final_answer": outcome.solution.final_answer.model_copy(update={"values": ["1"]})}
    )
    verification = services.verification.verify(outcome.question, tampered, SolveContext())
    assert verification.status is VerificationStatus.FAILED


def test_tampered_derivative_fails_verification() -> None:
    services, outcome = _outcome("derivative of x^3 - 3x")
    tampered = outcome.solution.model_copy(
        update={"final_answer": outcome.solution.final_answer.model_copy(update={"values": ["0"]})}
    )
    verification = services.verification.verify(outcome.question, tampered, SolveContext())
    assert verification.status is VerificationStatus.FAILED


def test_failed_solution_skips_verification() -> None:
    services, outcome = _outcome("2 +")
    verification = services.verification.verify(outcome.question, outcome.solution, SolveContext())
    assert verification.status is VerificationStatus.UNSUPPORTED
