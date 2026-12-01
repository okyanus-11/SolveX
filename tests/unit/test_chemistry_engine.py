from __future__ import annotations

import pytest

from solvex.app.dependencies import build_services
from solvex.core.models import SolutionStatus, Subject, VerificationStatus


def solve(services, text: str):
    return services.question_service.solve(text)


def test_molar_mass_is_detected_and_verified() -> None:
    services = build_services()
    outcome = solve(services, "molar mass of H2O")
    assert outcome.question.subject is Subject.CHEMISTRY
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert outcome.solution.final_answer.kind == "molar_mass"
    assert float(outcome.solution.final_answer.values[0]) == pytest.approx(18.015, rel=1e-4)
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_parenthesised_formula() -> None:
    services = build_services()
    outcome = solve(services, "molar mass of Ca(OH)2")
    assert outcome.solution.status is SolutionStatus.SUCCESS
    assert float(outcome.solution.final_answer.values[0]) == pytest.approx(74.093, rel=1e-4)
    assert outcome.solution.verification.status is VerificationStatus.VERIFIED


def test_balance_water_and_methane() -> None:
    services = build_services()
    water = solve(services, "balance H2 + O2 -> H2O")
    methane = solve(services, "balance CH4 + O2 -> CO2 + H2O")
    assert water.solution.final_answer.display == "2H2 + O2 -> 2H2O"
    assert methane.solution.final_answer.display == "CH4 + 2O2 -> CO2 + 2H2O"
    assert water.solution.verification.status is VerificationStatus.VERIFIED
    assert methane.solution.verification.status is VerificationStatus.VERIFIED


def test_gram_and_mole_conversions() -> None:
    services = build_services()
    mass = solve(services, "mass of 2 mol H2O")
    moles = solve(services, "moles of 18.015 g H2O")
    assert mass.solution.status is SolutionStatus.SUCCESS
    assert float(mass.solution.final_answer.values[0]) == pytest.approx(36.03, rel=1e-3)
    assert moles.solution.status is SolutionStatus.SUCCESS
    assert float(moles.solution.final_answer.values[0]) == pytest.approx(1.0, rel=1e-3)
    assert mass.solution.verification.status is VerificationStatus.VERIFIED
    assert moles.solution.verification.status is VerificationStatus.VERIFIED


def test_unknown_element_is_reported() -> None:
    services = build_services()
    outcome = solve(services, "molar mass of Xx2O")
    assert outcome.solution.status is SolutionStatus.FAILED
    assert any("periodic table" in warning for warning in outcome.solution.warnings)
