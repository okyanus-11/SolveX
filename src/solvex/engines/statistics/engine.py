"""Descriptive statistics, simple probability, and counting."""

from __future__ import annotations

import math
import re
from collections import Counter
from fractions import Fraction
from time import perf_counter

import sympy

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

_NUMBER = re.compile(r"[-+]?\d+(?:\.\d+)?(?:/\d+)?")
_OPERATION = re.compile(
    r"^(?P<kind>sample\s+variance|sample\s+standard\s+deviation|standard\s+deviation|"
    r"variance|mean|average|median|mode|range)\s+(?:of|for)\s+(?P<data>.+)$",
    re.IGNORECASE,
)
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


def _parse_values(data: str) -> list[Fraction]:
    tokens = _NUMBER.findall(data)
    if not tokens:
        raise ValueError("No numbers were found in the data set.")
    try:
        return [Fraction(token) for token in tokens]
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError("A data value could not be read as a number.") from error


def _format_number(value: Fraction | sympy.Expr) -> str:
    if isinstance(value, Fraction):
        if value.denominator == 1:
            return str(value.numerator)
        decimal = f"{float(value):.10g}"
        return f"{value.numerator}/{value.denominator} ≈ {decimal}"
    simplified = sympy.simplify(value)
    if simplified.is_Rational:
        return _format_number(Fraction(int(simplified.p), int(simplified.q)))
    text = sympy.sstr(simplified).replace("**", "^")
    try:
            decimal = float(simplified.evalf(12))  # type: ignore
    except (TypeError, ValueError, OverflowError):
        return text
    if math.isfinite(decimal):  # type: ignore
        return f"{text} ≈ {decimal:.10g}"
    return text


def _mean(values: list[Fraction]) -> Fraction:
    return sum(values, Fraction(0)) / len(values)


