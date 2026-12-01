from __future__ import annotations

import pytest

from solvex.app.dependencies import build_services
from solvex.core.models import SolutionStatus, Subject, VerificationStatus


def solve(services, text: str):
    return services.question_service.solve(text)


def test_speed_with_si_units() -> None:
    services = build_services()
    outcome = solve(services, "find speed given distance = 100 m, time = 5 s")
    assert outcome.question.subject is Subject.PHYSICS
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.display == "20 m/s"
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_acceleration_force_and_voltage() -> None:
    services = build_services()
    acceleration = solve(
        services,
        "find acceleration given initial velocity = 0 m/s, final velocity = 10 m/s, time = 2 s",
    )
    force = solve(services, "find force given mass = 10 kg, acceleration = 2 m/s^2")
    voltage = solve(services, "find voltage given current = 2 A, resistance = 5 ohm")
    assert acceleration.solution.final_answer.display == "5 m/s^2"
    assert force.solution.final_answer.display == "20 N"
    assert voltage.solution.final_answer.display == "10 V"
    assert all(
        outcome.solution.verification.status is VerificationStatus.VERIFIED
        for outcome in (acceleration, force, voltage)
    )


def test_unit_conversion() -> None:
    services = build_services()
    outcome = solve(services, "find speed given distance = 1 km, time = 2 min")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert float(outcome.solution.final_answer.values[0]) == pytest.approx(8.333333, rel=1e-5)
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_energy_quantities() -> None:
    services = build_services()
    kinetic = solve(services, "find kinetic energy given mass = 2 kg, velocity = 3 m/s")
    potential = solve(
        services,
        "find potential energy given mass = 2 kg, height = 5 m",
    )
    assert kinetic.solution.final_answer.display == "9 J"
    assert potential.solution.final_answer.display == "98.1 J"
    assert kinetic.solution.verification.status is VerificationStatus.VERIFIED
    assert potential.solution.verification.status is VerificationStatus.VERIFIED


def test_missing_given_is_reported() -> None:
    services = build_services()
    outcome = solve(services, "find speed given distance = 100 m")
    assert outcome.solution.status is SolutionStatus.FAILED
    assert any("Missing" in warning for warning in outcome.solution.warnings)


def test_wrong_unit_is_reported() -> None:
    services = build_services()
    outcome = solve(services, "find force given mass = 10 s, acceleration = 2 m/s^2")
    assert outcome.solution.status is SolutionStatus.FAILED
    assert any("does not measure" in warning for warning in outcome.solution.warnings)
