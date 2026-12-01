"""Kinematics and mechanics from a constrained given/target syntax."""

from __future__ import annotations

from time import perf_counter

from solvex.core.capabilities import EngineCapabilities
from solvex.core.models import (
    ExplanationStep,
    FinalAnswer,
    ParsedQuestion,
    ProblemType,
    SolutionResult,
    SolutionStatus,
    Subject,
)
from solvex.engines.base.interface import SolveContext, SolverEngine
from solvex.engines.base.results import (
    build_solution,
    failed_result,
    unsupported_result,
)
from solvex.engines.physics.quantities import (
    PhysicsError,
    PhysicsRequest,
    parse_request,
)

_FORMULAS = {
    "speed": ("v = d / t", "v"),
    "velocity": ("v = d / t", "v"),
    "acceleration": ("a = (v - u) / t", "a"),
    "force": ("F = m a", "F"),
    "weight": ("W = m g", "W"),
    "work": ("W = F d", "W"),
    "power": ("P = W / t", "P"),
    "density": ("ρ = m / V", "ρ"),
    "voltage": ("V = I R", "V"),
    "kinetic energy": ("KE = 1/2 m v^2", "KE"),
    "potential energy": ("PE = m g h", "PE"),
    "momentum": ("p = m v", "p"),
    "pressure": ("P = F / A", "P"),
}


def _compute(request: PhysicsRequest) -> float:
    values = request.values
    target = request.target
    if target in ("speed", "velocity"):
        return values["distance"] / values["time"]
    if target == "acceleration":
        return (values["final_velocity"] - values["initial_velocity"]) / values["time"]
    if target == "force":
        return values["mass"] * values["acceleration"]
    if target == "weight":
        return values["mass"] * values["gravity"]
    if target == "work":
        return values["force"] * values["distance"]
    if target == "power":
        return values["work"] / values["time"]
    if target == "density":
        return values["mass"] / values["volume"]
    if target == "voltage":
        return values["current"] * values["resistance"]
    if target == "kinetic energy":
        return 0.5 * values["mass"] * values["velocity"] ** 2
    if target == "potential energy":
        return values["mass"] * values["gravity"] * values["height"]
    if target == "momentum":
        return values["mass"] * values["velocity"]
    if target == "pressure":
        return values["force"] / values["area"]
    raise PhysicsError("This target quantity is not supported.")


def _format_value(value: float) -> str:
    return f"{value:.6g}"


class PhysicsEngine(SolverEngine):
    engine_id = "physics.core"

    def __init__(self) -> None:
        self._capabilities = EngineCapabilities(
            engine_id=self.engine_id,
            display_name="Physics",
            subjects=[Subject.PHYSICS],
            problem_types=[ProblemType.EXPRESSION, ProblemType.EQUATION],
            offline=True,
            requires_ai=False,
            languages=["en"],
            limitations=[
                "Constrained 'find <quantity> given name = value unit' input.",
                "SI units and a small set of common conversions only.",
                "No free-form word-problem interpretation, forces diagrams, or circuits.",
            ],
        )

    @property
    def capabilities(self) -> EngineCapabilities:
        return self._capabilities

    def validate(self, question: ParsedQuestion) -> list[str]:
        errors: list[str] = []
        if question.subject is not Subject.PHYSICS:
            errors.append("The physics engine only handles physics questions.")
        if question.problem_type not in self._capabilities.problem_types:
            errors.append("This physics problem type is not supported.")
        if not question.normalized_text.strip():
            errors.append("The question does not contain a physics request.")
        return errors

    def solve(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        started = perf_counter()
        context.check_cancelled()
        try:
            request = parse_request(question.normalized_text)
            context.check_cancelled()
            value = _compute(request)
            if value != value or value in (float("inf"), float("-inf")):
                raise PhysicsError("The calculation did not produce a finite result.")
            formula, symbol = _FORMULAS[request.target]
            steps = [
                ExplanationStep(
                    title="Choose the relation",
                    detail="Use the standard SI relation for this quantity.",
                    expression=formula,
                ),
                ExplanationStep(
                    title="Substitute the given values",
                    detail="Values are converted to SI units before substitution.",
                    expression=", ".join(
                        f"{name.replace('_', ' ')} = {_format_value(value)}"
                        for name, value in request.values.items()
                    ),
                ),
                ExplanationStep(
                    title="Calculate the result",
                    detail="Include the unit so the result can be checked dimensionally.",
                    expression=f"{symbol} = {_format_value(value)} {request.result_unit}",
                ),
            ]
            result = build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(
                    display=f"{_format_value(value)} {request.result_unit}",
                    values=[_format_value(value)],
                    kind="physics_quantity",
                ),
                steps=steps,
                method=f"Applying {formula} with SI units",
                assumptions=[
                    "The quantities use the units written in the question.",
                    "Air resistance, friction, and other unstated effects are ignored.",
                ],
                warnings=request.notes,
                confidence=0.97,
            )
        except PhysicsError as error:
            result = failed_result(question, self.engine_id, str(error))
        except (ValueError, ZeroDivisionError):
            result = failed_result(
                question,
                self.engine_id,
                "The physics calculation could not be completed safely. Check the values.",
            )
        except Exception:
            result = unsupported_result(
                question,
                self.engine_id,
                "This physics request is not supported yet.",
            )
        result.processing_time = perf_counter() - started
        return result
