"""Declarations that let engines be registered without hardcoding them."""

from __future__ import annotations

from pydantic import BaseModel, Field

from solvex.core.models import ProblemType, Subject


class EngineCapabilities(BaseModel):
    """What an engine can handle, and under which conditions."""

    engine_id: str
    display_name: str
    subjects: list[Subject]
    problem_types: list[ProblemType]
    offline: bool = True
    requires_ai: bool = False
    languages: list[str] = Field(default_factory=lambda: ["en"])
    limitations: list[str] = Field(default_factory=list)

    def supports(self, subject: Subject | None, problem_type: ProblemType | None = None) -> bool:
        if subject not in self.subjects:
            return False
        return problem_type is None or problem_type in self.problem_types


class HealthStatus(BaseModel):
    """Whether an engine can be used right now."""

    available: bool
    detail: str = ""
