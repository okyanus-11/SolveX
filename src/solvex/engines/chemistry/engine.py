"""Molar mass, balanced equations, and simple stoichiometry."""

from __future__ import annotations

import re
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
from solvex.engines.chemistry.formulas import (
    FormulaError,
    balance_equation,
    format_balanced_equation,
    formula_mass_breakdown,
    molar_mass,
)

_MOLAR_MASS = re.compile(r"^molar\s+mass\s+of\s+(?P<formula>\S+)$", re.IGNORECASE)
_MASS_FROM_MOLES = re.compile(
    r"^mass\s+of\s+(?P<amount>[-+]?\d+(?:\.\d+)?)\s*mol(?:es)?\s+"
    r"(?:of\s+)?(?P<formula>\S+)$",
    re.IGNORECASE,
)
_MOLES_FROM_MASS = re.compile(
    r"^mol(?:es)?\s+of\s+(?P<mass>[-+]?\d+(?:\.\d+)?)\s*g(?:rams)?\s+"
    r"(?:of\s+)?(?P<formula>\S+)$",
    re.IGNORECASE,
)


def _format_mass(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")


class ChemistryEngine(SolverEngine):
    engine_id = "chemistry.core"

    def __init__(self) -> None:
        self._capabilities = EngineCapabilities(
            engine_id=self.engine_id,
            display_name="Chemistry",
            subjects=[Subject.CHEMISTRY],
            problem_types=[ProblemType.EXPRESSION, ProblemType.EQUATION],
            offline=True,
            requires_ai=False,
            languages=["en"],
            limitations=[
                "Common element symbols with standard atomic weights.",
                "Formulas with nested parentheses; hydrates and charges are not supported.",
                "Balancing is limited to eight species and small integer coefficients.",
                "Stoichiometry is limited to grams and moles of one substance at a time.",
            ],
        )

    @property
    def capabilities(self) -> EngineCapabilities:
        return self._capabilities

    def validate(self, question: ParsedQuestion) -> list[str]:
        errors: list[str] = []
        if question.subject is not Subject.CHEMISTRY:
            errors.append("The chemistry engine only handles chemistry questions.")
        if question.problem_type not in self._capabilities.problem_types:
            errors.append("This chemistry problem type is not supported.")
        if not question.normalized_text.strip():
            errors.append("The question does not contain a chemistry request.")
        return errors

    def solve(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        started = perf_counter()
        context.check_cancelled()
        try:
            result = self._solve(question, context)
        except FormulaError as error:
            result = failed_result(question, self.engine_id, str(error))
        except (ValueError, ZeroDivisionError):
            result = failed_result(
                question,
                self.engine_id,
                "The chemistry calculation could not be completed safely.",
            )
        except Exception:
            result = failed_result(
                question,
                self.engine_id,
                "The chemistry engine encountered an unexpected problem.",
            )
        result.processing_time = perf_counter() - started
        return result

    def _solve(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        text = question.normalized_text.strip()

        molar = _MOLAR_MASS.match(text)
        if molar:
            return self._molar_mass(question, molar.group("formula"))

        mass_from_moles = _MASS_FROM_MOLES.match(text)
        if mass_from_moles:
            return self._mass_from_moles(
                question,
                float(mass_from_moles.group("amount")),
                mass_from_moles.group("formula"),
            )

        moles_from_mass = _MOLES_FROM_MASS.match(text)
        if moles_from_mass:
            return self._moles_from_mass(
                question,
                float(moles_from_mass.group("mass")),
                moles_from_mass.group("formula"),
            )

        if "->" in text or "→" in text:
            return self._balance(question, text)

        return unsupported_result(
            question,
            self.engine_id,
            "This chemistry request is not supported yet. Try a molar mass, a balanced "
            "equation, or a simple gram/mole conversion.",
        )

    def _molar_mass(self, question: ParsedQuestion, formula: str) -> SolutionResult:
        mass = molar_mass(formula)
        breakdown = formula_mass_breakdown(formula)
        contributions = " + ".join(
            f"{count}×{element} ({_format_mass(mass_part)})"
            for element, count, mass_part in breakdown
        )
        steps = [
            ExplanationStep(
                title="Read the formula",
                detail="Count every atom in the formula, including parentheses.",
                expression=formula,
            ),
            ExplanationStep(
                title="Use standard atomic weights",
                expression=contributions,
            ),
            ExplanationStep(
                title="Add the contributions",
                detail="The result is the mass of one mole in grams.",
                expression=f"M = {_format_mass(mass)} g/mol",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=f"{_format_mass(mass)} g/mol",
                values=[_format_mass(mass)],
                kind="molar_mass",
            ),
            steps=steps,
            method="Summing standard atomic weights",
            assumptions=["Standard atomic weights are used, not isotope-specific masses."],
            confidence=0.99,
        )

    def _mass_from_moles(
        self, question: ParsedQuestion, amount: float, formula: str
    ) -> SolutionResult:
        mass_per_mole = molar_mass(formula)
        mass = amount * mass_per_mole
        steps = [
            ExplanationStep(
                title="Find the molar mass",
                expression=f"M({formula}) = {_format_mass(mass_per_mole)} g/mol",
            ),
            ExplanationStep(
                title="Multiply moles by molar mass",
                expression=(
                    f"{_format_mass(amount)} mol × {_format_mass(mass_per_mole)} g/mol "
                    f"= {_format_mass(mass)} g"
                ),
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=f"{_format_mass(mass)} g",
                values=[_format_mass(mass)],
                kind="stoichiometry_mass",
            ),
            steps=steps,
            method="Converting moles to mass using molar mass",
            assumptions=[f"The substance is pure {formula}."],
            confidence=0.98,
        )

    def _moles_from_mass(
        self, question: ParsedQuestion, mass: float, formula: str
    ) -> SolutionResult:
        mass_per_mole = molar_mass(formula)
        if mass_per_mole == 0:
            raise FormulaError("The molar mass is zero, so moles cannot be calculated.")
        amount = mass / mass_per_mole
        steps = [
            ExplanationStep(
                title="Find the molar mass",
                expression=f"M({formula}) = {_format_mass(mass_per_mole)} g/mol",
            ),
            ExplanationStep(
                title="Divide mass by molar mass",
                expression=(
                    f"{_format_mass(mass)} g ÷ {_format_mass(mass_per_mole)} g/mol "
                    f"= {_format_mass(amount)} mol"
                ),
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=f"{_format_mass(amount)} mol",
                values=[_format_mass(amount)],
                kind="stoichiometry_moles",
            ),
            steps=steps,
            method="Converting mass to moles using molar mass",
            assumptions=[f"The substance is pure {formula}."],
            confidence=0.98,
        )

    def _balance(self, question: ParsedQuestion, text: str) -> SolutionResult:
        reactants, products, coefficients = balance_equation(text)
        balanced = format_balanced_equation(reactants, products, coefficients)
        steps = [
            ExplanationStep(
                title="List the species",
                detail="Write every reactant and product with its formula.",
                expression=text,
            ),
            ExplanationStep(
                title="Conserve each element",
                detail="Set up one equation per element and solve for the smallest whole "
                "number coefficients.",
                expression=balanced,
            ),
            ExplanationStep(
                title="Check the atom balance",
                detail="The same number of each type of atom appears on both sides.",
                expression=balanced,
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=balanced,
                values=[balanced],
                kind="balanced_equation",
            ),
            steps=steps,
            method="Conservation of atoms and integer null-space balancing",
            assumptions=["The formulas are correct as written."],
            confidence=0.98,
        )