class StatisticsEngine(SolverEngine):
    engine_id = "statistics.core"

    def __init__(self) -> None:
        self._capabilities = EngineCapabilities(
            engine_id=self.engine_id,
            display_name="Statistics",
            subjects=[Subject.STATISTICS],
            problem_types=[ProblemType.EXPRESSION, ProblemType.EQUATION],
            offline=True,
            requires_ai=False,
            languages=["en"],
            limitations=[
                "Descriptive statistics for one numeric data set.",
                "Population and sample variance are distinguished by wording.",
                "Simple binomial and fair-die probability.",
                "Combinations and permutations with non-negative integers.",
            ],
        )

    @property
    def capabilities(self) -> EngineCapabilities:
        return self._capabilities

    def validate(self, question: ParsedQuestion) -> list[str]:
        errors: list[str] = []
        if question.subject is not Subject.STATISTICS:
            errors.append("The statistics engine only handles statistics questions.")
        if question.problem_type not in self._capabilities.problem_types:
            errors.append("This statistics problem type is not supported.")
        if not question.normalized_text.strip():
            errors.append("The question does not contain a statistics request.")
        return errors

    def solve(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        started = perf_counter()
        context.check_cancelled()
        try:
            result = self._solve(question, context)
        except (ValueError, ZeroDivisionError) as error:
            result = failed_result(question, self.engine_id, str(error))
        except Exception:
            result = failed_result(
                question,
                self.engine_id,
                "The statistics calculation could not be completed safely.",
            )
        result.processing_time = perf_counter() - started
        return result

    def _solve(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        text = question.normalized_text.strip()

        combination = _COMBINATIONS.match(text)
        if combination:
            return self._solve_counting(question, combination, permutations=False)

        permutation = _PERMUTATIONS.match(text)
        if permutation:
            return self._solve_counting(question, permutation, permutations=True)

        binomial = _BINOMIAL.match(text)
        if binomial:
            return self._solve_binomial(question, binomial)

        die = _DIE.match(text)
        if die:
            return self._solve_die(question, die)

        operation = _OPERATION.match(text)
        if not operation:
            return unsupported_result(
                question,
                self.engine_id,
                "This statistics request is not supported yet. Try a mean, median, mode, "
                "range, variance, standard deviation, combination, permutation, or simple "
                "probability question.",
            )

        kind = re.sub(r"\s+", " ", operation.group("kind").lower())
        values = _parse_values(operation.group("data"))
        context.check_cancelled()

        if kind in ("mean", "average"):
            return self._solve_mean(question, values)
        if kind == "median":
            return self._solve_median(question, values)
        if kind == "mode":
            return self._solve_mode(question, values)
        if kind == "range":
            return self._solve_range(question, values)
        if kind in ("variance", "sample variance"):
            return self._solve_variance(question, values, sample=kind.startswith("sample"))
        if kind in ("standard deviation", "sample standard deviation"):
            return self._solve_standard_deviation(
                question, values, sample=kind.startswith("sample")
            )
        return unsupported_result(
            question,
            self.engine_id,
            "That descriptive statistic is not supported yet.",
        )

    def _solve_mean(self, question: ParsedQuestion, values: list[Fraction]) -> SolutionResult:
        total = sum(values, Fraction(0))
        mean = total / len(values)
        steps = [
            ExplanationStep(
                title="Add the values",
                detail=f"Add all {len(values)} values in the data set.",
                expression=" + ".join(_format_number(value) for value in values),
            ),
            ExplanationStep(
                title="Divide by the number of values",
                detail=f"Total = {_format_number(total)}; count = {len(values)}.",
                expression=f"mean = {_format_number(mean)}",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=_format_number(mean),
                values=[f"{mean.numerator}/{mean.denominator}"],
                kind="number",
            ),
            steps=steps,
            method="Arithmetic mean of a numeric data set",
            confidence=0.99,
        )

    def _solve_median(self, question: ParsedQuestion, values: list[Fraction]) -> SolutionResult:
        ordered = sorted(values)
        middle = len(ordered) // 2
        if len(ordered) % 2:
            median = ordered[middle]
            detail = f"The middle value of the sorted data is {_format_number(median)}."
        else:
            median = (ordered[middle - 1] + ordered[middle]) / 2
            detail = (
                f"The two middle values are {_format_number(ordered[middle - 1])} and "
                f"{_format_number(ordered[middle])}; average them."
            )
        steps = [
            ExplanationStep(
                title="Sort the data",
                expression=", ".join(_format_number(value) for value in ordered),
            ),
            ExplanationStep(
                title="Locate the median",
                detail=detail,
                expression=f"median = {_format_number(median)}",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=_format_number(median),
                values=[f"{median.numerator}/{median.denominator}"],
                kind="number",
            ),
            steps=steps,
            method="Median of a sorted numeric data set",
            confidence=0.99,
        )

    def _solve_mode(self, question: ParsedQuestion, values: list[Fraction]) -> SolutionResult:
        counts = Counter(values)
        highest = max(counts.values())
        modes = sorted(value for value, count in counts.items() if count == highest)
        if highest == 1:
            display = "No mode; every value occurs once."
            values_out: list[str] = []
        else:
            display = "Mode: " + ", ".join(_format_number(value) for value in modes)
            values_out = [f"{value.numerator}/{value.denominator}" for value in modes]
        steps = [
            ExplanationStep(
                title="Count each value",
                detail=", ".join(
                    f"{_format_number(value)} occurs {count} time(s)"
                    for value, count in sorted(counts.items())
                ),
            ),
            ExplanationStep(
                title="Select the most frequent value",
                expression=display,
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(display=display, values=values_out, kind="number"),
            steps=steps,
            method="Frequency analysis for the mode",
            confidence=0.99,
        )

    def _solve_range(self, question: ParsedQuestion, values: list[Fraction]) -> SolutionResult:
        smallest = min(values)
        largest = max(values)
        spread = largest - smallest
        steps = [
            ExplanationStep(
                title="Find the smallest and largest values",
                expression=(f"min = {_format_number(smallest)}, max = {_format_number(largest)}"),
            ),
            ExplanationStep(
                title="Subtract",
                detail="The range is the largest value minus the smallest value.",
                expression=f"range = {_format_number(spread)}",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=_format_number(spread),
                values=[f"{spread.numerator}/{spread.denominator}"],
                kind="number",
            ),
            steps=steps,
            method="Range of a numeric data set",
            confidence=0.99,
        )

    def _solve_variance(
        self, question: ParsedQuestion, values: list[Fraction], *, sample: bool
    ) -> SolutionResult:
        if len(values) < 2 and sample:
            return failed_result(
                question,
                self.engine_id,
                "A sample variance needs at least two values.",
            )
        mean = _mean(values)
        squared = [(value - mean) ** 2 for value in values]
        denominator = len(values) - 1 if sample else len(values)
        variance = sum(squared, Fraction(0)) / denominator
        label = "sample variance" if sample else "population variance"
        steps = [
            ExplanationStep(
                title="Find the mean",
                expression=f"mean = {_format_number(mean)}",
            ),
            ExplanationStep(
                title="Square each deviation",
                expression=", ".join(
                    f"({_format_number(value)} - {_format_number(mean)})^2" for value in values
                ),
            ),
            ExplanationStep(
                title=f"Divide by {denominator}",
                detail=(
                    "Use n - 1 for sample variance." if sample else "Use n for population variance."
                ),
                expression=f"{label} = {_format_number(variance)}",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=_format_number(variance),
                values=[f"{variance.numerator}/{variance.denominator}"],
                kind="number",
            ),
            steps=steps,
            method=f"{label.capitalize()} from squared deviations",
            confidence=0.99,
        )

    def _solve_standard_deviation(
        self, question: ParsedQuestion, values: list[Fraction], *, sample: bool
    ) -> SolutionResult:
        variance_result = self._solve_variance(question, values, sample=sample)
        if variance_result.status is not SolutionStatus.SUCCESS:
            return variance_result
        variance_text = variance_result.final_answer.values[0]
        variance = Fraction(variance_text)
        standard_deviation = sympy.sqrt(sympy.Rational(variance.numerator, variance.denominator))
        label = "Sample standard deviation" if sample else "Population standard deviation"
        steps = [
            *variance_result.explanation_steps,
            ExplanationStep(
                title="Take the square root of the variance",
                expression=f"standard deviation = {_format_number(standard_deviation)}",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=_format_number(standard_deviation),
                values=[sympy.sstr(standard_deviation)],
                kind="number",
            ),
            steps=steps,
            method=f"{label} from the variance",
            confidence=0.98,
        )

    def _solve_counting(
        self,
        question: ParsedQuestion,
        match: re.Match[str],
        *,
        permutations: bool,
    ) -> SolutionResult:
        n = int(match.group("n"))
        k = int(match.group("k"))
        if k > n:
            return failed_result(
                question,
                self.engine_id,
                "The number of selected items cannot exceed the total number of items.",
            )
        value = math.perm(n, k) if permutations else math.comb(n, k)
        name = "permutations" if permutations else "combinations"
        formula = "n! / (n - k)!" if permutations else "n! / (k!(n - k)!)"
        steps = [
            ExplanationStep(
                title=f"Apply the {name} formula",
                expression=f"{formula} with n = {n}, k = {k}",
            ),
            ExplanationStep(
                title="Calculate",
                expression=str(value),
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(display=str(value), values=[str(value)], kind="number"),
            steps=steps,
            method=f"Counting {name} without replacement",
            confidence=0.99,
        )

    def _solve_binomial(self, question: ParsedQuestion, match: re.Match[str]) -> SolutionResult:
        success = int(match.group("success"))
        trials = int(match.group("trials"))
        if success > trials:
            return failed_result(
                question,
                self.engine_id,
                "The number of successes cannot exceed the number of trials.",
            )
        numerator = math.comb(trials, success)
        denominator = 2**trials
        probability = Fraction(numerator, denominator)
        steps = [
            ExplanationStep(
                title="Count the favourable outcomes",
                expression=f"C({trials}, {success}) = {numerator}",
            ),
            ExplanationStep(
                title="Divide by all equally likely outcomes",
                expression=f"{numerator} / 2^{trials} = {_format_number(probability)}",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=_format_number(probability),
                values=[f"{probability.numerator}/{probability.denominator}"],
                kind="probability",
            ),
            steps=steps,
            method="Binomial probability for fair coin flips",
            assumptions=["Each coin flip is independent and fair."],
            confidence=0.99,
        )

    def _solve_die(self, question: ParsedQuestion, match: re.Match[str]) -> SolutionResult:
        face = int(match.group("face"))
        if not 1 <= face <= 6:
            return failed_result(
                question,
                self.engine_id,
                "A standard fair die has faces numbered 1 through 6.",
            )
        probability = Fraction(1, 6)
        steps = [
            ExplanationStep(
                title="Count the favourable outcome",
                detail="One face is the desired result.",
                expression="1 favourable outcome",
            ),
            ExplanationStep(
                title="Divide by all equally likely outcomes",
                expression=f"1 / 6 = {_format_number(probability)}",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=_format_number(probability),
                values=["1/6"],
                kind="probability",
            ),
            steps=steps,
            method="Probability with a fair six-sided die",
            assumptions=["The die is fair and each face is equally likely."],
            confidence=0.99,
        )
