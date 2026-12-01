"""Independent checks for descriptive statistics, counting, and simple probability."""

from __future__ import annotations

import math
import re
from collections import Counter
from fractions import Fraction

import sympy

from solvex.core.exceptions import QuestionParseError, SolveCancelled
from solvex.core.models import (
    CheckOutcome,
    ParsedQuestion,
    SolutionResult,
    VerificationCheck,
    VerificationResult,
)
from solvex.engines.base.interface import SolveContext
from solvex.engines.mathematics.expression import to_sympy
from solvex.engines.mathematics.parser import parse_expression
from solvex.verification.results import summarize_verification

_OPERATION = re.compile(
    r"^(?P<kind>sample\s+variance|sample\s+standard\s+deviation|standard\s+deviation|"
    r"variance|mean|average|median|mode|range)\s+(?:of|for)\s+(?P<data>.+)$",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"[-+]?\d+(?:\.\d+)?(?:/\d+)?")
_COMBINATIONS = re.compile(
    r"^(?:combinations?|choose)\s+(?:of\s+)?(?P<n>\d+)\s*(?:choose|C)\s*(?P<k>\d+)$",
    re.IGNORECASE,
)
_PERMUTATIONS = re.compile(
    r"^permutations?\s+(?:of\s+)?(?P<n>\d+)\s*(?:choose|P)\s*(?P<k>\d+)$",
    re.IGNORECASE,
)
_BINOMIAL = re.compile(
    r"^probability\s+of\s+(?P<success>\d+)\s+(?:heads|successes)\s+in\s+"
    r"(?P<trials>\d+)\s+(?:coin\s+flips|trials)$",
    re.IGNORECASE,
)
_DIE = re.compile(
    r"^probability\s+of\s+rolling\s+(?:a|an)\s+(?P<face>\d+)\s+on\s+a\s+fair\s+die$",
    re.IGNORECASE,
)


def _values(data: str) -> list[Fraction]:
    return [Fraction(token) for token in _NUMBER.findall(data)]


def _parse_sympy(value: str) -> sympy.Expr:
    return to_sympy(parse_expression(value))


def _equal(left: sympy.Expr, right: sympy.Expr) -> bool:
    try:
        return sympy.simplify(left - right) == 0
    except Exception:
        return False


