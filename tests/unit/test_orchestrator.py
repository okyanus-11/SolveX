from __future__ import annotations

import threading

import pytest

from solvex.app.dependencies import build_services
from solvex.core.exceptions import SolveCancelled
from solvex.core.models import (
    AssistanceMode,
    ProblemType,
    SolutionStatus,
    Subject,
    VerificationStatus,
)


def test_full_learn_workflow() -> None:
    services = build_services()
    outcome = services.question_service.solve("Solve x² - 5x + 6 = 0", AssistanceMode.LEARN)
    assert outcome.question.subject is Subject.MATHEMATICS
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED
    assert outcome.explanation.headline == "Solved and verified"
    assert any(section.title == "Method" for section in outcome.explanation.sections)
    assert any(section.title == "Working" for section in outcome.explanation.sections)


def test_unsupported_natural_language_is_explained() -> None:
    services = build_services()
    outcome = services.question_service.solve("What is the meaning of life?")
    assert outcome.solution.status is SolutionStatus.UNSUPPORTED
    assert outcome.solution.verification.status is VerificationStatus.UNSUPPORTED
    assert outcome.explanation.headline == "Not supported yet"
    assert any(
        section.title == "What can be solved now" for section in outcome.explanation.sections
    )


def test_registry_routes_mathematics() -> None:
    services = build_services()
    engine = services.registry.find(Subject.MATHEMATICS, ProblemType.EQUATION)
    assert engine is not None
    assert engine.capabilities.engine_id == "mathematics.core"
    assert "mathematics.core" in services.registry.health()


def test_pre_cancelled_request_stops_before_solving() -> None:
    services = build_services()
    event = threading.Event()
    event.set()
    with pytest.raises(SolveCancelled):
        services.question_service.solve("2 + 2", cancel_event=event)
