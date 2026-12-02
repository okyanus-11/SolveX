"""Deterministic mathematics engine built on the restricted parser and SymPy."""

from __future__ import annotations

import logging
import math
from time import perf_counter

import sympy
from sympy.polys.polyerrors import PolynomialError

from solvex.core.capabilities import EngineCapabilities
from solvex.core.exceptions import QuestionParseError, SolveCancelled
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
from solvex.engines.mathematics.expression import to_sympy
from solvex.engines.mathematics.matrix import parse_matrix
from solvex.engines.mathematics.parser import (
    Relation,
    parse_expression,
    parse_relation,
    parse_system,
)

logger = logging.getLogger(__name__)

_MAX_QUADRATIC_DEGREE = 2
_MAX_POLYNOMIAL_DEGREE = 4
_MAX_SYSTEM_VARIABLES = 4
_LINEAR_DEGREE = 1


def _format_expression(expression: sympy.Expr) -> str:
    return sympy.sstr(expression).replace("**", "^")


def _format_matrix(matrix: sympy.MatrixBase) -> str:
    rows = [
        ", ".join(_format_expression(value) for value in matrix.row(i)) for i in range(matrix.rows)
    ]
    return "[" + "; ".join(f"[{row}]" for row in rows) + "]"


def _decimal_note(expression: sympy.Expr) -> str | None:
    if expression.is_number is not True or expression.is_real is not True:
        return None
    try:
        value = float(expression.evalf(12))
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(value) or value.is_integer():
        return None
    return f"{value:.10g}"


