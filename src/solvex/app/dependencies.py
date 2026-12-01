"""Construct the application's object graph in one place."""

from __future__ import annotations

from dataclasses import dataclass

from solvex.core.engine_registry import EngineRegistry
from solvex.core.models import Subject
from solvex.core.orchestrator import Orchestrator
from solvex.core.question_parser import QuestionParser
from solvex.engines.mathematics.engine import MathematicsEngine
from solvex.explanation.builder import ExplanationBuilder
from solvex.services.question_service import QuestionService
from solvex.verification.mathematics import MathematicsVerifier
from solvex.verification.verifier import VerificationService


@dataclass(slots=True)
class AppServices:
    registry: EngineRegistry
    question_service: QuestionService
    verification: VerificationService


def build_services() -> AppServices:
    registry = EngineRegistry()
    registry.register(MathematicsEngine())

    verification = VerificationService()
    verification.register(Subject.MATHEMATICS, MathematicsVerifier())

    orchestrator = Orchestrator(
        registry=registry,
        verifier=verification,
        explanations=ExplanationBuilder(),
    )
    question_service = QuestionService(
        parser=QuestionParser(),
        orchestrator=orchestrator,
    )
    return AppServices(
        registry=registry,
        question_service=question_service,
        verification=verification,
    )
