"""Independent checks for base conversion and algorithm-complexity answers."""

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
from solvex.verification.results import summarize_verification

_BASE_NAMES = {
    "binary": 2,
    "base2": 2,
    "base 2": 2,
    "octal": 8,
    "base8": 8,
    "base 8": 8,
    "decimal": 10,
    "base10": 10,
    "base 10": 10,
    "hexadecimal": 16,
    "hex": 16,
    "base16": 16,
    "base 16": 16,
}
_CONVERT = re.compile(
    r"^(?P<value>[0-9A-Fa-fx]+)"
    r"(?:\s+(?P<source>binary|octal|decimal|hexadecimal|hex|base\s*\d+))?"
    r"\s+to\s+(?P<target>binary|octal|decimal|hexadecimal|hex|base\s*\d+)$",
    re.IGNORECASE,
)
_CONVERT_OF = re.compile(
    r"^(?P<target>binary|octal|decimal|hexadecimal|hex)\s+of\s+"
    r"(?P<value>[0-9A-Fa-fx]+)$",
    re.IGNORECASE,
)
_COMPLEXITY = re.compile(
    r"^(?:time\s+complexity|big\s+o|complexity)\s+of\s+(?P<algorithm>[a-z0-9 ]+)$",
    re.IGNORECASE,
)
_COMPLEXITIES = {
    "binary search": "O(log n)",
    "linear search": "O(n)",
    "merge sort": "O(n log n)",
    "heap sort": "O(n log n)",
    "quick sort": "O(n log n) average; O(n^2) worst",
    "bubble sort": "O(n^2)",
    "insertion sort": "O(n^2)",
    "selection sort": "O(n^2)",
    "depth first search": "O(V + E)",
    "breadth first search": "O(V + E)",
    "hash table lookup": "O(1) average",
}


def _base(value: str | None) -> int:
    normalized = re.sub(r"\s+", " ", (value or "decimal").strip().lower())
    return _BASE_NAMES[normalized]


def _render(number: int, base: int) -> str:
    if base == 2:
        return "0b" + format(number, "b")
    if base == 8:
        return "0o" + format(number, "o")
    if base == 16:
        return "0x" + format(number, "X")
    return str(number)


class ComputerScienceVerifier:
    def verify(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        context.check_cancelled()
        try:
            text = question.normalized_text.strip()
            complexity = _COMPLEXITY.match(text)
            if complexity:
                algorithm = re.sub(r"\s+", " ", complexity.group("algorithm").lower())
                expected = _COMPLEXITIES.get(algorithm)
                if expected is None:
                    return summarize_verification(
                        [],
                        method=None,
                        notes=["The algorithm is not in the independent reference table."],
                    )
                checks = [
                    VerificationCheck(
                        name="Look up the complexity independently",
                        outcome=CheckOutcome.PASS
                        if solution.final_answer.display == expected
                        else CheckOutcome.FAIL,
                        detail=f"Reference result: {expected}.",
                    )
                ]
                return summarize_verification(
                    checks, method="Independent complexity reference lookup"
                )

            conversion = _CONVERT.match(text) or _CONVERT_OF.match(text)
            if conversion is None:
                return summarize_verification(
                    [],
                    method=None,
                    notes=["No independent computer-science check is available."],
                )
            target_base = _base(conversion.groupdict().get("target"))
            source_spec = conversion.groupdict().get("source")
            if source_spec is None and conversion.group("value").lower().startswith("0x"):
                source_base = 16
            else:
                source_base = _base(source_spec)
            number = int(conversion.group("value"), source_base)
            expected = _render(number, target_base)
            checks = [
                VerificationCheck(
                    name="Convert the value independently",
                    outcome=CheckOutcome.PASS
                    if solution.final_answer.display == expected
                    else CheckOutcome.FAIL,
                    detail=f"Independent conversion: {number} in base {target_base} is {expected}.",
                )
            ]
            return summarize_verification(checks, method="Independent base conversion")
        except SolveCancelled:
            raise
        except (ValueError, KeyError):
            return summarize_verification(
                [],
                method=None,
                notes=["The computer-science verifier could not re-read the question."],
            )