class MathematicsEngine(SolverEngine):
    """Exact arithmetic, algebra, equations, and differentiation."""

    engine_id = "mathematics.core"

    def __init__(self) -> None:
        self._capabilities = EngineCapabilities(
            engine_id=self.engine_id,
            display_name="Mathematics",
            subjects=[Subject.MATHEMATICS],
            problem_types=[
                ProblemType.EXPRESSION,
                ProblemType.EQUATION,
                ProblemType.SYSTEM,
                ProblemType.DERIVATIVE,
                ProblemType.INTEGRAL,
                ProblemType.LIMIT,
                ProblemType.MATRIX,
            ],
            offline=True,
            requires_ai=False,
            languages=["en"],
            limitations=[
                "Single-variable polynomial equations up to degree four.",
                "Only real roots of polynomial equations are reported.",
                "Linear systems of up to four equations and four unknowns.",
                "Indefinite and definite integration over one variable, with finite bounds.",
                "Two-sided limits at finite points and symbolic limits at infinity.",
                "Numeric matrix operations are limited to matrices up to five rows and columns.",
                "Complex expressions and limits at infinity lack independent verification.",
                "Matrix verification currently supports rational entries only.",
                "The supported function list is limited to common elementary functions.",
            ],
        )

    @property
    def capabilities(self) -> EngineCapabilities:
        return self._capabilities

    def validate(self, question: ParsedQuestion) -> list[str]:
        errors: list[str] = []
        if question.subject is not Subject.MATHEMATICS:
            errors.append("The mathematics engine only handles mathematics questions.")
        if question.problem_type not in self._capabilities.problem_types:
            errors.append("This problem type is not supported by the mathematics engine.")
        if not question.normalized_text.strip():
            errors.append("The question does not contain a mathematical expression.")
        return errors

    def solve(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        started = perf_counter()
        context.check_cancelled()

        try:
            if question.problem_type is ProblemType.DERIVATIVE:
                result = self._solve_derivative(question, context)
            elif question.problem_type is ProblemType.INTEGRAL:
                result = self._solve_integral(question, context)
            elif question.problem_type is ProblemType.LIMIT:
                result = self._solve_limit(question, context)
            elif question.problem_type is ProblemType.MATRIX:
                result = self._solve_matrix(question, context)
            elif question.problem_type is ProblemType.SYSTEM:
                result = self._solve_system(question, context)
            elif question.problem_type is ProblemType.EQUATION:
                result = self._solve_equation(question, context)
            elif question.problem_type is ProblemType.EXPRESSION:
                result = self._solve_expression(question, context)
            else:
                result = unsupported_result(
                    question,
                    self.engine_id,
                    "SOLVEX could not identify what kind of mathematics question this is.",
                )
        except SolveCancelled:
            raise
        except QuestionParseError as exc:
            result = failed_result(
                question,
                self.engine_id,
                str(exc),
            )
        except ZeroDivisionError:
            result = failed_result(
                question,
                self.engine_id,
                "SOLVEX cannot divide by zero. Check the denominator in the question.",
            )
        except (ValueError, OverflowError) as exc:
            result = failed_result(
                question,
                self.engine_id,
                f"This calculation could not be completed safely: {exc}",
            )
        except Exception:
            logger.exception("The mathematics engine failed unexpectedly")
            result = failed_result(
                question,
                self.engine_id,
                "Something went wrong while solving this question. "
                "Try a simpler form or check the expression.",
            )

        result.processing_time = perf_counter() - started
        return result

    def _solve_expression(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        relation = parse_relation(question.normalized_text)
        if relation.right is not None:
            return self._solve_equation(question, context)

        context.check_cancelled()
        expression = to_sympy(relation.left)
        variables = expression.free_symbols

        if variables:
            simplified = sympy.simplify(expression)
            context.check_cancelled()
            display = _format_expression(simplified)
            steps = [
                ExplanationStep(
                    title="Read the expression",
                    detail="Simplify the expression using exact symbolic algebra.",
                    expression=relation.source,
                ),
                ExplanationStep(
                    title="Simplify",
                    detail="Collect like terms and reduce the expression.",
                    expression=display,
                ),
            ]
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(
                    display=display, values=[sympy.sstr(simplified)], kind="expression"
                ),
                steps=steps,
                method="Algebraic simplification using exact symbolic arithmetic",
                confidence=0.98,
            )

        value = sympy.simplify(expression)
        context.check_cancelled()

        if value.has(sympy.zoo):
            return failed_result(
                question,
                self.engine_id,
                "SOLVEX cannot divide by zero. Check the denominator in the question.",
            )
        if value.has(sympy.nan):
            return failed_result(
                question,
                self.engine_id,
                "This expression is undefined for the supplied values.",
            )
        if value.has(sympy.oo, -sympy.oo):
            return failed_result(
                question,
                self.engine_id,
                "This expression does not have a finite value.",
            )
        display = _format_expression(value)
        approximation = _decimal_note(value)
        detail = "Evaluate the expression using exact arithmetic."
        if approximation:
            detail += f" Its decimal approximation is approximately {approximation}."

        steps = [
            ExplanationStep(
                title="Read the expression",
                detail="Evaluate the expression using the standard order of operations.",
                expression=relation.source,
            ),
            ExplanationStep(
                title="Calculate the exact value",
                detail=detail,
                expression=display,
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(display=display, values=[sympy.sstr(value)], kind="number"),
            steps=steps,
            method="Exact symbolic arithmetic (real and complex numbers)",
            confidence=0.99,
        )

    def _solve_equation(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        relation = parse_relation(question.normalized_text)
        if relation.right is None:
            return failed_result(
                question,
                self.engine_id,
                "This is an expression, not an equation. Add an equals sign and a "
                "right-hand side to solve an equation.",
            )

        context.check_cancelled()
        left = to_sympy(relation.left)
        right = to_sympy(relation.right)
        difference = sympy.expand(left - right)
        variables = sorted(left.free_symbols | right.free_symbols, key=str)

        if len(variables) > 1:
            return unsupported_result(
                question,
                self.engine_id,
                "Equations with more than one unknown are not supported yet. "
                "SOLVEX currently solves single-variable equations.",
            )

        if not variables:
            return self._solve_constant_equation(question, relation, left, right)

        variable = variables[0]
        try:
            polynomial = sympy.Poly(difference, variable)
        except PolynomialError:
            return unsupported_result(
                question,
                self.engine_id,
                "This is not a polynomial equation. Non-polynomial equations are not "
                "supported yet.",
            )

        if sympy.simplify(difference) == 0:
            return self._constant_truth_result(question, relation, is_true=True)
        if polynomial.degree() == 0:
            return self._constant_truth_result(question, relation, is_true=False)

        degree = int(polynomial.degree())
        if degree == _LINEAR_DEGREE:
            return self._solve_linear(question, relation, polynomial, variable)
        if degree == _MAX_QUADRATIC_DEGREE:
            return self._solve_quadratic(question, relation, polynomial, variable)
        if degree <= _MAX_POLYNOMIAL_DEGREE:
            return self._solve_polynomial(question, relation, polynomial, variable)

        return unsupported_result(
            question,
            self.engine_id,
            "Polynomial equations above degree four are not supported yet.",
        )

    def _solve_constant_equation(
        self,
        question: ParsedQuestion,
        relation: Relation,
        left: sympy.Expr,
        right: sympy.Expr,
    ) -> SolutionResult:
        is_true = sympy.simplify(left - right) == 0
        return self._constant_truth_result(question, relation, is_true=bool(is_true))

    def _constant_truth_result(
        self, question: ParsedQuestion, relation: Relation, *, is_true: bool
    ) -> SolutionResult:
        display = (
            "The equation is true." if is_true else "The equation is false; there is no solution."
        )
        steps = [
            ExplanationStep(
                title="Read the equation",
                expression=relation.source,
            ),
            ExplanationStep(
                title="Evaluate both sides",
                detail="Simplify each side and compare the results.",
                expression=display,
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=display,
                values=[],
                kind="identity" if is_true else "contradiction",
            ),
            steps=steps,
            method="Comparing both sides of a statement with no unknown",
            warnings=["There is no variable to solve for in this equation."],
            confidence=0.99,
        )

    def _solve_linear(
        self,
        question: ParsedQuestion,
        relation: Relation,
        polynomial: sympy.Poly,
        variable: sympy.Symbol,
    ) -> SolutionResult:
        coefficient, constant = polynomial.all_coeffs()
        root = sympy.simplify(-constant / coefficient)
        variable_name = str(variable)
        steps = [
            ExplanationStep(
                title="Recognise the equation",
                detail=f"This is a linear equation in {variable_name}.",
                expression=relation.source,
            ),
            ExplanationStep(
                title="Rearrange into standard form",
                detail="Move every term to the left-hand side.",
                expression=f"{_format_expression(polynomial.as_expr())} = 0",
            ),
            ExplanationStep(
                title="Identify the coefficients",
                detail=f"Compare with a·{variable_name} + b = 0.",
                expression=(
                    f"a = {_format_expression(coefficient)}, b = {_format_expression(constant)}"
                ),
            ),
            ExplanationStep(
                title=f"Isolate {variable_name}",
                detail="Subtract the constant and divide both sides by the coefficient.",
                expression=f"{variable_name} = {_format_expression(root)}",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=f"{variable_name} = {_format_expression(root)}",
                values=[sympy.sstr(root)],
                kind="equation_solution",
            ),
            steps=steps,
            method="Isolating the variable in a linear equation",
            assumptions=[f"{variable_name} is treated as a real variable."],
            confidence=0.99,
        )

    def _solve_quadratic(
        self,
        question: ParsedQuestion,
        relation: Relation,
        polynomial: sympy.Poly,
        variable: sympy.Symbol,
    ) -> SolutionResult:
        a, b, c = polynomial.all_coeffs()
        variable_name = str(variable)
        discriminant = sympy.simplify(b**2 - 4 * a * c)
        difference = polynomial.as_expr()

        steps = [
            ExplanationStep(
                title="Recognise the equation",
                detail=f"This is a quadratic equation in {variable_name}.",
                expression=relation.source,
            ),
            ExplanationStep(
                title="Identify the coefficients",
                detail=(f"Compare with a·{variable_name}² + b·{variable_name} + c = 0."),
                expression=(
                    f"a = {_format_expression(a)}, "
                    f"b = {_format_expression(b)}, "
                    f"c = {_format_expression(c)}"
                ),
            ),
            ExplanationStep(
                title="Calculate the discriminant",
                detail="The discriminant shows how many real solutions exist.",
                expression=(f"D = b² - 4ac = {_format_expression(discriminant)}"),
            ),
        ]

        if discriminant.is_negative is True:
            steps.append(
                ExplanationStep(
                    title="Interpret the discriminant",
                    detail=("The discriminant is negative, so the equation has no real solutions."),
                    expression="D < 0",
                )
            )
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(
                    display="No real solutions",
                    values=[],
                    kind="no_real_solution",
                ),
                steps=steps,
                method="Using the discriminant of a quadratic equation",
                assumptions=[f"{variable_name} is treated as a real variable."],
                warnings=["Complex solutions are not reported in this build."],
                confidence=0.98,
            )

        if discriminant.is_zero is True:
            root = sympy.simplify(-b / (2 * a))
            roots = [root]
        else:
            square_root = sympy.sqrt(discriminant)
            roots = [
                sympy.simplify((-b - square_root) / (2 * a)),
                sympy.simplify((-b + square_root) / (2 * a)),
            ]

        roots = sorted(set(roots), key=sympy.default_sort_key)
        roots_are_rational = all(bool(root.is_rational) for root in roots)

        if roots_are_rational:
            factored = sympy.factor(difference)
            steps.append(
                ExplanationStep(
                    title="Factorise the quadratic",
                    detail=(
                        "The roots are rational, so the quadratic can be written as a "
                        "product of linear factors."
                    ),
                    expression=f"{_format_expression(factored)} = 0",
                )
            )
        else:
            steps.append(
                ExplanationStep(
                    title="Apply the quadratic formula",
                    detail=(
                        f"Substitute the coefficients into {variable_name} = (-b ± sqrt(D)) / (2a)."
                    ),
                    expression=(
                        f"{variable_name} = "
                        f"({_format_expression(-b)} ± sqrt("
                        f"{_format_expression(discriminant)})) / "
                        f"{_format_expression(2 * a)}"
                    ),
                )
            )

        if len(roots) == 1:
            answer_display = f"{variable_name} = {_format_expression(roots[0])}"
            final_detail = "There is one repeated real solution."
        else:
            answer_display = " or ".join(
                f"{variable_name} = {_format_expression(root)}" for root in roots
            )
            final_detail = "Both values satisfy the original equation."
        steps.append(
            ExplanationStep(
                title="State the solutions",
                detail=final_detail,
                expression=answer_display,
            )
        )

        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=answer_display,
                values=[sympy.sstr(root) for root in roots],
                kind="equation_solution",
            ),
            steps=steps,
            method="Factoring or using the quadratic formula",
            assumptions=[f"{variable_name} is treated as a real variable."],
            confidence=0.98,
        )

    def _solve_polynomial(
        self,
        question: ParsedQuestion,
        relation: Relation,
        polynomial: sympy.Poly,
        variable: sympy.Symbol,
    ) -> SolutionResult:
        degree = int(polynomial.degree())
        variable_name = str(variable)
        difference = polynomial.as_expr()

        try:
            root_map = sympy.roots(polynomial)
        except Exception:
            root_map = {}
        if not root_map:
            return unsupported_result(
                question,
                self.engine_id,
                "SOLVEX could not find exact roots for this polynomial. "
                "It currently supports degree-three and degree-four polynomials whose "
                "roots can be expressed exactly.",
            )

        real_roots: list[sympy.Expr] = []
        complex_count = 0
        for root, multiplicity in root_map.items():
            if root.is_real is True:
                if not any(sympy.simplify(root - existing) == 0 for existing in real_roots):
                    real_roots.append(root)
            elif root.is_real is False:
                complex_count += int(multiplicity)
            else:
                return unsupported_result(
                    question,
                    self.engine_id,
                    "This polynomial has roots whose real or complex nature could not be "
                    "established safely.",
                )

        real_roots = sorted(real_roots, key=sympy.default_sort_key)
        factorized = sympy.factor(difference)
        steps = [
            ExplanationStep(
                title="Recognise the equation",
                detail=f"This is a degree-{degree} polynomial equation in {variable_name}.",
                expression=relation.source,
            )
        ]
        if factorized != difference:
            steps.append(
                ExplanationStep(
                    title="Factorise the polynomial",
                    detail="Write the polynomial as a product of lower-degree factors.",
                    expression=f"{_format_expression(factorized)} = 0",
                )
            )
        else:
            steps.append(
                ExplanationStep(
                    title="Find exact roots",
                    detail="Solve the polynomial exactly and keep the real roots.",
                    expression=f"{_format_expression(difference)} = 0",
                )
            )

        warnings: list[str] = []
        if complex_count:
            warnings.append(
                "Complex roots are not reported in this build; only real roots are shown."
            )

        if not real_roots:
            steps.append(
                ExplanationStep(
                    title="State the result",
                    detail="Every exact root of this polynomial is non-real.",
                    expression="No real solutions",
                )
            )
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(
                    display="No real solutions",
                    values=[],
                    kind="no_real_solution",
                ),
                steps=steps,
                method=f"Exact root finding for a degree-{degree} polynomial",
                assumptions=[f"{variable_name} is treated as a real variable."],
                warnings=warnings,
                confidence=0.96,
            )

        answer_display = " or ".join(
            f"{variable_name} = {_format_expression(root)}" for root in real_roots
        )
        steps.append(
            ExplanationStep(
                title="State the real solutions",
                detail="Every value shown satisfies the original polynomial equation.",
                expression=answer_display,
            )
        )
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=answer_display,
                values=[sympy.sstr(root) for root in real_roots],
                kind="equation_solution",
            ),
            steps=steps,
            method=f"Exact root finding for a degree-{degree} polynomial",
            assumptions=[f"{variable_name} is treated as a real variable."],
            warnings=warnings,
            confidence=0.96,
        )

    def _solve_matrix(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        operation = question.parameters.get("operation", "")
        matrix = parse_matrix(question.normalized_text)
        context.check_cancelled()

        if operation in ("determinant", "trace", "inverse") and not matrix.is_square:
            return failed_result(
                question,
                self.engine_id,
                f"The {operation} requires a square matrix.",
            )
        if operation == "determinant":
            result = sympy.simplify(matrix.det())
            display = _format_expression(result)
            kind = "matrix_scalar"
            method = "Exact determinant calculation"
        elif operation == "trace":
            result = sympy.simplify(matrix.trace())
            display = _format_expression(result)
            kind = "matrix_scalar"
            method = "Exact trace calculation"
        elif operation == "inverse":
            if sympy.simplify(matrix.det()) == 0:
                return failed_result(
                    question,
                    self.engine_id,
                    "This matrix is singular, so it does not have an inverse.",
                )
            result = matrix.inv().applyfunc(sympy.simplify)
            display = _format_matrix(result)
            kind = "matrix"
            method = "Exact matrix inversion"
        elif operation == "transpose":
            result = matrix.T
            display = _format_matrix(result)
            kind = "matrix"
            method = "Matrix transposition"
        else:
            return unsupported_result(
                question,
                self.engine_id,
                "Supported matrix operations are determinant, trace, inverse, and transpose.",
            )

        context.check_cancelled()
        steps = [
            ExplanationStep(
                title="Read the matrix",
                detail=f"Input matrix with {matrix.rows} rows and {matrix.cols} columns.",
                expression=_format_matrix(matrix),
            ),
            ExplanationStep(
                title=f"Calculate the {operation}",
                detail=method + ".",
                expression=display,
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=display,
                values=(
                    [sympy.sstr(value) for value in result]
                    if isinstance(result, sympy.MatrixBase)
                    else [sympy.sstr(result)]
                ),
                kind=kind,
            ),
            steps=steps,
            method=method,
            confidence=0.98,
        )

    def _solve_system(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        context.check_cancelled()
        relations = parse_system(question.normalized_text)
        equations: list[sympy.Expr] = []
        symbols: set[sympy.Symbol] = set()
        for relation in relations:
            if relation.right is None:
                continue
            equation = to_sympy(relation.left) - to_sympy(relation.right)
            equations.append(equation)
            symbols |= equation.free_symbols

        if len(relations) > _MAX_SYSTEM_VARIABLES:
            return unsupported_result(
                question,
                self.engine_id,
                "Systems with more than four equations are not supported yet.",
            )
        sorted_symbols = sorted(symbols, key=str)
        if len(sorted_symbols) > _MAX_SYSTEM_VARIABLES:
            return unsupported_result(
                question,
                self.engine_id,
                "Systems with more than four unknowns are not supported yet.",
            )

        if not sorted_symbols:
            true_system = all(sympy.simplify(equation) == 0 for equation in equations)
            display = (
                "The system is true for all values."
                if true_system
                else "No solution; the equations contradict each other."
            )
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(
                    display=display,
                    values=[],
                    kind="system_identity" if true_system else "system_no_solution",
                ),
                steps=[
                    ExplanationStep(
                        title="Read the system",
                        expression="\n".join(relation.source for relation in relations),
                    ),
                    ExplanationStep(
                        title="Evaluate the constants",
                        detail="There are no unknowns, so compare the two sides directly.",
                        expression=display,
                    ),
                ],
                method="Comparing a constant linear system",
                warnings=["There are no variables to solve for in this system."],
                confidence=0.98,
            )

        try:
            polynomials = [sympy.Poly(equation, *sorted_symbols) for equation in equations]
        except PolynomialError:
            return unsupported_result(
                question,
                self.engine_id,
                "Only linear systems are supported. This system contains a non-polynomial "
                "relationship.",
            )
        if any(polynomial.total_degree() > 1 for polynomial in polynomials):
            return unsupported_result(
                question,
                self.engine_id,
                "Only linear systems are supported. A product or power of unknowns makes "
                "this system nonlinear.",
            )

        context.check_cancelled()
        try:
            solution_set = sympy.linsolve(equations, sorted_symbols)
        except Exception:
            return unsupported_result(
                question,
                self.engine_id,
                "SOLVEX could not solve this system safely. Check the equations and try again.",
            )

        symbol_names = [str(symbol) for symbol in sorted_symbols]
        variable_names = ", ".join(symbol_names)
        base_steps = [
            ExplanationStep(
                title="Write the system",
                detail=f"Solve for {variable_names} simultaneously.",
                expression="\n".join(relation.source for relation in relations),
            ),
            ExplanationStep(
                title="Check that the system is linear",
                detail="Every unknown appears only to the first power and is not multiplied "
                "by another unknown.",
                expression=variable_names,
            ),
        ]

        if solution_set is sympy.EmptySet:
            display = "No solution; the equations are inconsistent."
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(display=display, values=[], kind="system_no_solution"),
                steps=[
                    *base_steps,
                    ExplanationStep(
                        title="State the result",
                        detail="The elimination process produces a contradiction.",
                        expression=display,
                    ),
                ],
                method="Solving a linear system by Gaussian elimination",
                assumptions=[f"{name} is treated as a real variable." for name in symbol_names],
                confidence=0.95,
            )

        if not isinstance(solution_set, sympy.FiniteSet) or len(solution_set) != 1:
            return unsupported_result(
                question,
                self.engine_id,
                "The system does not have exactly one solution that SOLVEX can express.",
            )

        values = next(iter(solution_set))
        if any(getattr(value, "free_symbols", set()) for value in values):
            display = "Infinitely many solutions; the equations are dependent."
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(display=display, values=[], kind="system_infinite"),
                steps=[
                    *base_steps,
                    ExplanationStep(
                        title="State the result",
                        detail="At least one unknown remains free, so the system does not have a "
                        "single numeric solution.",
                        expression=display,
                    ),
                ],
                method="Solving a linear system by Gaussian elimination",
                assumptions=[f"{name} is treated as a real variable." for name in symbol_names],
                warnings=["Parameterized solution families are not displayed yet."],
                confidence=0.94,
            )

        assignments = list(zip(sorted_symbols, values, strict=True))
        display = ", ".join(
            f"{symbol} = {_format_expression(value)}" for symbol, value in assignments
        )
        steps = [
            *base_steps,
            ExplanationStep(
                title="Eliminate and back-substitute",
                detail="Use Gaussian elimination to reduce the system, then substitute back "
                "to recover each unknown.",
                expression=display,
            ),
            ExplanationStep(
                title="State the solution",
                detail="The values satisfy every equation in the system.",
                expression=display,
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=display,
                values=[f"{symbol} = {_format_expression(value)}" for symbol, value in assignments],
                kind="system_solution",
            ),
            steps=steps,
            method="Solving a linear system by Gaussian elimination",
            assumptions=[f"{name} is treated as a real variable." for name in symbol_names],
            confidence=0.97,
        )

    def _solve_integral(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        relation = parse_relation(question.normalized_text)
        if relation.right is not None:
            return unsupported_result(
                question,
                self.engine_id,
                "Integration expects an expression, not an equation.",
            )

        context.check_cancelled()
        expression = to_sympy(relation.left)
        variable_name = question.parameters.get("variable", "x")
        variable = sympy.Symbol(variable_name)
        variables = expression.free_symbols
        if variables - {variable}:
            return unsupported_result(
                question,
                self.engine_id,
                "Integration with more than one variable is not supported yet.",
            )

        lower_text = question.parameters.get("lower")
        upper_text = question.parameters.get("upper")
        if lower_text is not None and upper_text is not None:
            try:
                lower = to_sympy(parse_expression(lower_text))
                upper = to_sympy(parse_expression(upper_text))
            except QuestionParseError as exc:
                return failed_result(question, self.engine_id, str(exc))
            if lower.free_symbols or upper.free_symbols:
                return unsupported_result(
                    question,
                    self.engine_id,
                    "Definite-integration bounds must be numeric or symbolic constants, "
                    "not unknown variables.",
                )
            context.check_cancelled()
            try:
                value = sympy.integrate(expression, (variable, lower, upper))
            except Exception:
                return unsupported_result(
                    question,
                    self.engine_id,
                    "SOLVEX could not evaluate this definite integral safely.",
                )
            if value.has(sympy.Integral):
                return unsupported_result(
                    question,
                    self.engine_id,
                    "This integral does not have an elementary closed form that SOLVEX can "
                    "evaluate yet.",
                )
            value = sympy.simplify(value)
            context.check_cancelled()
            if value.has(sympy.zoo, sympy.nan, sympy.oo, -sympy.oo):
                return failed_result(
                    question,
                    self.engine_id,
                    "This definite integral is divergent or undefined on the given interval.",
                )
            if value.is_real is False:
                return unsupported_result(
                    question,
                    self.engine_id,
                    "The integral is not real. Complex-number results are not supported yet.",
                )
            display = _format_expression(value)
            approximation = _decimal_note(value)
            steps = [
                ExplanationStep(
                    title="Read the definite integral",
                    detail=f"Integrate with respect to {variable_name} from the lower to the "
                    "upper bound.",
                    expression=(
                        f"∫_{{{_format_expression(lower)}}}^{{{_format_expression(upper)}}} "
                        f"{_format_expression(expression)} d{variable_name}"
                    ),
                ),
                ExplanationStep(
                    title="Find an antiderivative",
                    detail="Apply the standard integration rules.",
                    expression=(
                        f"∫ {_format_expression(expression)} d{variable_name} = "
                        f"{_format_expression(sympy.integrate(expression, variable))}"
                    ),
                ),
                ExplanationStep(
                    title="Evaluate at the bounds",
                    detail="Subtract the antiderivative at the lower bound from its value at "
                    "the upper bound.",
                    expression=display,
                ),
            ]
            if approximation:
                steps[-1].detail += f" Its decimal approximation is approximately {approximation}."
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(
                    display=display,
                    values=[sympy.sstr(value)],
                    kind="definite_integral",
                ),
                steps=steps,
                method="Symbolic antidifferentiation and evaluation at the bounds",
                confidence=0.97,
            )

        context.check_cancelled()
        try:
            antiderivative = sympy.integrate(expression, variable)
        except Exception:
            return unsupported_result(
                question,
                self.engine_id,
                "SOLVEX could not find an antiderivative for this expression.",
            )
        if antiderivative.has(sympy.Integral):
            return unsupported_result(
                question,
                self.engine_id,
                "This integral does not have an elementary closed form that SOLVEX can "
                "evaluate yet.",
            )
        simplified = sympy.simplify(antiderivative)
        context.check_cancelled()
        display = f"{_format_expression(simplified)} + C"
        steps = [
            ExplanationStep(
                title="Read the indefinite integral",
                detail=f"Integrate with respect to {variable_name}.",
                expression=f"∫ {_format_expression(expression)} d{variable_name}",
            ),
            ExplanationStep(
                title="Find the antiderivative",
                detail="Apply the standard integration rules and include the arbitrary constant.",
                expression=display,
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=display,
                values=[_format_expression(simplified)],
                kind="indefinite_integral",
            ),
            steps=steps,
            method="Symbolic antidifferentiation",
            assumptions=[f"{variable_name} is treated as a real variable."],
            warnings=["The constant of integration C is arbitrary."],
            confidence=0.96,
        )

    def _solve_limit(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        relation = parse_relation(question.normalized_text)
        if relation.right is not None:
            return unsupported_result(
                question,
                self.engine_id,
                "A limit expects an expression, not an equation.",
            )
        expression = to_sympy(relation.left)
        variable_name = question.parameters.get("variable", "x")
        variable = sympy.Symbol(variable_name)
        if expression.free_symbols - {variable}:
            return unsupported_result(
                question,
                self.engine_id,
                "Limits with more than one variable are not supported yet.",
            )
        point_text = question.parameters.get("point", "0").strip()
        point_key = point_text.lower()
        if point_key in ("infinity", "+infinity", "inf", "+inf", "∞", "+∞"):
            point = sympy.oo
        elif point_key in ("-infinity", "-inf", "-∞"):
            point = -sympy.oo
        else:
            try:
                point = to_sympy(parse_expression(point_text))
            except QuestionParseError as exc:
                return failed_result(question, self.engine_id, str(exc))
        if point.free_symbols:
            return unsupported_result(
                question,
                self.engine_id,
                "The limit point must be a numeric or symbolic constant.",
            )
        at_infinity = point in (sympy.oo, -sympy.oo)

        context.check_cancelled()
        try:
            if at_infinity:
                right = sympy.limit(expression, variable, point)
                left = right
            else:
                right = sympy.limit(expression, variable, point, dir="+")
                left = sympy.limit(expression, variable, point, dir="-")
        except Exception:
            return unsupported_result(
                question,
                self.engine_id,
                "SOLVEX could not evaluate this limit safely.",
            )
        context.check_cancelled()

        if (
            right.has(sympy.AccumBounds)
            or left.has(sympy.AccumBounds)
            or (not at_infinity and right != left)
        ):
            display = "The two-sided limit does not exist."
            steps = [
                ExplanationStep(
                    title="Read the limit",
                    expression=f"lim_{{{variable_name}→{_format_expression(point)}}} "
                    f"{_format_expression(expression)}",
                ),
                ExplanationStep(
                    title="Compare both directions",
                    detail="The left-hand and right-hand limits are not the same finite value.",
                    expression=display,
                ),
            ]
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(display=display, values=[], kind="limit_does_not_exist"),
                steps=steps,
                method="Two-sided limit comparison",
                confidence=0.94,
            )
        if right in (sympy.oo, -sympy.oo):
            direction = "+∞" if right is sympy.oo else "-∞"
            display = f"The limit diverges to {direction}."
            return build_solution(
                question,
                self.engine_id,
                status=SolutionStatus.SUCCESS,
                answer=FinalAnswer(display=display, values=[], kind="limit_diverges"),
                steps=[
                    ExplanationStep(
                        title="Read the limit",
                        expression=f"lim_{{{variable_name}→{_format_expression(point)}}} "
                        f"{_format_expression(expression)}",
                    ),
                    ExplanationStep(
                        title="Evaluate the limit",
                        detail="The expression grows without a finite bound near the point.",
                        expression=display,
                    ),
                ],
                method="Two-sided symbolic limit evaluation",
                confidence=0.94,
            )
        if right.has(sympy.zoo, sympy.nan):
            return failed_result(
                question,
                self.engine_id,
                "This limit is undefined or cannot be evaluated safely.",
            )

        value = sympy.simplify(right)
        display = _format_expression(value)
        steps = [
            ExplanationStep(
                title="Read the limit",
                expression=f"lim_{{{variable_name}→{_format_expression(point)}}} "
                f"{_format_expression(expression)}",
            ),
            ExplanationStep(
                title="Evaluate both directions",
                detail=(
                    "The expression approaches this value as the variable tends to infinity."
                    if at_infinity
                    else "The same finite value is approached from the left and the right."
                ),
                expression=f"lim = {display}",
            ),
        ]
        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=display,
                values=[_format_expression(value)],
                kind="limit",
            ),
            steps=steps,
            method="Two-sided symbolic limit evaluation",
            confidence=0.96,
        )

    def _solve_derivative(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        relation = parse_relation(question.normalized_text)
        if relation.right is not None:
            return unsupported_result(
                question,
                self.engine_id,
                "Differentiation expects an expression, not an equation.",
            )

        context.check_cancelled()
        expression = to_sympy(relation.left)
        variables = sorted(expression.free_symbols, key=str)
        variable_name = question.unknowns[0] if question.unknowns else "x"

        if len(variables) > 1:
            return unsupported_result(
                question,
                self.engine_id,
                "Differentiation with more than one variable is not supported yet.",
            )
        if variables and str(variables[0]) != variable_name:
            return unsupported_result(
                question,
                self.engine_id,
                f"The expression uses {variables[0]} but the requested variable is "
                f"{variable_name}.",
            )

        variable = sympy.Symbol(variable_name)
        derivative = sympy.diff(expression, variable)
        simplified = sympy.simplify(derivative)
        context.check_cancelled()

        steps = [
            ExplanationStep(
                title="Identify the expression",
                detail=f"Differentiate with respect to {variable_name}.",
                expression=relation.source,
            ),
            ExplanationStep(
                title="Differentiate",
                detail="Apply the standard differentiation rules term by term.",
                expression=(f"d/d{variable_name} = {_format_expression(simplified)}"),
            ),
        ]
        if simplified != derivative:
            steps.append(
                ExplanationStep(
                    title="Simplify",
                    detail="Collect terms to produce the final derivative.",
                    expression=_format_expression(simplified),
                )
            )

        return build_solution(
            question,
            self.engine_id,
            status=SolutionStatus.SUCCESS,
            answer=FinalAnswer(
                display=_format_expression(simplified),
                values=[sympy.sstr(simplified)],
                kind="expression",
            ),
            steps=steps,
            method="Symbolic differentiation",
            confidence=0.98,
        )
