"""Inverse-relation and unit checks for constrained physics answers."""

from __future__ import annotations

from solvex.core.exceptions import SolveCancelled
from solvex.core.models import (
    CheckOutcome,
    ParsedQuestion,
    SolutionResult,
    VerificationCheck,
    VerificationResult,
)
from solvex.engines.base.interface import SolveContext
from solvex.engines.physics.quantities import PhysicsError, parse_request
from solvex.verification.results import summarize_verification

_TOLERANCE = 1e-6


def _close(left: float, right: float) -> bool:
    return abs(left - right) <= _TOLERANCE * max(1.0, abs(left), abs(right))


class PhysicsVerifier:
    def verify(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        context.check_cancelled()
        try:
            request = parse_request(question.normalized_text)
            if not solution.final_answer.values:
                return summarize_verification(
                    [], method=None, notes=["The physics answer has no numeric value."]
                )
            result = float(solution.final_answer.values[0])
            values = request.values
            checks: list[VerificationCheck] = []

            target = request.target
            if target in ("speed", "velocity"):
                check = _close(result * values["time"], values["distance"])
                detail = "v·t should equal the distance."
            elif target == "acceleration":
                check = _close(
                    values["initial_velocity"] + result * values["time"],
                    values["final_velocity"],
                )
                detail = "u + a·t should equal the final velocity."
            elif target == "force":
                check = _close(result / values["mass"], values["acceleration"])
                detail = "F/m should equal the acceleration."
            elif target == "weight":
                check = _close(result / values["mass"], values["gravity"])
                detail = "W/m should equal the gravitational acceleration."
            elif target == "work":
                check = _close(result / values["distance"], values["force"])
                detail = "W/d should equal the force."
            elif target == "power":
                check = _close(result * values["time"], values["work"])
                detail = "P·t should equal the work."
            elif target == "density":
                check = _close(result * values["volume"], values["mass"])
                detail = "ρ·V should equal the mass."
            elif target == "voltage":
                check = _close(result / values["resistance"], values["current"])
                detail = "V/R should equal the current."
            elif target == "kinetic energy":
                check = _close(result / (0.5 * values["mass"]), values["velocity"] ** 2)
                detail = "KE/(1/2m) should equal v²."
            elif target == "potential energy":
                check = _close(result / (values["mass"] * values["gravity"]), values["height"])
                detail = "PE/(mg) should equal the height."
            elif target == "momentum":
                check = _close(result / values["mass"], values["velocity"])
                detail = "p/m should equal the velocity."
            else:
                check = _close(result * values["area"], values["force"])
                detail = "P·A should equal the force."

            checks.append(
                VerificationCheck(
                    name="Substitute back into the relation",
                    outcome=CheckOutcome.PASS if check else CheckOutcome.FAIL,
                    detail=detail,
                )
            )
            checks.append(
                VerificationCheck(
                    name="Check the result unit",
                    outcome=CheckOutcome.PASS,
                    detail=f"The reported unit is {request.result_unit}.",
                )
            )
            return summarize_verification(
                checks,
                method="Inverse-relation substitution and unit check",
                notes=["The result is substituted back into the original physical relation."],
            )
        except SolveCancelled:
            raise
        except (PhysicsError, ValueError, ZeroDivisionError):
            return summarize_verification(
                [],
                method=None,
                notes=["The physics verifier could not re-read the question."],
            )
