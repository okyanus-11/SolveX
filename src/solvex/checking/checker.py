"""Compare a student's final answer with the solved answer using the restricted syntax."""

from __future__ import annotations

import logging
import re
from collections.abc import Sequence

import sympy

from solvex.core.exceptions import QuestionParseError
from solvex.core.models import (
    CheckReport,
    CheckVerdict,
    SolutionStatus,
    SolveOutcome,
)
from solvex.engines.mathematics.expression import (
    Expression,
    SymbolNode,
    evaluate,
    free_symbols,
    to_sympy,
)
from solvex.engines.mathematics.parser import (
    parse_expression,
    parse_relation,
)

logger = logging.getLogger(__name__)

_SPLIT_ANSWERS = re.compile(r"\s*(?:;|\n|,|\bor\b|\band\b)\s*", re.IGNORECASE)
_NO_REAL = re.compile(r"\b(no\s+(?:real\s+)?solutions?|none|never)\b", re.IGNORECASE)
_NO_SOLUTION = re.compile(r"\b(no\s+solutions?|inconsistent|impossible)\b", re.IGNORECASE)
_INFINITE = re.compile(r"\b(infinite(?:ly)?(?:\s+many)?|all\s+real\s+numbers?)\b", re.IGNORECASE)
_IDENTITY = re.compile(r"\b(true|all\s+values|identity)\b", re.IGNORECASE)
_TOLERANCE = 1e-9


