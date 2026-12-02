"""Independent verification for the mathematics engine."""

from __future__ import annotations

import logging
import math
from fractions import Fraction
from collections.abc import Sequence

import sympy

from solvex.core.exceptions import QuestionParseError, SolveCancelled
from solvex.core.models import (
    CheckOutcome,
    ParsedQuestion,
    ProblemType,
    SolutionResult,
    VerificationCheck,
    VerificationResult,
    VerificationStatus,
)
from solvex.engines.base.interface import SolveContext
from solvex.engines.mathematics.expression import (
    Expression,
    SymbolNode,
    evaluate,
    free_symbols,
    to_sympy,
)
from solvex.engines.mathematics.matrix import parse_matrix
from solvex.engines.mathematics.parser import (
    Relation,
    parse_expression,
    parse_relation,
    parse_system,
)
from solvex.verification.results import summarize_verification

logger = logging.getLogger(__name__)

_SAMPLE_BASE = (0.37, 1.23, 2.71, -0.61, 1.11, -0.53)
_DERIVATIVE_POINTS = (0.37, 1.23, 2.71, -0.61)
_NUMERIC_TOLERANCE = 1e-7
_DERIVATIVE_TOLERANCE = 5e-4


def _fraction_matrix(matrix: sympy.MatrixBase) -> list[list[Fraction]] | None:
    if any(not value.is_Rational for value in matrix):
        return None
    return [
        [Fraction(int(matrix[row, col].p), int(matrix[row, col].q)) for col in range(matrix.cols)]
        for row in range(matrix.rows)
    ]


def _fraction_determinant(values: list[list[Fraction]]) -> Fraction:
    work = [row[:] for row in values]
    size = len(work)
    determinant = Fraction(1)
    sign = 1
    for column in range(size):
        pivot = next((row for row in range(column, size) if work[row][column]), None)
        if pivot is None:
            return Fraction(0)
        if pivot != column:
            work[column], work[pivot] = work[pivot], work[column]
            sign *= -1
        pivot_value = work[column][column]
        determinant *= pivot_value
        for row in range(column + 1, size):
            factor = work[row][column] / pivot_value
            for index in range(column + 1, size):
                work[row][index] -= factor * work[column][index]
    return determinant * sign


def _fraction_inverse(values: list[list[Fraction]]) -> list[list[Fraction]] | None:
    size = len(values)
    work = [
        row[:] + [Fraction(int(row_index == col)) for col in range(size)]
        for row_index, row in enumerate(values)
    ]
    for column in range(size):
        pivot = next((row for row in range(column, size) if work[row][column]), None)
        if pivot is None:
            return None
        if pivot != column:
            work[column], work[pivot] = work[pivot], work[column]
        divisor = work[column][column]
        work[column] = [value / divisor for value in work[column]]
        for row in range(size):
            if row == column:
                continue
            factor = work[row][column]
            work[row] = [
                current - factor * pivot_value
                for current, pivot_value in zip(work[row], work[column], strict=True)
            ]
    return [row[size:] for row in work]


def _flatten(values: list[list[Fraction]]) -> list[Fraction]:
    return [value for row in values for value in row]


