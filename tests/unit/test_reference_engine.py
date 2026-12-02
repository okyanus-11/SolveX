from __future__ import annotations

from solvex.app.dependencies import build_services
from solvex.core.models import SolutionStatus, Subject, VerificationStatus


def solve(services, text: str):
    return services.question_service.solve(text)


def test_biology_reference_is_source_attributed() -> None:
    services = build_services()
    outcome = solve(services, "What is photosynthesis?")
    assert outcome.question.subject is Subject.BIOLOGY
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert "light energy" in outcome.solution.final_answer.display
    assert outcome.solution.sources
    assert outcome.solution.verification.status is VerificationStatus.UNVERIFIED


def test_history_and_literature_topics() -> None:
    services = build_services()
    history = solve(services, "causes of World War I")
    literature = solve(services, "Who wrote Hamlet?")
    assert history.question.subject is Subject.HISTORY
    assert "alliance" in history.solution.final_answer.display.lower()
    assert literature.question.subject is Subject.LITERATURE
    assert "Shakespeare" in literature.solution.final_answer.display


def test_geography_capital() -> None:
    services = build_services()
    outcome = solve(services, "What is the capital of France?")
    assert outcome.question.subject is Subject.GEOGRAPHY
    assert outcome.solution.final_answer.display.startswith("Paris")


def test_unknown_reference_topic_is_explicit() -> None:
    services = build_services()
    outcome = solve(services, "Explain the history of imaginary kingdoms")
    assert outcome.solution.status is SolutionStatus.UNSUPPORTED


def test_expanded_humanities_reference_packs() -> None:
    services = build_services()
    cases = (
        ("Explain the Ottoman Empire", Subject.HISTORY, "Ottoman"),
        ("What is an ecosystem?", Subject.BIOLOGY, "ecosystem"),
        ("What causes earthquakes?", Subject.GEOGRAPHY, "Earthquake"),
        ("Explain symbolism in literature", Subject.LITERATURE, "symbol"),
        ("What was World War II?", Subject.HISTORY, "global conflict"),
    )
    for prompt, subject, expected in cases:
        outcome = solve(services, prompt)
        assert outcome.question.subject is subject
        assert outcome.solution.status is SolutionStatus.SUCCESS
        assert expected.lower() in outcome.solution.final_answer.display.lower()
        assert outcome.solution.sources
        assert outcome.solution.verification.status is VerificationStatus.UNVERIFIED