class AnswerChecker:
    """Check final answers, never the student's method or reasoning."""

    def check(self, outcome: SolveOutcome, attempt: str) -> CheckReport:
        solution = outcome.solution
        expected = solution.final_answer.display
        cleaned = " ".join(attempt.split())
        if not cleaned:
            return CheckReport(
                verdict=CheckVerdict.UNCLEAR,
                attempt="",
                expected=expected,
                feedback="Enter a final answer so SOLVEX can compare it.",
            )
        if solution.status in (SolutionStatus.FAILED, SolutionStatus.UNSUPPORTED):
            return CheckReport(
                verdict=CheckVerdict.UNCLEAR,
                attempt=cleaned,
                expected=expected,
                feedback="SOLVEX could not solve this question, so it cannot check the answer.",
            )

        kind = solution.final_answer.kind
        try:
            if kind == "equation_solution":
                return self._check_roots(cleaned, expected, solution.final_answer.values)
            if kind == "system_solution":
                return self._check_system(cleaned, expected, solution.final_answer.values)
            if kind in ("expression", "number", "derivative"):
                return self._check_expression(cleaned, expected, solution.final_answer.values)
            if kind == "no_real_solution":
                return self._check_phrase(
                    cleaned,
                    expected,
                    _NO_REAL,
                    "The equation has no real solutions.",
                )
            if kind == "system_no_solution":
                return self._check_phrase(
                    cleaned,
                    expected,
                    _NO_SOLUTION,
                    "The system is inconsistent, so it has no solution.",
                )
            if kind == "system_infinite":
                return self._check_phrase(
                    cleaned,
                    expected,
                    _INFINITE,
                    "The equations are dependent, so there are infinitely many solutions.",
                )
            if kind == "identity":
                return self._check_phrase(
                    cleaned,
                    expected,
                    _IDENTITY,
                    "The statement is true for all permitted values.",
                )
            if kind == "contradiction":
                return self._check_phrase(
                    cleaned,
                    expected,
                    _NO_SOLUTION,
                    "The statement is a contradiction, so it has no solution.",
                )
        except (QuestionParseError, ValueError, TypeError, ZeroDivisionError, OverflowError):
            return CheckReport(
                verdict=CheckVerdict.UNCLEAR,
                attempt=cleaned,
                expected=expected,
                feedback=(
                    "SOLVEX could not read that answer. Use typed notation such as "
                    "x = 2, 3 or 3x^2 - 1."
                ),
            )
        except Exception:
            logger.exception("Answer comparison failed unexpectedly")
            return CheckReport(
                verdict=CheckVerdict.UNCLEAR,
                attempt=cleaned,
                expected=expected,
                feedback="SOLVEX could not compare that answer because of an internal error.",
            )

        return CheckReport(
            verdict=CheckVerdict.UNCLEAR,
            attempt=cleaned,
            expected=expected,
            feedback="This answer type cannot be compared yet.",
        )

    def _check_phrase(
        self,
        attempt: str,
        expected: str,
        pattern: re.Pattern[str],
        explanation: str,
    ) -> CheckReport:
        if pattern.search(attempt):
            return CheckReport(
                verdict=CheckVerdict.CORRECT,
                attempt=attempt,
                expected=expected,
                feedback=f"Your conclusion matches: {explanation}",
                details=["The conclusion matches the solved result."],
            )
        return CheckReport(
            verdict=CheckVerdict.INCORRECT,
            attempt=attempt,
            expected=expected,
            feedback="That conclusion does not match the solved result.",
            details=[f"Expected: {expected}", explanation],
        )

    def _parse_candidates(self, attempt: str) -> list[sympy.Expr]:
        parts = [part.strip() for part in _SPLIT_ANSWERS.split(attempt) if part.strip()]
        if not parts:
            raise QuestionParseError("No answer values were supplied.")
        values: list[sympy.Expr] = []
        for part in parts:
            if "=" in part:
                relation = parse_relation(part)
                if relation.right is None:
                    raise QuestionParseError("An equals sign needs a value on both sides.")
                candidate = relation.right
            else:
                candidate = parse_expression(part)
            if free_symbols(candidate):
                raise QuestionParseError("The answer still contains a variable.")
            values.append(to_sympy(candidate))
        return values

    def _check_roots(
        self, attempt: str, expected_display: str, expected_values: Sequence[str]
    ) -> CheckReport:
        candidates = self._parse_candidates(attempt)
        expected = [to_sympy(parse_expression(value)) for value in expected_values]
        unmatched = list(expected)
        details: list[str] = []
        for candidate in candidates:
            match_index = next(
                (
                    index
                    for index, value in enumerate(unmatched)
                    if self._equivalent(candidate, value)
                ),
                None,
            )
            if match_index is None:
                details.append(f"{sympy.sstr(candidate)} does not match an expected solution.")
            else:
                details.append(f"{sympy.sstr(candidate)} matches an expected solution.")
                unmatched.pop(match_index)

        if unmatched:
            details.append(
                "Missing solution(s): " + ", ".join(sympy.sstr(value) for value in unmatched) + "."
            )
        if len(candidates) != len(expected):
            details.append(
                f"You supplied {len(candidates)} value(s); the solved result has {len(expected)}."
            )

        if not unmatched and len(candidates) == len(expected):
            return CheckReport(
                verdict=CheckVerdict.CORRECT,
                attempt=attempt,
                expected=expected_display,
                feedback=(
                    "Your final answer matches the solved values. Your method was not inspected."
                ),
                details=details,
            )
        return CheckReport(
            verdict=CheckVerdict.INCORRECT,
            attempt=attempt,
            expected=expected_display,
            feedback="This does not match all of the solved values. Review the working below.",
            details=details,
        )

    def _check_system(
        self, attempt: str, expected_display: str, expected_values: Sequence[str]
    ) -> CheckReport:
        expected: dict[str, sympy.Expr] = {}
        for value in expected_values:
            relation = parse_relation(value)
            if not isinstance(relation.left, SymbolNode) or relation.right is None:
                raise QuestionParseError("The solved system value has an unexpected form.")
            expected[relation.left.name] = to_sympy(relation.right)

        assignments: dict[str, sympy.Expr] = {}
        parts = [part.strip() for part in _SPLIT_ANSWERS.split(attempt) if part.strip()]
        details: list[str] = []
        for part in parts:
            relation = parse_relation(part)
            if not isinstance(relation.left, SymbolNode) or relation.right is None:
                details.append(f"'{part}' is not a variable assignment.")
                continue
            name = relation.left.name
            if free_symbols(relation.right):
                details.append(f"The value for {name} still contains a variable.")
                continue
            assignments[name] = to_sympy(relation.right)

        missing = sorted(set(expected) - set(assignments))
        extra = sorted(set(assignments) - set(expected))
        if missing:
            details.append("Missing assignment(s): " + ", ".join(missing) + ".")
        if extra:
            details.append("Unexpected variable(s): " + ", ".join(extra) + ".")
        for name in sorted(set(expected) & set(assignments)):
            if self._equivalent(assignments[name], expected[name]):
                details.append(f"{name} matches.")
            else:
                details.append(
                    f"{name} = {sympy.sstr(assignments[name])} does not match "
                    f"{name} = {sympy.sstr(expected[name])}."
                )

        if (
            not missing
            and not extra
            and all(self._equivalent(assignments[name], value) for name, value in expected.items())
        ):
            return CheckReport(
                verdict=CheckVerdict.CORRECT,
                attempt=attempt,
                expected=expected_display,
                feedback=(
                    "Every variable matches the solved system. Your method was not inspected."
                ),
                details=details,
            )
        return CheckReport(
            verdict=CheckVerdict.INCORRECT,
            attempt=attempt,
            expected=expected_display,
            feedback="At least one variable does not match the solved system.",
            details=details,
        )

    def _check_expression(
        self, attempt: str, expected_display: str, expected_values: Sequence[str]
    ) -> CheckReport:
        if not expected_values:
            raise QuestionParseError("The solved answer has no machine-readable expression.")
        expected_ast = parse_expression(expected_values[0])

        if "=" in attempt:
            relation = parse_relation(attempt)
            if relation.right is None:
                raise QuestionParseError("An equals sign needs a value on both sides.")
            candidate_ast = relation.right
        else:
            candidate_ast = parse_expression(attempt)

        candidate_symbols = free_symbols(candidate_ast)
        expected_symbols = free_symbols(expected_ast)
        details: list[str] = []
        if candidate_symbols != expected_symbols:
            details.append(
                f"Your answer uses {sorted(candidate_symbols) or 'no variables'}; "
                f"the solved answer uses {sorted(expected_symbols) or 'no variables'}."
            )
            return CheckReport(
                verdict=CheckVerdict.INCORRECT,
                attempt=attempt,
                expected=expected_display,
                feedback="The variables in your answer do not match the question.",
                details=details,
            )

        equivalent = self._expressions_equivalent(candidate_ast, expected_ast)
        details.append(
            "The expressions are equivalent."
            if equivalent
            else "The expressions are not equivalent."
        )
        if equivalent:
            return CheckReport(
                verdict=CheckVerdict.CORRECT,
                attempt=attempt,
                expected=expected_display,
                feedback=(
                    "Your final expression is equivalent to the solved answer. Your method "
                    "was not inspected."
                ),
                details=details,
            )
        return CheckReport(
            verdict=CheckVerdict.INCORRECT,
            attempt=attempt,
            expected=expected_display,
            feedback="Your expression is not equivalent to the solved answer.",
            details=details,
        )

    def _expressions_equivalent(self, actual: Expression, expected: Expression) -> bool:
        try:
            difference = sympy.simplify(to_sympy(actual) - to_sympy(expected))
            if difference == 0:
                return True
        except Exception:
            pass

        names = sorted(free_symbols(expected) | free_symbols(actual))
        points = (0.37, 1.23, 2.71) if names else (0.0, 1.0, 2.0)
        matched = 0
        for index, _point in enumerate(points):
            environment = {
                name: value + index * 0.11 for name, value in zip(names, points, strict=False)
            }
            try:
                actual_value = evaluate(actual, environment)
                expected_value = evaluate(expected, environment)
            except (ValueError, ZeroDivisionError, OverflowError):
                continue
            if not (
                abs(actual_value) < 1e12
                and abs(expected_value) < 1e12
                and abs(actual_value - expected_value)
                <= _TOLERANCE * max(1.0, abs(actual_value), abs(expected_value))
            ):
                return False
            matched += 1
        return matched >= min(2, len(points))

    @staticmethod
    def _equivalent(candidate: sympy.Expr, expected: sympy.Expr) -> bool:
        try:
            if sympy.simplify(candidate - expected) == 0:
                return True
        except Exception:
            pass
        try:
            candidate_value = complex(candidate.evalf(15))
            expected_value = complex(expected.evalf(15))
        except (TypeError, ValueError, OverflowError):
            return False
        if abs(candidate_value.imag) > _TOLERANCE or abs(expected_value.imag) > _TOLERANCE:
            return False
        return abs(candidate_value - expected_value) <= _TOLERANCE * max(
            1.0, abs(candidate_value), abs(expected_value)
        )