class StatisticsVerifier:
    """Recalculate the statistic with a separate implementation."""

    def verify(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        context.check_cancelled()
        text = question.normalized_text.strip()
        checks: list[VerificationCheck] = []
        try:
            combination = _COMBINATIONS.match(text)
            if combination:
                n = int(combination.group("n"))
                k = int(combination.group("k"))
                checks.append(
                    self._compare_count("Recompute combinations", math.comb(n, k), solution)
                )
                return self._summarize(checks, "Independent factorial calculation")

            permutation = _PERMUTATIONS.match(text)
            if permutation:
                n = int(permutation.group("n"))
                k = int(permutation.group("k"))
                checks.append(
                    self._compare_count("Recompute permutations", math.perm(n, k), solution)
                )
                return self._summarize(checks, "Independent factorial calculation")

            binomial = _BINOMIAL.match(text)
            if binomial:
                success = int(binomial.group("success"))
                trials = int(binomial.group("trials"))
                checks.append(
                    self._compare_fraction(
                        "Recompute binomial probability",
                        Fraction(math.comb(trials, success), 2**trials),
                        solution,
                    )
                )
                return self._summarize(checks, "Independent counting of outcomes")

            die = _DIE.match(text)
            if die:
                checks.append(
                    self._compare_fraction("Recompute die probability", Fraction(1, 6), solution)
                )
                return self._summarize(checks, "Independent counting of outcomes")

            operation = _OPERATION.match(text)
            if not operation:
                return summarize_verification(
                    [],
                    method=None,
                    notes=["No independent statistics check is available for this question."],
                )
            kind = re.sub(r"\s+", " ", operation.group("kind").lower())
            values = _values(operation.group("data"))
            if not values:
                return summarize_verification(
                    [],
                    method=None,
                    notes=["The verifier could not find the data values."],
                )

            if kind in ("mean", "average"):
                expected = sum(values, Fraction(0)) / len(values)
                checks.append(self._compare_fraction("Recompute the mean", expected, solution))
            elif kind == "median":
                ordered = sorted(values)
                middle = len(ordered) // 2
                expected = (
                    ordered[middle]
                    if len(ordered) % 2
                    else (ordered[middle - 1] + ordered[middle]) / 2
                )
                checks.append(self._compare_fraction("Recompute the median", expected, solution))
            elif kind == "mode":
                counts = Counter(values)
                highest = max(counts.values())
                modes = {value for value, count in counts.items() if count == highest}
                if highest == 1:
                    checks.append(
                        VerificationCheck(
                            name="Recompute the mode",
                            outcome=CheckOutcome.PASS
                            if not solution.final_answer.values
                            else CheckOutcome.FAIL,
                            detail="Every value occurs once, so there is no mode.",
                        )
                    )
                else:
                    proposed = {_parse_sympy(value) for value in solution.final_answer.values}
                    expected_expr = {
                        sympy.Rational(value.numerator, value.denominator) for value in modes
                    }
                    checks.append(
                        VerificationCheck(
                            name="Recompute the mode",
                            outcome=CheckOutcome.PASS
                            if proposed == expected_expr
                            else CheckOutcome.FAIL,
                            detail="Frequency table: "
                            + ", ".join(
                                f"{value}: {count}" for value, count in sorted(counts.items())
                            ),
                        )
                    )
            elif kind == "range":
                expected = max(values) - min(values)
                checks.append(self._compare_fraction("Recompute the range", expected, solution))
            elif kind in ("variance", "sample variance"):
                mean = sum(values, Fraction(0)) / len(values)
                denominator = len(values) - 1 if kind.startswith("sample") else len(values)
                expected = sum(((value - mean) ** 2 for value in values), Fraction(0)) / denominator
                checks.append(self._compare_fraction("Recompute the variance", expected, solution))
            elif kind in ("standard deviation", "sample standard deviation"):
                mean = sum(values, Fraction(0)) / len(values)
                denominator = len(values) - 1 if kind.startswith("sample") else len(values)
                variance = sum(((value - mean) ** 2 for value in values), Fraction(0)) / denominator
                expected = sympy.sqrt(sympy.Rational(variance.numerator, variance.denominator))
                checks.append(
                    self._compare_expression("Recompute the standard deviation", expected, solution)
                )
            return self._summarize(checks, "Independent statistics recalculation")
        except SolveCancelled:
            raise
        except (QuestionParseError, ValueError, ZeroDivisionError, OverflowError):
            return summarize_verification(
                [],
                method=None,
                notes=["The statistics verifier could not re-read the question."],
            )

    def _compare_count(
        self, name: str, expected: int, solution: SolutionResult
    ) -> VerificationCheck:
        return self._compare_expression(name, sympy.Integer(expected), solution)

    def _compare_fraction(
        self, name: str, expected: Fraction, solution: SolutionResult
    ) -> VerificationCheck:
        return self._compare_expression(
            name, sympy.Rational(expected.numerator, expected.denominator), solution
        )

    def _compare_expression(
        self, name: str, expected: sympy.Expr, solution: SolutionResult
    ) -> VerificationCheck:
        if not solution.final_answer.values:
            return VerificationCheck(
                name=name,
                outcome=CheckOutcome.FAIL,
                detail="The solution did not include a machine-readable value.",
            )
        try:
            proposed = _parse_sympy(solution.final_answer.values[0])
        except QuestionParseError:
            return VerificationCheck(
                name=name,
                outcome=CheckOutcome.SKIP,
                detail="The proposed value could not be re-read for verification.",
            )
        passed = _equal(proposed, expected)
        return VerificationCheck(
            name=name,
            outcome=CheckOutcome.PASS if passed else CheckOutcome.FAIL,
            detail=f"Independent result: {sympy.sstr(expected)}.",
        )

    def _summarize(self, checks: list[VerificationCheck], method: str) -> VerificationResult:
        return summarize_verification(
            checks,
            method=method,
            notes=["The statistic is recalculated independently from the original data."],
        )
