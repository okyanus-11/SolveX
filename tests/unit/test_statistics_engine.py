from __future__ import annotations

from solvex.app.dependencies import build_services
from solvex.core.models import SolutionStatus, Subject, VerificationStatus


def solve(services, text: str):
    return services.question_service.solve(text)


def test_mean_is_detected_and_verified() -> None:
    services = build_services()
    outcome = solve(services, "mean of 2, 4, 6")
    assert outcome.question.subject is Subject.STATISTICS
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.values == ["4/1"]
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_median_handles_even_count() -> None:
    services = build_services()
    outcome = solve(services, "median of 3, 1, 4, 2")
    assert outcome.solution.final_answer.display.startswith("5/2")
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_mode_variance_range_and_standard_deviation() -> None:
    services = build_services()
    assert solve(services, "mode of 1, 2, 2, 3").solution.final_answer.display == "Mode: 2"
    variance = solve(services, "variance of 2, 4, 6")
    assert variance.solution.final_answer.values == ["8/3"]
    sample = solve(services, "sample variance of 2, 4, 6")
    assert sample.solution.final_answer.values == ["4/1"]
    spread = solve(services, "range of 2, 9, 4")
    assert spread.solution.final_answer.values == ["7/1"]
    standard = solve(services, "standard deviation of 2, 4, 6")
    assert standard.solution.status is SolutionStatus.SUCCESS
    assert standard.solution.verification.status is VerificationStatus.VERIFIED


def test_counting_and_probability() -> None:
    services = build_services()
    combinations = solve(services, "combinations of 5 choose 2")
    permutations = solve(services, "permutations of 5 choose 2")
    heads = solve(services, "probability of 3 heads in 5 coin flips")
    die = solve(services, "probability of rolling a 4 on a fair die")
    assert combinations.solution.final_answer.display == "10"
    assert permutations.solution.final_answer.display == "20"
    assert heads.solution.final_answer.values == ["5/16"]
    assert die.solution.final_answer.values == ["1/6"]
    assert all(
        outcome.solution.verification.status is VerificationStatus.VERIFIED
        for outcome in (combinations, permutations, heads, die)
    )


def test_statistics_rejects_unreadable_data() -> None:
    services = build_services()
    outcome = solve(services, "mean of apples")
    assert outcome.solution.status is SolutionStatus.FAILED
    assert any("number" in warning.lower() for warning in outcome.solution.warnings)
