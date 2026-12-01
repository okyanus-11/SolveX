"""Independent checks for molar mass, atom balance, and gram/mole conversion."""

from __future__ import annotations

import re

from solvex.core.exceptions import SolveCancelled
from solvex.core.models import (
    CheckOutcome,
    ParsedQuestion,
    SolutionResult,
    VerificationCheck,
    VerificationResult,
)
from solvex.engines.base.interface import SolveContext
from solvex.engines.chemistry.formulas import (
    FormulaError,
    atom_totals,
    molar_mass,
    parse_formula,
)
from solvex.verification.results import summarize_verification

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
_TERM = re.compile(r"^(?P<coefficient>\d+)?(?P<formula>[A-Za-z0-9()]+)$")


def _close(proposed: float, expected: float) -> bool:
    return abs(proposed - expected) <= 1e-4 * max(1.0, abs(expected))


class ChemistryVerifier:
    def verify(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        context.check_cancelled()
        text = question.normalized_text.strip()
        kind = solution.final_answer.kind
        checks: list[VerificationCheck] = []
        try:
            if kind == "molar_mass":
                match = _MOLAR_MASS.match(text)
                if not match:
                    return self._unreadable("The original molar-mass question could not be read.")
                expected = molar_mass(match.group("formula"))
                proposed = float(solution.final_answer.values[0])
                checks.append(
                    VerificationCheck(
                        name="Recalculate the molar mass",
                        outcome=CheckOutcome.PASS
                        if _close(proposed, expected)
                        else CheckOutcome.FAIL,
                        detail=f"Independent molar mass: {expected:.6f} g/mol.",
                    )
                )
            elif kind == "balanced_equation":
                checks.extend(self._verify_balanced(solution.final_answer.values[0]))
            elif kind in ("stoichiometry_mass", "stoichiometry_moles"):
                checks.extend(self._verify_stoichiometry(kind, text, solution))
            else:
                return summarize_verification(
                    [],
                    method=None,
                    notes=["No independent chemistry check is available for this answer."],
                )
            return summarize_verification(
                checks,
                method="Independent atom and molar-mass checks",
                notes=["Atomic weights and atom counts are recomputed from the formulas."],
            )
        except SolveCancelled:
            raise
        except (FormulaError, ValueError, IndexError, ZeroDivisionError):
            return self._unreadable("The chemistry verifier could not re-read the question.")

    def _verify_balanced(self, balanced_text: str) -> list[VerificationCheck]:
        left_text, separator, right_text = balanced_text.partition("->")
        if not separator:
            return [
                VerificationCheck(
                    name="Read the balanced equation",
                    outcome=CheckOutcome.FAIL,
                    detail="The answer is missing an arrow.",
                )
            ]
        reactants: list[str] = []
        products: list[str] = []
        coefficients: list[int] = []
        for side_text, target in ((left_text, reactants), (right_text, products)):
            for raw_term in side_text.split("+"):
                term = raw_term.strip()
                match = _TERM.match(term)
                if match is None:
                    return [
                        VerificationCheck(
                            name="Read the balanced equation",
                            outcome=CheckOutcome.FAIL,
                            detail=f"'{term}' is not a valid coefficient and formula.",
                        )
                    ]
                coefficient = int(match.group("coefficient") or "1")
                if coefficient <= 0:
                    return [
                        VerificationCheck(
                            name="Read the balanced equation",
                            outcome=CheckOutcome.FAIL,
                            detail="All coefficients must be positive.",
                        )
                    ]
                formula = match.group("formula")
                parse_formula(formula)
                target.append(formula)
                coefficients.append(coefficient)
        left_atoms, right_atoms = atom_totals(reactants, products, coefficients)
        checks: list[VerificationCheck] = []
        all_elements = sorted(set(left_atoms) | set(right_atoms))
        for element in all_elements:
            left_count = left_atoms.get(element, 0)
            right_count = right_atoms.get(element, 0)
            checks.append(
                VerificationCheck(
                    name=f"Check {element} atoms",
                    outcome=CheckOutcome.PASS if left_count == right_count else CheckOutcome.FAIL,
                    detail=f"Left: {left_count}; right: {right_count}.",
                )
            )
        return checks

    def _verify_stoichiometry(
        self, kind: str, text: str, solution: SolutionResult
    ) -> list[VerificationCheck]:
        if kind == "stoichiometry_mass":
            match = _MASS_FROM_MOLES.match(text)
            if not match:
                return [
                    VerificationCheck(
                        name="Read the conversion",
                        outcome=CheckOutcome.FAIL,
                        detail="The original mole-to-mass question could not be read.",
                    )
                ]
            expected = float(match.group("amount")) * molar_mass(match.group("formula"))
        else:
            match = _MOLES_FROM_MASS.match(text)
            if not match:
                return [
                    VerificationCheck(
                        name="Read the conversion",
                        outcome=CheckOutcome.FAIL,
                        detail="The original mass-to-mole question could not be read.",
                    )
                ]
            expected = float(match.group("mass")) / molar_mass(match.group("formula"))
        proposed = float(solution.final_answer.values[0])
        return [
            VerificationCheck(
                name="Recalculate the conversion",
                outcome=CheckOutcome.PASS if _close(proposed, expected) else CheckOutcome.FAIL,
                detail=f"Independent result: {expected:.6f}.",
            )
        ]

    def _unreadable(self, message: str) -> VerificationResult:
        return summarize_verification([], method=None, notes=[message])