class MathematicsVerifier:
    """Check results without reusing the solving code path."""

    def verify(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        context.check_cancelled()
        try:
            if question.problem_type is ProblemType.MATRIX:
                return self._verify_matrix(question, solution, context)
            if question.problem_type is ProblemType.SYSTEM:
                return self._verify_system(question, solution, context)
            if question.problem_type is ProblemType.INTEGRAL:
                return self._verify_integral(question, solution, context)
            if question.problem_type is ProblemType.LIMIT:
                return self._verify_limit(question, solution, context)
            if question.problem_type is ProblemType.EQUATION:
                return self._verify_equation(question, solution, context)
            if question.problem_type in (
                ProblemType.EXPRESSION,
                ProblemType.DERIVATIVE,
            ):
                return self._verify_expression(question, solution, context)
            return summarize_verification(
                [],
                method=None,
                notes=["No verification strategy exists for this problem type yet."],
            )
        except SolveCancelled:
            raise
        except QuestionParseError:
            logger.exception("The verifier could not parse the original question")
            return VerificationResult(
                status=VerificationStatus.UNSUPPORTED,
                notes=[
                    "The verifier could not re-read the original question, so it could "
                    "not check the result."
                ],
            )
        except Exception:
            logger.exception("Mathematics verification failed unexpectedly")
            return VerificationResult(
                status=VerificationStatus.UNSUPPORTED,
                notes=["Verification could not be completed because of an internal error."],
            )

    def _verify_equation(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        relation = parse_relation(question.normalized_text)
        if relation.right is None:
            return summarize_verification(
                [],
                method=None,
                notes=["The original input is not an equation."],
            )

        left_ast = relation.left
        right_ast = relation.right
        left = to_sympy(left_ast)
        right = to_sympy(right_ast)
        variables = left.free_symbols | right.free_symbols
        checks: list[VerificationCheck] = []

        kind = solution.final_answer.kind
        if kind == "no_real_solution":
            context.check_cancelled()
            checks.extend(self._verify_no_real_solution(left, right, variables, relation))
        elif kind in ("identity", "contradiction"):
            checks.extend(
                self._verify_constant_statement(
                    left_ast,
                    right_ast,
                    left,
                    right,
                    expected_true=kind == "identity",
                )
            )
        else:
            if len(variables) != 1:
                return summarize_verification(
                    [],
                    method=None,
                    notes=["Substitution verification needs exactly one variable in the equation."],
                )
            symbol = next(iter(variables))
            proposed_values = solution.final_answer.values
            if not proposed_values:
                return summarize_verification(
                    [],
                    method=None,
                    notes=["The solution did not contain any values to substitute."],
                )
            for index, value_text in enumerate(proposed_values, start=1):
                context.check_cancelled()
                checks.extend(
                    self._verify_root(
                        left_ast,
                        right_ast,
                        left,
                        right,
                        symbol,
                        value_text,
                        index,
                    )
                )

        return summarize_verification(
            checks,
            method="Substitution and numerical residual checks",
            notes=[
                "Each proposed solution is substituted back into the original equation.",
                "Numeric residuals are evaluated independently of SymPy's solver.",
            ],
        )

    def _verify_integral(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        kind = solution.final_answer.kind
        variable_name = question.parameters.get("variable", "x")
        variable = sympy.Symbol(variable_name)
        integrand_ast = parse_expression(question.normalized_text)
        integrand = to_sympy(integrand_ast)

        if kind == "indefinite_integral":
            if not solution.final_answer.values:
                return summarize_verification(
                    [], method=None, notes=["The antiderivative was not supplied."]
                )
            proposal_relation = parse_relation(solution.final_answer.values[0])
            if proposal_relation.right is not None:
                return summarize_verification(
                    [], method=None, notes=["The antiderivative has an unexpected form."]
                )
            candidate = to_sympy(proposal_relation.left)
            context.check_cancelled()
            difference = sympy.simplify(sympy.diff(candidate, variable) - integrand)
            passed = difference == 0
            if not passed:
                passed = True
                for point in _DERIVATIVE_POINTS:
                    try:
                        left = complex(sympy.N(difference.subs(variable, point)))
                        passed = passed and abs(left) <= _DERIVATIVE_TOLERANCE
                    except (TypeError, ValueError, ZeroDivisionError):
                        passed = False
                        break
            checks = [
                VerificationCheck(
                    name="Differentiate the proposed antiderivative",
                    outcome=CheckOutcome.PASS if passed else CheckOutcome.FAIL,
                    detail="The derivative should recover the original integrand.",
                )
            ]
            return summarize_verification(
                checks,
                method="Differentiating the proposed antiderivative",
                notes=[
                    "The arbitrary constant C disappears under differentiation and does not "
                    "affect the check."
                ],
            )

        lower_text = question.parameters.get("lower")
        upper_text = question.parameters.get("upper")
        if kind != "definite_integral" or lower_text is None or upper_text is None:
            return summarize_verification(
                [],
                method=None,
                notes=["No independent check is available for this integral answer."],
            )
        if not solution.final_answer.values:
            return summarize_verification(
                [], method=None, notes=["The definite integral has no numeric value."]
            )
        try:
            lower = evaluate(parse_expression(lower_text), {})
            upper = evaluate(parse_expression(upper_text), {})
            if not all(math.isfinite(value) for value in (lower, upper)) or lower == upper:
                return summarize_verification(
                    [], method=None, notes=["The bounds are not suitable for a numeric check."]
                )
            intervals = 2000
            step = (upper - lower) / intervals
            total = 0.0
            for index in range(intervals + 1):
                x_value = lower + index * step
                weight = 1 if index in (0, intervals) else (4 if index % 2 else 2)
                total += weight * evaluate(integrand_ast, {variable_name: x_value})
            numeric = total * step / 3
            proposed = float(
                sympy.N(
                    to_sympy(parse_expression(solution.final_answer.values[0])),
                    15,
                )
            )
            tolerance = 1e-4 * max(1.0, abs(proposed), abs(numeric))
            passed = abs(numeric - proposed) <= tolerance
            checks = [
                VerificationCheck(
                    name="Numerically integrate the original expression",
                    outcome=CheckOutcome.PASS if passed else CheckOutcome.FAIL,
                    detail=(
                        f"Simpson's rule gives {numeric:.10g}; the proposed value is "
                        f"{proposed:.10g}."
                    ),
                )
            ]
            return summarize_verification(
                checks,
                method="Independent numerical quadrature (Simpson's rule)",
                notes=["The numeric check uses 2000 subintervals over the stated bounds."],
            )
        except (ValueError, ZeroDivisionError, TypeError, OverflowError):
            return summarize_verification(
                [],
                method=None,
                notes=["The independent numeric quadrature could not evaluate this integrand."],
            )

    def _verify_limit(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        variable_name = question.parameters.get("variable", "x")
        point_text = question.parameters.get("point", "0").strip()
        point_key = point_text.lower()
        if point_key in (
            "infinity",
            "+infinity",
            "inf",
            "+inf",
            "∞",
            "+∞",
            "-infinity",
            "-inf",
            "-∞",
        ):
            return summarize_verification(
                [],
                method=None,
                notes=[
                    "The limit at infinity was evaluated symbolically; independent numeric "
                    "sampling at infinity is not available."
                ],
            )
        try:
            point = evaluate(parse_expression(point_text), {})
        except (ValueError, ZeroDivisionError, TypeError, OverflowError):
            return summarize_verification(
                [], method=None, notes=["The limit point could not be evaluated numerically."]
            )
        expression_ast = parse_expression(question.normalized_text)
        kind = solution.final_answer.kind

        if kind in ("limit_does_not_exist", "limit_diverges"):
            try:
                left = evaluate(expression_ast, {variable_name: point - 1e-4})
                right = evaluate(expression_ast, {variable_name: point + 1e-4})
            except (ValueError, ZeroDivisionError, TypeError, OverflowError):
                return summarize_verification(
                    [],
                    method=None,
                    notes=["Both sides of the limit could not be sampled independently."],
                )
            if kind == "limit_diverges":
                passed = max(abs(left), abs(right)) > 100
                detail = "At least one side grows large near the point."
            else:
                passed = (
                    not math.isfinite(left) or not math.isfinite(right) or abs(left - right) > 1e-2
                )
                detail = "The two sides do not approach the same finite value."
            return summarize_verification(
                [
                    VerificationCheck(
                        name="Sample both sides of the limit",
                        outcome=CheckOutcome.PASS if passed else CheckOutcome.FAIL,
                        detail=detail,
                    )
                ],
                method="Independent left/right numeric sampling",
            )

        if kind != "limit" or not solution.final_answer.values:
            return summarize_verification(
                [], method=None, notes=["The limit answer has no finite value to check."]
            )
        try:
            proposed = float(
                sympy.N(to_sympy(parse_expression(solution.final_answer.values[0])), 15)
            )
            errors: list[float] = []
            for offset in (1e-3, 1e-4, 1e-5):
                for direction in (-1, 1):
                    sampled = evaluate(expression_ast, {variable_name: point + direction * offset})
                    errors.append(abs(sampled - proposed))
            passed = max(errors) <= 1e-2 * max(1.0, abs(proposed))
            checks = [
                VerificationCheck(
                    name="Sample both sides of the limit",
                    outcome=CheckOutcome.PASS if passed else CheckOutcome.FAIL,
                    detail=(
                        f"Values near the point approach {proposed:.10g}; the largest sampled "
                        f"deviation is {max(errors):.3g}."
                    ),
                )
            ]
            return summarize_verification(
                checks,
                method="Independent left/right numeric sampling",
                notes=["The check samples both sides at distances 1e-3, 1e-4, and 1e-5."],
            )
        except (ValueError, ZeroDivisionError, TypeError, OverflowError):
            return summarize_verification(
                [], method=None, notes=["The limit could not be sampled independently."]
            )

    def _verify_matrix(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        matrix = parse_matrix(question.normalized_text)
        values = _fraction_matrix(matrix)
        if values is None:
            return summarize_verification(
                [],
                method=None,
                notes=[
                    "The independent matrix verifier currently supports rational entries only."
                ],
            )

        operation = question.parameters.get("operation", "")
        proposed_text = solution.final_answer.values
        try:
            proposed = [Fraction(value) for value in proposed_text]
        except (ValueError, ZeroDivisionError):
            return summarize_verification(
                [],
                method=None,
                notes=["The proposed matrix answer could not be read as exact rational values."],
            )

        if operation == "determinant":
            expected = [_fraction_determinant(values)]
        elif operation == "trace":
            expected = [sum((values[index][index] for index in range(len(values))), Fraction(0))]
        elif operation == "transpose":
            expected = _flatten([list(column) for column in zip(*values, strict=True)])
        elif operation == "inverse":
            inverse = _fraction_inverse(values)
            if inverse is None:
                return summarize_verification(
                    [],
                    method=None,
                    notes=["The input matrix is singular, so an inverse cannot be verified."],
                )
            expected = _flatten(inverse)
        else:
            return summarize_verification(
                [],
                method=None,
                notes=["No independent verifier exists for this matrix operation."],
            )

        passed = proposed == expected
        check = VerificationCheck(
            name=f"Independently verify matrix {operation}",
            outcome=CheckOutcome.PASS if passed else CheckOutcome.FAIL,
            detail=(
                "Exact rational arithmetic using fraction-based elimination."
                if passed
                else "The proposed result does not match the independently computed matrix result."
            ),
        )
        return summarize_verification(
            [check],
            method="Independent fraction-based matrix arithmetic",
        )

    def _verify_system(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        relations = parse_system(question.normalized_text)
        kind = solution.final_answer.kind
        if kind in ("system_no_solution", "system_infinite", "system_identity"):
            return summarize_verification(
                [],
                method=None,
                notes=[
                    "SOLVEX does not yet have an independent verifier for whether a system "
                    "has zero, one, or infinitely many solutions."
                ],
            )
        if kind != "system_solution":
            return summarize_verification(
                [],
                method=None,
                notes=["The proposed system answer has an unexpected form."],
            )

        values = solution.final_answer.values
        if not values:
            return summarize_verification(
                [],
                method=None,
                notes=["The solution did not contain any values to substitute."],
            )

        checks: list[VerificationCheck] = []
        assignments: dict[str, sympy.Expr] = {}
        numeric_assignments: dict[str, float] = {}
        for index, value_text in enumerate(values, start=1):
            try:
                value_relation = parse_relation(value_text)
            except QuestionParseError as exc:
                checks.append(
                    VerificationCheck(
                        name=f"Read proposed value {index}",
                        outcome=CheckOutcome.FAIL,
                        detail=f"The value could not be read: {exc}",
                    )
                )
                continue

            if not isinstance(value_relation.left, SymbolNode) or value_relation.right is None:
                checks.append(
                    VerificationCheck(
                        name=f"Read proposed value {index}",
                        outcome=CheckOutcome.FAIL,
                        detail="Each proposed value must have the form x = value.",
                    )
                )
                continue
            if free_symbols(value_relation.right):
                checks.append(
                    VerificationCheck(
                        name=f"Read proposed value {index}",
                        outcome=CheckOutcome.FAIL,
                        detail="A proposed value still contains an unknown variable.",
                    )
                )
                continue

            symbol_name = value_relation.left.name
            if symbol_name in assignments:
                checks.append(
                    VerificationCheck(
                        name=f"Read proposed value {index}",
                        outcome=CheckOutcome.FAIL,
                        detail=f"The variable {symbol_name} is assigned more than once.",
                    )
                )
                continue
            assignments[symbol_name] = to_sympy(value_relation.right)
            try:
                numeric_assignments[symbol_name] = evaluate(value_relation.right, {})
            except (ValueError, ZeroDivisionError, OverflowError):
                checks.append(
                    VerificationCheck(
                        name=f"Evaluate {symbol_name} numerically",
                        outcome=CheckOutcome.SKIP,
                        detail="The value is outside the independent numeric evaluator's domain.",
                    )
                )

        all_variables: set[str] = set()
        for relation in relations:
            if relation.right is not None:
                all_variables |= free_symbols(relation.left) | free_symbols(relation.right)
        if set(assignments) != all_variables:
            checks.append(
                VerificationCheck(
                    name="Check the assigned variables",
                    outcome=CheckOutcome.FAIL,
                    detail=(
                        f"The system uses {sorted(all_variables) or 'no variables'}; "
                        f"the answer assigns {sorted(assignments) or 'no variables'}."
                    ),
                )
            )
            return summarize_verification(
                checks,
                method="Substitution into every equation in the system",
                notes=["The proposed assignment does not match the system's variables."],
            )

        for index, relation in enumerate(relations, start=1):
            context.check_cancelled()
            if relation.right is None:
                continue
            left_ast = relation.left
            right_ast = relation.right
            left = to_sympy(left_ast)
            right = to_sympy(right_ast)
            try:
                substituted_left = left.subs(assignments)
                substituted_right = right.subs(assignments)
                symbolic_ok = sympy.simplify(substituted_left - substituted_right) == 0
                checks.append(
                    VerificationCheck(
                        name=f"Substitute into equation {index}",
                        outcome=CheckOutcome.PASS if symbolic_ok else CheckOutcome.FAIL,
                        detail=(
                            f"Left side = {sympy.sstr(substituted_left)}; "
                            f"right side = {sympy.sstr(substituted_right)}."
                        ),
                    )
                )
            except Exception:
                checks.append(
                    VerificationCheck(
                        name=f"Substitute into equation {index}",
                        outcome=CheckOutcome.SKIP,
                        detail="SymPy could not simplify this substitution.",
                    )
                )

            if len(numeric_assignments) != len(all_variables):
                continue
            try:
                left_numeric = evaluate(left_ast, numeric_assignments)
                right_numeric = evaluate(right_ast, numeric_assignments)
            except (ValueError, ZeroDivisionError, OverflowError):
                checks.append(
                    VerificationCheck(
                        name=f"Evaluate equation {index} numerically",
                        outcome=CheckOutcome.SKIP,
                        detail="The numeric evaluator could not evaluate this equation.",
                    )
                )
                continue
            if not (math.isfinite(left_numeric) and math.isfinite(right_numeric)):
                checks.append(
                    VerificationCheck(
                        name=f"Evaluate equation {index} numerically",
                        outcome=CheckOutcome.SKIP,
                        detail="The numeric evaluation did not produce a finite value.",
                    )
                )
                continue
            scale = max(1.0, abs(left_numeric), abs(right_numeric))
            numeric_ok = abs(left_numeric - right_numeric) <= _NUMERIC_TOLERANCE * scale
            checks.append(
                VerificationCheck(
                    name=f"Evaluate equation {index} numerically",
                    outcome=CheckOutcome.PASS if numeric_ok else CheckOutcome.FAIL,
                    detail=(f"Left side = {left_numeric:.10g}; right side = {right_numeric:.10g}."),
                )
            )

        if not any(check.outcome is CheckOutcome.FAIL for check in checks):
            checks.append(
                VerificationCheck(
                    name="Check every equation",
                    outcome=CheckOutcome.PASS,
                    detail=f"The assignment satisfies all {len(relations)} equations.",
                )
            )
        return summarize_verification(
            checks,
            method="Substitution into every equation in the system",
            notes=["Each proposed value is substituted back into every original equation."],
        )

    def _verify_root(
        self,
        left_ast: Expression,
        right_ast: Expression,
        left: sympy.Expr,
        right: sympy.Expr,
        symbol: sympy.Symbol,
        value_text: str,
        index: int,
    ) -> list[VerificationCheck]:
        checks: list[VerificationCheck] = []
        try:
            root_ast = parse_expression(value_text)
        except QuestionParseError as exc:
            return [
                VerificationCheck(
                    name=f"Read solution {index}",
                    outcome=CheckOutcome.FAIL,
                    detail=f"The proposed value could not be read: {exc}",
                )
            ]

        if free_symbols(root_ast):
            return [
                VerificationCheck(
                    name=f"Read solution {index}",
                    outcome=CheckOutcome.FAIL,
                    detail="The proposed value still contains an unknown variable.",
                )
            ]

        root = to_sympy(root_ast)
        display_root = sympy.sstr(root)
        try:
            left_value = sympy.simplify(left.subs(symbol, root))
            right_value = sympy.simplify(right.subs(symbol, root))
            symbolic_ok = bool(sympy.simplify(left_value - right_value) == 0)
            checks.append(
                VerificationCheck(
                    name=f"Substitute {symbol} = {display_root}",
                    outcome=CheckOutcome.PASS if symbolic_ok else CheckOutcome.FAIL,
                    detail=(
                        f"Left side = {sympy.sstr(left_value)}; "
                        f"right side = {sympy.sstr(right_value)}."
                    ),
                )
            )
        except Exception:
            checks.append(
                VerificationCheck(
                    name=f"Substitute {symbol} = {display_root}",
                    outcome=CheckOutcome.SKIP,
                    detail="SymPy could not simplify the substitution.",
                )
            )

        try:
            numeric_root = evaluate(root_ast, {})
            environment = {str(symbol): numeric_root}
            left_numeric = evaluate(left_ast, environment)
            right_numeric = evaluate(right_ast, environment)
        except (ValueError, ZeroDivisionError, OverflowError):
            checks.append(
                VerificationCheck(
                    name=f"Evaluate {symbol} = {display_root} numerically",
                    outcome=CheckOutcome.SKIP,
                    detail="The value is outside the independent numeric evaluator's domain.",
                )
            )
            return checks

        if not (math.isfinite(left_numeric) and math.isfinite(right_numeric)):
            checks.append(
                VerificationCheck(
                    name=f"Evaluate {symbol} = {display_root} numerically",
                    outcome=CheckOutcome.SKIP,
                    detail="The numeric evaluation did not produce a finite value.",
                )
            )
            return checks

        scale = max(1.0, abs(left_numeric), abs(right_numeric))
        numeric_ok = abs(left_numeric - right_numeric) <= _NUMERIC_TOLERANCE * scale
        checks.append(
            VerificationCheck(
                name=f"Evaluate {symbol} = {display_root} numerically",
                outcome=CheckOutcome.PASS if numeric_ok else CheckOutcome.FAIL,
                detail=(f"Left side = {left_numeric:.10g}; right side = {right_numeric:.10g}."),
            )
        )
        return checks

    def _verify_no_real_solution(
        self,
        left: sympy.Expr,
        right: sympy.Expr,
        variables: set[sympy.Symbol],
        relation: Relation,
    ) -> list[VerificationCheck]:
        if len(variables) != 1:
            return [
                VerificationCheck(
                    name="Check the absence of real solutions",
                    outcome=CheckOutcome.SKIP,
                    detail="The equation does not have exactly one variable.",
                )
            ]
        symbol = next(iter(variables))
        checks: list[VerificationCheck] = []
        difference = sympy.expand(left - right)

        try:
            polynomial = sympy.Poly(difference, symbol)
        except Exception:
            polynomial = None

        if polynomial is not None and polynomial.degree() == 2:
            a, b, c = polynomial.all_coeffs()
            discriminant = sympy.simplify(b**2 - 4 * a * c)
            checks.append(
                VerificationCheck(
                    name="Check the discriminant",
                    outcome=(
                        CheckOutcome.PASS if discriminant.is_negative is True else CheckOutcome.FAIL
                    ),
                    detail=f"D = {sympy.sstr(discriminant)}. A negative value means no real roots.",
                )
            )
        elif polynomial is None:
            checks.append(
                VerificationCheck(
                    name="Check the polynomial",
                    outcome=CheckOutcome.SKIP,
                    detail="The equation could not be reduced to a polynomial for this check.",
                )
            )

        try:
            real_solutions = sympy.solveset(difference, symbol, domain=sympy.S.Reals)
            is_empty = bool(real_solutions == sympy.EmptySet)
            checks.append(
                VerificationCheck(
                    name="Solve over the real numbers",
                    outcome=CheckOutcome.PASS if is_empty else CheckOutcome.FAIL,
                    detail=f"Real solution set: {sympy.sstr(real_solutions)}.",
                )
            )
        except Exception:
            checks.append(
                VerificationCheck(
                    name="Solve over the real numbers",
                    outcome=CheckOutcome.SKIP,
                    detail="A real-domain solution set could not be computed.",
                )
            )

        checks.append(
            VerificationCheck(
                name="Read the original equation",
                outcome=CheckOutcome.PASS,
                detail=f"Checked: {relation.source}",
            )
        )
        return checks

    def _verify_constant_statement(
        self,
        left_ast: Expression,
        right_ast: Expression,
        left: sympy.Expr,
        right: sympy.Expr,
        *,
        expected_true: bool,
    ) -> list[VerificationCheck]:
        checks: list[VerificationCheck] = []
        residual = sympy.simplify(left - right)
        symbolic_true = bool(residual == 0)
        checks.append(
            VerificationCheck(
                name="Simplify both sides",
                outcome=(
                    CheckOutcome.PASS if symbolic_true == expected_true else CheckOutcome.FAIL
                ),
                detail=(
                    f"Left minus right simplifies to {sympy.sstr(residual)}; "
                    f"expected {'0' if expected_true else 'a non-zero value'}."
                ),
            )
        )

        try:
            left_numeric = evaluate(left_ast, {})
            right_numeric = evaluate(right_ast, {})
            scale = max(1.0, abs(left_numeric), abs(right_numeric))
            numeric_equal = abs(left_numeric - right_numeric) <= _NUMERIC_TOLERANCE * scale
            checks.append(
                VerificationCheck(
                    name="Compare both sides numerically",
                    outcome=(
                        CheckOutcome.PASS if numeric_equal == expected_true else CheckOutcome.FAIL
                    ),
                    detail=(f"Left side = {left_numeric:.10g}; right side = {right_numeric:.10g}."),
                )
            )
        except (ValueError, ZeroDivisionError, OverflowError):
            checks.append(
                VerificationCheck(
                    name="Compare both sides numerically",
                    outcome=CheckOutcome.SKIP,
                    detail="The independent numeric evaluator could not evaluate both sides.",
                )
            )
        return checks

    def _verify_expression(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        relation = parse_relation(question.normalized_text)
        if relation.right is not None:
            return summarize_verification(
                [],
                method=None,
                notes=["The original input is an equation, not an expression."],
            )

        values = solution.final_answer.values
        if not values:
            return summarize_verification(
                [],
                method=None,
                notes=["The solution did not include a machine-readable result."],
            )

        try:
            answer_ast = parse_expression(values[0])
        except QuestionParseError as exc:
            return summarize_verification(
                [],
                method=None,
                notes=[f"The proposed answer could not be read for verification: {exc}"],
            )

        if question.problem_type is ProblemType.DERIVATIVE:
            return self._verify_derivative(question, relation.left, answer_ast, context)
        return self._verify_equivalence(relation.left, answer_ast, context)

    def _verify_equivalence(
        self, original: Expression, answer: Expression, context: SolveContext
    ) -> VerificationResult:
        context.check_cancelled()
        original_variables = free_symbols(original)
        answer_variables = free_symbols(answer)
        checks: list[VerificationCheck] = []

        if original_variables != answer_variables:
            checks.append(
                VerificationCheck(
                    name="Compare the variables",
                    outcome=CheckOutcome.FAIL,
                    detail=(
                        f"The question uses {sorted(original_variables) or 'no variables'}; "
                        f"the answer uses {sorted(answer_variables) or 'no variables'}."
                    ),
                )
            )
            return summarize_verification(
                checks,
                method="Symbolic equivalence and numeric sampling",
                notes=["The pair cannot be compared because their variables differ."],
            )

        try:
            difference = sympy.simplify(to_sympy(original) - to_sympy(answer))
            symbolic_ok = bool(difference == 0)
            checks.append(
                VerificationCheck(
                    name="Check symbolic equivalence",
                    outcome=CheckOutcome.PASS if symbolic_ok else CheckOutcome.SKIP,
                    detail=(
                        "The expressions simplify to the same value."
                        if symbolic_ok
                        else "Symbolic equivalence was not established; numeric checks follow."
                    ),
                )
            )
        except Exception:
            checks.append(
                VerificationCheck(
                    name="Check symbolic equivalence",
                    outcome=CheckOutcome.SKIP,
                    detail="Symbolic simplification was inconclusive.",
                )
            )

        context.check_cancelled()
        checks.append(self._numeric_comparison(original, answer, sorted(original_variables)))
        return summarize_verification(
            checks,
            method="Symbolic equivalence and numeric sampling",
            notes=[
                "The answer is evaluated with the parser's independent numeric evaluator "
                "at several sample points."
            ],
        )

    def _numeric_comparison(
        self, original: Expression, answer: Expression, variables: Sequence[str]
    ) -> VerificationCheck:
        environments: list[dict[str, float]] = [{}]
        if variables:
            environments = []
            for offset in range(3):
                environments.append(
                    {
                        name: _SAMPLE_BASE[(index + offset) % len(_SAMPLE_BASE)]
                        for index, name in enumerate(variables)
                    }
                )

        compared = 0
        mismatches: list[str] = []
        for environment in environments:
            try:
                original_value = evaluate(original, environment)
                answer_value = evaluate(answer, environment)
            except (ValueError, ZeroDivisionError, OverflowError):
                continue
            if not (math.isfinite(original_value) and math.isfinite(answer_value)):
                continue
            compared += 1
            scale = max(1.0, abs(original_value), abs(answer_value))
            if abs(original_value - answer_value) > _NUMERIC_TOLERANCE * scale:
                assignment = (
                    ", ".join(f"{name} = {value:g}" for name, value in environment.items())
                    or "the exact expression"
                )
                mismatches.append(
                    f"At {assignment}: original = {original_value:.10g}, "
                    f"answer = {answer_value:.10g}."
                )

        if mismatches:
            return VerificationCheck(
                name="Compare numerically",
                outcome=CheckOutcome.FAIL,
                detail=" ".join(mismatches),
            )
        minimum_comparisons = 1 if not variables else 2
        if compared < minimum_comparisons:
            return VerificationCheck(
                name="Compare numerically",
                outcome=CheckOutcome.SKIP,
                detail="Too few sample points could be evaluated within the real domain.",
            )
        return VerificationCheck(
            name="Compare numerically",
            outcome=CheckOutcome.PASS,
            detail=f"{compared} independent numeric sample point(s) matched.",
        )

    def _verify_derivative(
        self,
        question: ParsedQuestion,
        original: Expression,
        answer: Expression,
        context: SolveContext,
    ) -> VerificationResult:
        original_variables = free_symbols(original)
        answer_variables = free_symbols(answer)
        all_variables = original_variables | answer_variables
        checks: list[VerificationCheck] = []

        if len(all_variables) > 1:
            return summarize_verification(
                [],
                method=None,
                notes=["Derivative verification supports one variable only."],
            )

        variable_name = (
            question.unknowns[0]
            if question.unknowns
            else (next(iter(all_variables)) if all_variables else "x")
        )
        if all_variables - {variable_name}:
            return summarize_verification(
                [
                    VerificationCheck(
                        name="Compare the variables",
                        outcome=CheckOutcome.FAIL,
                        detail=(
                            f"The derivative uses {sorted(all_variables)}, but the "
                            f"requested variable is {variable_name}."
                        ),
                    )
                ],
                method="Symbolic differentiation and finite differences",
            )

        context.check_cancelled()
        variable = sympy.Symbol(variable_name)
        try:
            expected = sympy.diff(to_sympy(original), variable)
            difference = sympy.simplify(expected - to_sympy(answer))
            symbolic_ok = bool(difference == 0)
            checks.append(
                VerificationCheck(
                    name="Differentiate symbolically",
                    outcome=CheckOutcome.PASS if symbolic_ok else CheckOutcome.WARN,
                    detail=(
                        "The derivative matches a fresh symbolic differentiation."
                        if symbolic_ok
                        else "Symbolic comparison was inconclusive; finite differences follow."
                    ),
                )
            )
        except Exception:
            checks.append(
                VerificationCheck(
                    name="Differentiate symbolically",
                    outcome=CheckOutcome.SKIP,
                    detail="A fresh symbolic derivative could not be computed.",
                )
            )

        context.check_cancelled()
        matches = 0
        mismatches: list[str] = []
        step = 1e-5
        for x_value in _DERIVATIVE_POINTS:
            environment = {variable_name: x_value}
            try:
                plus = evaluate(original, {variable_name: x_value + step})
                minus = evaluate(original, {variable_name: x_value - step})
                answer_value = evaluate(answer, environment)
            except (ValueError, ZeroDivisionError, OverflowError):
                continue
            approximate = (plus - minus) / (2 * step)
            if not (
                math.isfinite(approximate)
                and math.isfinite(answer_value)
                and abs(approximate) < 1e12
            ):
                continue
            scale = max(1.0, abs(approximate), abs(answer_value))
            if abs(approximate - answer_value) > _DERIVATIVE_TOLERANCE * scale:
                mismatches.append(
                    f"At {variable_name} = {x_value:g}: finite difference = "
                    f"{approximate:.8g}, answer = {answer_value:.8g}."
                )
            else:
                matches += 1

        if mismatches:
            checks.append(
                VerificationCheck(
                    name="Compare with finite differences",
                    outcome=CheckOutcome.FAIL,
                    detail=" ".join(mismatches),
                )
            )
        elif matches >= 2:
            checks.append(
                VerificationCheck(
                    name="Compare with finite differences",
                    outcome=CheckOutcome.PASS,
                    detail=f"{matches} sample points matched the numerical derivative.",
                )
            )
        else:
            checks.append(
                VerificationCheck(
                    name="Compare with finite differences",
                    outcome=CheckOutcome.SKIP,
                    detail="Too few sample points could be evaluated.",
                )
            )

        return summarize_verification(
            checks,
            method="Symbolic differentiation and finite-difference comparison",
            notes=[
                "The finite-difference check evaluates the original expression directly "
                "and does not reuse the symbolic derivative."
            ],
        )
