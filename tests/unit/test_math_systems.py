from __future__ import annotations

from solvex.app.dependencies import build_services
from solvex.core.models import (
    AssistanceMode,
    ProblemType,
    SolutionStatus,
    SolveOutcome,
    VerificationStatus,
)


def solve(services, text: str) -> SolveOutcome:
    return services.question_service.solve(text, mode=AssistanceMode.LEARN)


def test_two_by_two_system_is_solved_and_verified() -> None:
    services = build_services()
    outcome = solve(services, "2x + y = 5; x - y = 1")
    assert outcome.question.subject is not None
    assert outcome.question.problem_type is ProblemType.SYSTEM
    assert outcome.question.topic == "Systems of equations"
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.kind == "system_solution"
    assert set(outcome.solution.final_answer.values) == {"x = 2", "y = 1"}
    assert outcome.solution.final_answer.display == "x = 2, y = 1"
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_multiline_system_with_header_is_solved() -> None:
    services = build_services()
    outcome = solve(
        services,
        "Solve the system of equations:\n2x + y = 5\nx - y = 1",
    )
    assert outcome.question.problem_type is ProblemType.SYSTEM
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert set(outcome.solution.final_answer.values) == {"x = 2", "y = 1"}
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_three_by_three_system_is_solved_and_verified() -> None:
    services = build_services()
    outcome = solve(services, "x + y + z = 6; x - y + z = 2; x + y - z = 0")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.kind == "system_solution"
    assert set(outcome.solution.final_answer.values) == {"x = 1", "y = 2", "z = 3"}
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_inconsistent_system_is_reported_without_false_verification() -> None:
    services = build_services()
    outcome = solve(services, "x + y = 2; x + y = 3")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.kind == "system_no_solution"
    assert "No solution" in outcome.solution.final_answer.display
    assert outcome.solution.verification.status is VerificationStatus.UNSUPPORTED


def test_dependent_system_is_reported_as_infinite() -> None:
    services = build_services()
    outcome = solve(services, "x + y = 2; 2x + 2y = 4")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.kind == "system_infinite"
    assert "Infinitely many" in outcome.solution.final_answer.display
    assert outcome.solution.verification.status is VerificationStatus.UNSUPPORTED


def test_nonlinear_system_is_explicitly_unsupported() -> None:
    services = build_services()
    outcome = solve(services, "x*y = 2; x + y = 3")
    assert outcome.solution.status is SolutionStatus.UNSUPPORTED
    assert any("nonlinear" in warning.lower() for warning in outcome.solution.warnings)


def test_system_with_too_many_unknowns_is_unsupported() -> None:
    services = build_services()
    outcome = solve(
        services,
        "a + b + c + d + e = 5; a - b = 1",
    )
    assert outcome.solution.status is SolutionStatus.UNSUPPORTED
    assert any("more than four unknowns" in warning for warning in outcome.solution.warnings)
