from __future__ import annotations

from pathlib import Path

from solvex.app.dependencies import build_services
from solvex.core.models import AssistanceMode, CheckVerdict


def check(services, question: str, attempt: str):
    return services.question_service.check(question, attempt)


def test_correct_quadratic_roots() -> None:
    services = build_services()
    outcome = check(services, "x^2 - 5x + 6 = 0", "x = 2 or x = 3")
    assert outcome.check is not None
    assert outcome.check.verdict is CheckVerdict.CORRECT
    assert outcome.explanation.mode is AssistanceMode.CHECK
    assert outcome.explanation.headline == "Correct final answer"
    assert "method was not inspected" in outcome.explanation.summary


def test_incorrect_quadratic_roots() -> None:
    services = build_services()
    outcome = check(services, "x^2 - 5x + 6 = 0", "x = 2 or x = 4")
    assert outcome.check is not None
    assert outcome.check.verdict is CheckVerdict.INCORRECT
    assert outcome.explanation.headline == "Not quite"
    assert any("Missing solution" in detail for detail in outcome.check.details)


def test_linear_answer_accepts_number_or_assignment() -> None:
    services = build_services()
    first = check(services, "3x - 7 = 11", "6")
    second = check(services, "3x - 7 = 11", "x = 6")
    assert first.check is not None and second.check is not None
    assert first.check.verdict is CheckVerdict.CORRECT
    assert second.check.verdict is CheckVerdict.CORRECT


def test_system_assignment_is_checked() -> None:
    services = build_services()
    outcome = check(services, "2x + y = 5; x - y = 1", "x = 2, y = 1")
    assert outcome.check is not None
    assert outcome.check.verdict is CheckVerdict.CORRECT
    assert "Every variable matches" in outcome.check.feedback


def test_incorrect_system_assignment_is_checked() -> None:
    services = build_services()
    outcome = check(services, "2x + y = 5; x - y = 1", "x = 2, y = 2")
    assert outcome.check is not None
    assert outcome.check.verdict is CheckVerdict.INCORRECT


def test_expression_and_derivative_equivalence() -> None:
    services = build_services()
    expression = check(services, "2(x + 3) - 4", "2x + 2")
    derivative = check(services, "derivative of x^3 - 3x", "3x^2 - 3")
    assert expression.check is not None and derivative.check is not None
    assert expression.check.verdict is CheckVerdict.CORRECT
    assert derivative.check.verdict is CheckVerdict.CORRECT


def test_unreadable_answer_is_unclear() -> None:
    services = build_services()
    outcome = check(services, "3x - 7 = 11", "banana")
    assert outcome.check is not None
    assert outcome.check.verdict is CheckVerdict.UNCLEAR
    assert outcome.explanation.headline == "Could not read that answer"


def test_no_real_solution_phrase() -> None:
    services = build_services()
    outcome = check(services, "x^2 + 1 = 0", "no real solutions")
    assert outcome.check is not None
    assert outcome.check.verdict is CheckVerdict.CORRECT


def test_check_outcome_is_saved_with_history(tmp_path: Path) -> None:
    services = build_services(database_path=tmp_path / "solvex.sqlite3")
    outcome = check(services, "3x - 7 = 11", "x = 6")
    assert outcome.check is not None
    assert services.history is not None
    stored = services.history.load_outcome(outcome.solution.id)
    assert stored is not None
    assert stored.check is not None
    assert stored.check.verdict is CheckVerdict.CORRECT
