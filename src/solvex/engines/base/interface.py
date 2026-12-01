"""The solver engine contract, execution context, and health model."""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass

from solvex.core.capabilities import EngineCapabilities, HealthStatus
from solvex.core.exceptions import SolveCancelled
from solvex.core.models import AssistanceMode, ParsedQuestion, SolutionResult


@dataclass(slots=True)
class SolveContext:
    """Per-request execution context.

    Cancellation is cooperative. Engines and verifiers call ``check_cancelled`` between
    stages and during loops.
    """

    mode: AssistanceMode = AssistanceMode.LEARN
    cancel_event: threading.Event | None = None

    def check_cancelled(self) -> None:
        if self.cancel_event is not None and self.cancel_event.is_set():
            raise SolveCancelled("The request was cancelled.")


class SolverEngine(ABC):
    """A specialized solver registered with the orchestrator."""

    @property
    @abstractmethod
    def capabilities(self) -> EngineCapabilities:
        """Declare what this engine can handle."""

    def validate(self, question: ParsedQuestion) -> list[str]:
        """Return reasons the question cannot be solved. An empty list means valid."""

        return []

    @abstractmethod
    def solve(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        """Solve a parsed question and return the shared result contract."""

    def health_check(self) -> HealthStatus:
        """Report whether the engine is currently available."""

        return HealthStatus(available=True, detail="Ready")
