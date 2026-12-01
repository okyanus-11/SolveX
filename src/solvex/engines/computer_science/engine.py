"""Number-base conversion and a small, explicit algorithm-complexity reference."""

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

_BASES = {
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
    "binary search": ("O(log n)", "The search interval is halved each step."),
    "linear search": ("O(n)", "Every element may be inspected once."),
    "merge sort": ("O(n log n)", "The input is split into halves and merged in linear time."),
    "heap sort": ("O(n log n)", "Heap operations take logarithmic time for each element."),
    "quick sort": (
        "O(n log n) average; O(n^2) worst",
        "Balanced partitions are expected, but a bad pivot can degrade to quadratic.",
    ),
    "bubble sort": ("O(n^2)", "Adjacent comparisons are repeated over the list."),
    "insertion sort": ("O(n^2)", "Each element may move across the sorted prefix."),
    "selection sort": ("O(n^2)", "Each pass scans the remaining unsorted elements."),
    "depth first search": ("O(V + E)", "Every vertex and edge is visited at most once."),
    "breadth first search": ("O(V + E)", "Every vertex and edge is visited at most once."),
    "hash table lookup": ("O(1) average", "Average lookup uses constant expected time."),
}


def _base(value: str | None) -> int:
    if value is None:
        return 10
    normalized = re.sub(r"\s+", " ", value.strip().lower())
    if normalized not in _BASES:
        raise ValueError(f"The base '{value}' is not supported.")
    return _BASES[normalized]


def _parse_digits(value: str, base: int) -> int:
    text = value.strip().lower()
    if text.startswith("0x"):
        if base != 16:
            raise ValueError("A 0x prefix is only valid for hexadecimal.")
        text = text[2:]
    try:
        number = int(text, base)
    except ValueError as error:
        raise ValueError(f"'{value}' is not a valid base-{base} number.") from error
    if number < 0:
        raise ValueError("Negative bases are not supported.")
    return number


def _render(number: int, base: int) -> str:
    if base == 2:
        return "0b" + format(number, "b")
    if base == 8:
        return "0o" + format(number, "o")
    if base == 16:
        return "0x" + format(number, "X")
    return str(number)


class ComputerScienceEngine(SolverEngine):
    engine_id = "computer_science.core"

    def __init__(self) -> None:
        self._capabilities = EngineCapabilities(
            engine_id=self.engine_id,
            display_name="Computer Science",
            subjects=[Subject.COMPUTER_SCIENCE],
            problem_types=[ProblemType.EXPRESSION, ProblemType.EQUATION],
            offline=True,
            requires_ai=False,
            languages=["en"],
            limitations=[
                "Number-base conversion with bases 2, 8, 10, and 16.",
                "Complexity lookup for a small named set of algorithms.",
                "No code execution, tracing, or general algorithm design.",
            ],
        )

    @property
    def capabilities(self) -> EngineCapabilities:
        return self._capabilities

    def validate(self, question: ParsedQuestion) -> list[str]:
        errors: list[str] = []
        if question.subject is not Subject.COMPUTER_SCIENCE:
            errors.append("The computer-science engine only handles its own questions.")
        if question.problem_type not in self._capabilities.problem_types:
            errors.append("This computer-science problem type is not supported.")
        if not question.normalized_text.strip():
            errors.append("The question does not contain a computer-science request.")
        return errors

    def solve(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        started = perf_counter()
        context.check_cancelled()
        try:
            result = self._solve(question)
        except ValueError as error:
            result = failed_result(question, self.engine_id, str(error))
        except Exception:
            result = failed_result(
                question,
                self.engine_id,
                "The computer-science calculation could not be completed.",
            )
        result.processing_time = perf_counter() - started
        return result

    def _solve(self, question: ParsedQuestion) -> SolutionResult:
        text = question.normalized_text.strip()

        complexity = _COMPLEXITY.match(text)
        if complexity:
            algorithm = re.sub(r"\s+", " ", complexity.group("algorithm").strip().lower())
            if algorithm not in _COMPLEXITIES:
                return unsupported_result(
                    question,
                    self.engine_id,
                    f"The complexity of '{algorithm}' is not in SOLVEX's reference table.",
                )
            complexity_text, explanation = _COMPLEXITIES[algorithm]
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(
                    display=complexity_text,
                    values=[complexity_text],
                    kind="complexity",
                ),
                steps=[
                    ExplanationStep(
                        title="Identify the algorithm",
                        expression=algorithm,
                    ),
                    ExplanationStep(
                        title="State the growth rate",
                        detail=explanation,
                        expression=complexity_text,
                    ),
                ],
                method="Lookup in the verified algorithm-complexity reference",
                confidence=0.97,
            )

        conversion = _CONVERT.match(text)
        if conversion is None:
            conversion = _CONVERT_OF.match(text)
        if conversion is None:
            return unsupported_result(
                question,
                self.engine_id,
                "This computer-science request is not supported yet. Try a base conversion "
                "or an algorithm complexity question.",
            )

        target_spec = conversion.groupdict().get("target")
        source_spec = conversion.groupdict().get("source")
        target_base = _base(target_spec)
        if source_spec is None and conversion.group("value").lower().startswith("0x"):
            source_base = 16
        else:
            source_base = _base(source_spec)
        number = _parse_digits(conversion.group("value"), source_base)
        rendered = _render(number, target_base)
        source_name = {2: "binary", 8: "octal", 10: "decimal", 16: "hexadecimal"}[source_base]
        target_name = {2: "binary", 8: "octal", 10: "decimal", 16: "hexadecimal"}[target_base]
        steps = [
            ExplanationStep(
                title="Read the source number",
                detail=f"Interpret the digits in base {source_base} ({source_name}).",
                expression=conversion.group("value"),
            ),
            ExplanationStep(
                title="Convert through the integer value",
                expression=f"decimal value = {number}",
            ),
            ExplanationStep(
                title=f"Write the number in {target_name}",
                expression=rendered,
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=rendered,
                values=[str(number), str(target_base)],
                kind="number_base",
            ),
            steps=steps,
            method=f"Base-{source_base} to base-{target_base} conversion",
            confidence=0.99,
        )
