from __future__ import annotations

from solvex.app.dependencies import build_services
from solvex.core.models import SolutionStatus, Subject, VerificationStatus


def solve(services, text: str):
    return services.question_service.solve(text)


def test_decimal_to_binary_is_detected_and_verified() -> None:
    services = build_services()
    outcome = solve(services, "convert 255 to binary")
    assert outcome.question.subject is Subject.COMPUTER_SCIENCE
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.display == "0b11111111"
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_binary_to_decimal_and_hex_prefix() -> None:
    services = build_services()
    binary = solve(services, "convert 1010 binary to decimal")
    hex_value = solve(services, "convert 0xFF to decimal")
    assert binary.solution.final_answer.display == "10"
    assert hex_value.solution.final_answer.display == "255"
    assert binary.solution.verification.status is VerificationStatus.VERIFIED
    assert hex_value.solution.verification.status is VerificationStatus.VERIFIED


def test_named_conversion_and_complexity() -> None:
    services = build_services()
    named = solve(services, "binary of 42")
    complexity = solve(services, "time complexity of binary search")
    assert named.solution.final_answer.display == "0b101010"
    assert complexity.solution.final_answer.display == "O(log n)"
    assert named.solution.verification.status is VerificationStatus.VERIFIED
    assert complexity.solution.verification.status is VerificationStatus.VERIFIED


def test_unknown_algorithm_is_explicit() -> None:
    services = build_services()
    outcome = solve(services, "time complexity of quantum magic sort")
    assert outcome.solution.status is SolutionStatus.UNSUPPORTED
