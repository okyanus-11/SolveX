from __future__ import annotations

import pytest
import sympy

from solvex.core.exceptions import QuestionParseError
from solvex.engines.mathematics.expression import evaluate, to_sympy
from solvex.engines.mathematics.parser import parse_expression, parse_relation


def test_arithmetic_precedence() -> None:
    assert evaluate(parse_expression("2 + 3 * 4"), {}) == 14
    assert evaluate(parse_expression("(2 + 3) * 4"), {}) == 20


def test_exact_fraction_arithmetic() -> None:
    expression = to_sympy(parse_expression("2/3 + 5/6"))
    assert sympy.sstr(expression) == "3/2"


def test_implicit_multiplication() -> None:
    assert evaluate(parse_expression("2x"), {"x": 3}) == 6
    assert evaluate(parse_expression("x(y + 1)"), {"x": 2, "y": 4}) == 10
    assert evaluate(parse_expression("(x + 1)(x - 1)"), {"x": 3}) == 8


def test_power_is_right_associative() -> None:
    assert evaluate(parse_expression("2^3^2"), {}) == 512
    assert evaluate(parse_expression("-2^2"), {}) == -4


def test_unicode_superscripts_and_operators() -> None:
    relation = parse_relation("x² − 5x + 6 = 0")
    assert evaluate(relation.left, {"x": 2}) == 0
    assert evaluate(relation.left, {"x": 3}) == 0
    assert evaluate(parse_expression("2 × 3 ÷ 2"), {}) == 3


def test_functions_and_constant() -> None:
    assert evaluate(parse_expression("sqrt(9)"), {}) == 3
    assert evaluate(parse_expression("sin(pi/2)"), {}) == pytest.approx(1)
    assert evaluate(parse_expression("abs(-4)"), {}) == 4


def test_equation_split() -> None:
    relation = parse_relation("3x - 7 = 11")
    assert relation.is_equation
    assert relation.right is not None
    assert evaluate(relation.left, {"x": 6}) == evaluate(relation.right, {})


@pytest.mark.parametrize(
    "expression",
    [
        "foo + 1",
        "system('ls')",
        "x.__class__",
        "x; y",
        "eval('2+2')",
        "__import__('os')",
        "x = 1 = 2",
        "1/",
        "(x + 1",
        "x + 1)",
        "9^9999",
        "2^(9^9)",
    ],
)
def test_invalid_or_dangerous_syntax_is_rejected(expression: str) -> None:
    with pytest.raises(QuestionParseError):
        parse_relation(expression)


def test_nesting_limit() -> None:
    nested = "(" * 25 + "1" + ")" * 25
    with pytest.raises(QuestionParseError):
        parse_expression(nested)


def test_input_length_limit() -> None:
    with pytest.raises(QuestionParseError):
        parse_expression("1 + " + "1 + " * 200 + "1")


def test_division_by_zero_in_numeric_evaluator() -> None:
    with pytest.raises(ZeroDivisionError):
        evaluate(parse_expression("1/0"), {})


def test_imaginary_unit_is_a_constant() -> None:
    assert sympy.simplify(to_sympy(parse_expression("i^2")) + 1) == 0
    assert sympy.simplify(to_sympy(parse_expression("3 + 2i")) - (3 + 2 * sympy.I)) == 0
