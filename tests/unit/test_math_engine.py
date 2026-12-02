from __future__ import annotations

import pytest
import sympy

from solvex.app.dependencies import build_services
from solvex.core.models import (
    AssistanceMode,
    SolutionStatus,
    SolveOutcome,
    VerificationStatus,
)
from solvex.engines.mathematics.expression import to_sympy
from solvex.engines.mathematics.parser import parse_expression


@pytest.fixture()
def services():
    return build_services()


def solve(services, text: str, mode: AssistanceMode = AssistanceMode.LEARN) -> SolveOutcome:
    return services.question_service.solve(text, mode=mode)


def test_arithmetic_is_exact_and_verified(services) -> None:
    outcome = solve(services, "2/3 + 5/6")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.display == "3/2"
    assert solution.verification.status is VerificationStatus.VERIFIED


def test_simplification_is_verified(services) -> None:
    outcome = solve(services, "2(x + 3) - 4")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.values
    answer = to_sympy(parse_expression(solution.final_answer.values[0]))
    x = sympy.Symbol("x")
    assert sympy.simplify(answer - (2 * x + 2)) == 0
    assert solution.verification.status is VerificationStatus.VERIFIED


def test_linear_equation(services) -> None:
    outcome = solve(services, "3x - 7 = 11")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.values == ["6"]
    assert solution.final_answer.display == "x = 6"
    assert solution.verification.status is VerificationStatus.VERIFIED


def test_quadratic_equation_has_structured_steps(services) -> None:
    outcome = solve(services, "x² - 5x + 6 = 0")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert set(solution.final_answer.values) == {"2", "3"}
    assert solution.final_answer.display.startswith("x = 2 or x = 3")
    assert any("Factorise" in step.title for step in solution.explanation_steps)
    assert any("discriminant" in step.title.lower() for step in solution.explanation_steps)
    assert solution.verification.status is VerificationStatus.VERIFIED


def test_quadratic_without_real_roots_is_honest(services) -> None:
    outcome = solve(services, "x^2 + 1 = 0")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.kind == "no_real_solution"
    assert solution.final_answer.display == "No real solutions"
    assert solution.verification.status is VerificationStatus.VERIFIED
    assert solution.warnings


def test_derivative_is_verified(services) -> None:
    outcome = solve(services, "derivative of x^3 - 3x")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.values
    answer = to_sympy(parse_expression(solution.final_answer.values[0]))
    x = sympy.Symbol("x")
    assert sympy.simplify(answer - (3 * x**2 - 3)) == 0
    assert solution.verification.status is VerificationStatus.VERIFIED


def test_cubic_equation_reports_real_roots(services) -> None:
    outcome = solve(services, "x^3 - 6x^2 + 11x - 6 = 0")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert set(solution.final_answer.values) == {"1", "2", "3"}
    assert solution.verification.status is VerificationStatus.VERIFIED


def test_cubic_with_complex_roots_reports_only_real_roots(services) -> None:
    outcome = solve(services, "x^3 - 1 = 0")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.values == ["1"]
    assert any("Complex roots" in warning for warning in solution.warnings)
    assert solution.verification.status is VerificationStatus.VERIFIED


def test_quartic_equation_is_solved(services) -> None:
    outcome = solve(services, "x^4 - 5x^2 + 4 = 0")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert set(solution.final_answer.values) == {"-2", "-1", "1", "2"}
    assert solution.verification.status is VerificationStatus.VERIFIED


def test_quintic_equation_is_unsupported(services) -> None:
    outcome = solve(services, "x^5 - 1 = 0")
    assert outcome.solution.status is SolutionStatus.UNSUPPORTED
    assert any("degree four" in warning for warning in outcome.solution.warnings)


def test_multi_variable_equation_is_unsupported(services) -> None:
    outcome = solve(services, "x + y = 3")
    assert outcome.solution.status is SolutionStatus.UNSUPPORTED


def test_parse_failure_is_reported_not_raised(services) -> None:
    outcome = solve(services, "2 +")
    assert outcome.solution.status is SolutionStatus.FAILED
    assert outcome.solution.warnings


def test_division_by_zero_is_reported(services) -> None:
    outcome = solve(services, "1/0")
    assert outcome.solution.status is SolutionStatus.FAILED
    assert "divide by zero" in outcome.solution.warnings[0].lower()


def test_quick_mode_has_fewer_working_steps(services) -> None:
    learn = solve(services, "x² - 5x + 6 = 0", AssistanceMode.LEARN)
    quick = solve(services, "x² - 5x + 6 = 0", AssistanceMode.QUICK)
    learn_steps = sum(len(section.steps) for section in learn.explanation.sections)
    quick_steps = sum(len(section.steps) for section in quick.explanation.sections)
    assert quick_steps < learn_steps
    assert quick.explanation.mode is AssistanceMode.QUICK


def test_complex_number_arithmetic_is_supported(services) -> None:
    outcome = solve(services, "3 + 2i")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.display == "3 + 2*I"
    assert solution.final_answer.values == ["3 + 2*I"]
    assert solution.verification.status is VerificationStatus.VERIFIED
    assert solution.verification.notes


def test_imaginary_unit_simplifies_exactly(services) -> None:
    outcome = solve(services, "i^2")
    solution = outcome.solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.display == "-1"


def test_matrix_determinant(services) -> None:
    solution = solve(services, "determinant of [[1,2],[3,4]]").solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.display == "-2"
    assert solution.final_answer.kind == "matrix_scalar"
    assert solution.verification.status is VerificationStatus.UNSUPPORTED


def test_matrix_inverse(services) -> None:
    solution = solve(services, "inverse of [[1,2],[3,4]]").solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.display == "[[-2, 1]; [3/2, -1/2]]"

    assert solution.verification.status is VerificationStatus.VERIFIED

def test_matrix_transpose(services) -> None:
    solution = solve(services, "transpose of [[1,2,3],[4,5,6]]").solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.display == "[[1, 4]; [2, 5]; [3, 6]]"

    assert solution.verification.status is VerificationStatus.VERIFIED

def test_matrix_trace(services) -> None:
    solution = solve(services, "trace of [[1,2],[3,4]]").solution
    assert solution.status is SolutionStatus.SUCCESS
    assert solution.final_answer.display == "5"

    assert solution.verification.status is VerificationStatus.VERIFIED

def test_singular_matrix_inverse_is_rejected(services) -> None:
    solution = solve(services, "inverse of [[1,2],[2,4]]").solution
    assert solution.status is SolutionStatus.FAILED
    assert "singular" in solution.warnings[0].lower() or "singular" in solution.final_answer.display.lower()


def test_ragged_matrix_is_rejected(services) -> None:
    solution = solve(services, "determinant of [[1,2],[3]]").solution
    assert solution.status is SolutionStatus.FAILED
