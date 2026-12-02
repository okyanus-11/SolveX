from __future__ import annotations

from solvex.app.dependencies import build_services
from solvex.core.models import ProblemType, SolutionStatus, VerificationStatus


def solve(services, text: str):
    return services.question_service.solve(text)


def test_indefinite_integral_is_verified_by_differentiation() -> None:
    services = build_services()
    outcome = solve(services, "integral of x^2 dx")
    assert outcome.question.problem_type is ProblemType.INTEGRAL
    assert outcome.question.parameters == {"variable": "x"}
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert "x^3/3" in outcome.solution.final_answer.display
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_definite_integral_is_verified_numerically() -> None:
    services = build_services()
    outcome = solve(services, "integral from 0 to 2 of x^2 dx")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.display == "8/3"
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_integrate_with_respect_to_other_variable() -> None:
    services = build_services()
    outcome = solve(services, "integrate 2y with respect to y")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.display == "y^2 + C"
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_limit_is_verified_from_both_sides() -> None:
    services = build_services()
    outcome = solve(services, "limit of (sin(x))/x as x -> 0")
    assert outcome.question.problem_type is ProblemType.LIMIT
    assert outcome.solution.final_answer.display == "1"
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_missing_two_sided_limit_is_reported() -> None:
    services = build_services()
    outcome = solve(services, "limit of 1/x as x -> 0")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert "does not exist" in outcome.solution.final_answer.display
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_divergent_limit_is_reported() -> None:
    services = build_services()
    outcome = solve(services, "limit of 1/x^2 as x -> 0")
    assert "diverges" in outcome.solution.final_answer.display.lower()
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_limit_at_positive_infinity() -> None:
    services = build_services()
    outcome = solve(services, "limit of (2x^2 + 3)/(x^2 + 1) as x -> infinity")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.display == "2"
    assert outcome.solution.verification.status is VerificationStatus.UNSUPPORTED


def test_limit_at_negative_infinity() -> None:
    services = build_services()
    outcome = solve(services, "limit of (2x^2 + 3)/(x^2 + 1) as x -> -infinity")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.display == "2"


def test_limit_diverging_at_infinity() -> None:
    services = build_services()
    outcome = solve(services, "limit of x^2 as x -> infinity")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert "diverges" in outcome.solution.final_answer.display.lower()
