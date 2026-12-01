"""Construct the application's object graph in one place."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from solvex.ai.service import AIExplainer
from solvex.core.engine_registry import EngineRegistry
from solvex.core.models import Subject
from solvex.core.orchestrator import Orchestrator
from solvex.core.question_parser import QuestionParser
from solvex.database.repositories import HistoryRepository
from solvex.engines.chemistry.engine import ChemistryEngine
from solvex.engines.computer_science.engine import ComputerScienceEngine
from solvex.engines.mathematics.engine import MathematicsEngine
from solvex.engines.physics.engine import PhysicsEngine
from solvex.engines.reference.engine import ReferenceEngine
from solvex.engines.statistics.engine import StatisticsEngine
from solvex.explanation.builder import ExplanationBuilder
from solvex.services.question_service import QuestionService
from solvex.verification.chemistry import ChemistryVerifier
from solvex.verification.computer_science import ComputerScienceVerifier
from solvex.verification.mathematics import MathematicsVerifier
from solvex.verification.physics import PhysicsVerifier
from solvex.verification.reference import ReferenceVerifier
from solvex.verification.statistics import StatisticsVerifier
from solvex.verification.verifier import VerificationService


@dataclass(slots=True)
class AppServices:
    registry: EngineRegistry
    question_service: QuestionService
    verification: VerificationService
    ai: AIExplainer
    history: HistoryRepository | None = None


def build_services(database_path: Path | None = None) -> AppServices:
    registry = EngineRegistry()
    registry.register(MathematicsEngine())
    registry.register(StatisticsEngine())
    registry.register(ChemistryEngine())
    registry.register(PhysicsEngine())
    registry.register(ComputerScienceEngine())
    registry.register(ReferenceEngine())

    verification = VerificationService()
    verification.register(Subject.MATHEMATICS, MathematicsVerifier())
    verification.register(Subject.STATISTICS, StatisticsVerifier())
    verification.register(Subject.CHEMISTRY, ChemistryVerifier())
    verification.register(Subject.PHYSICS, PhysicsVerifier())
    verification.register(Subject.COMPUTER_SCIENCE, ComputerScienceVerifier())
    for subject in (
        Subject.BIOLOGY,
        Subject.HISTORY,
        Subject.GEOGRAPHY,
        Subject.LITERATURE,
    ):
        verification.register(subject, ReferenceVerifier())

    history = HistoryRepository(database_path) if database_path is not None else None
    explanations = ExplanationBuilder()
    orchestrator = Orchestrator(
        registry=registry,
        verifier=verification,
        explanations=explanations,
    )
    question_service = QuestionService(
        parser=QuestionParser(),
        orchestrator=orchestrator,
        history=history,
        explanations=explanations,
    )
    return AppServices(
        registry=registry,
        question_service=question_service,
        verification=verification,
        ai=AIExplainer(),
        history=history,
    )
