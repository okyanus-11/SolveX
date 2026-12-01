"""Registry of available solver engines."""

from __future__ import annotations

from solvex.core.capabilities import EngineCapabilities, HealthStatus
from solvex.core.models import ProblemType, Subject
from solvex.engines.base.interface import SolverEngine


class EngineRegistry:
    """Keeps engine lookup explicit and independent of UI or orchestrator imports."""

    def __init__(self) -> None:
        self._engines: dict[str, SolverEngine] = {}

    def register(self, engine: SolverEngine) -> None:
        engine_id = engine.capabilities.engine_id
        if engine_id in self._engines:
            raise ValueError(f"An engine with id '{engine_id}' is already registered.")
        self._engines[engine_id] = engine

    def get(self, engine_id: str) -> SolverEngine | None:
        return self._engines.get(engine_id)

    def all(self) -> list[SolverEngine]:
        return list(self._engines.values())

    def capabilities(self) -> list[EngineCapabilities]:
        return [engine.capabilities for engine in self._engines.values()]

    def find(
        self, subject: Subject | None, problem_type: ProblemType | None = None
    ) -> SolverEngine | None:
        if subject is None:
            return None
        for engine in self._engines.values():
            if engine.capabilities.supports(subject, problem_type):
                return engine
        return None

    def health(self) -> dict[str, HealthStatus]:
        health: dict[str, HealthStatus] = {}
        for engine in self._engines.values():
            try:
                health[engine.capabilities.engine_id] = engine.health_check()
            except Exception:
                health[engine.capabilities.engine_id] = HealthStatus(
                    available=False, detail="Health check failed."
                )
        return health
