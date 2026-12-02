"""Internal expression tree and an evaluator independent of SymPy.

The solver converts this tree to SymPy objects. Verification uses the separate numeric
evaluator below so it does not repeat SymPy's solving path.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from fractions import Fraction

import sympy

_FUNCTIONS: dict[str, Callable[[float], float]] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "sqrt": math.sqrt,
    "exp": math.exp,
    "log": math.log,
    "ln": math.log,
    "abs": abs,
}

_SYMPY_FUNCTIONS: dict[str, Callable[[sympy.Expr], sympy.Expr]] = {
    "sin": sympy.sin,
    "cos": sympy.cos,
    "tan": sympy.tan,
    "asin": sympy.asin,
    "acos": sympy.acos,
    "atan": sympy.atan,
    "sqrt": sympy.sqrt,
    "exp": sympy.exp,
    "log": sympy.log,
    "ln": sympy.log,
    "abs": sympy.Abs,
}

_CONSTANTS = {"pi": math.pi, "E": math.e}
_SYMPY_CONSTANTS = {"pi": sympy.pi, "E": sympy.E, "i": sympy.I}


@dataclass(frozen=True, slots=True)
class NumberNode:
    value: Fraction


@dataclass(frozen=True, slots=True)
class SymbolNode:
    name: str


@dataclass(frozen=True, slots=True)
class ConstantNode:
    name: str


@dataclass(frozen=True, slots=True)
class UnaryNode:
    op: str
    operand: Expression


@dataclass(frozen=True, slots=True)
class BinaryNode:
    op: str
    left: Expression
    right: Expression


@dataclass(frozen=True, slots=True)
class CallNode:
    function: str
    argument: Expression


type Expression = NumberNode | SymbolNode | ConstantNode | UnaryNode | BinaryNode | CallNode

FUNCTION_NAMES = frozenset(_FUNCTIONS)


def to_sympy(node: Expression) -> sympy.Expr:
    """Convert a validated syntax tree to a SymPy expression."""

    if isinstance(node, NumberNode):
        return sympy.Rational(node.value.numerator, node.value.denominator)
    if isinstance(node, SymbolNode):
        return sympy.Symbol(node.name)
    if isinstance(node, ConstantNode):
        return _SYMPY_CONSTANTS[node.name]
    if isinstance(node, UnaryNode):
        value = to_sympy(node.operand)
        return value if node.op == "+" else -value
    if isinstance(node, BinaryNode):
        left = to_sympy(node.left)
        right = to_sympy(node.right)
        if node.op == "+":
            return left + right
        if node.op == "-":
            return left - right
        if node.op == "*":
            return left * right
        if node.op == "/":
            return left / right
        if node.op == "^":
            return sympy.Pow(left, right)
        raise ValueError(f"Unsupported operator: {node.op}")
    if isinstance(node, CallNode):
        return _SYMPY_FUNCTIONS[node.function](to_sympy(node.argument))
    raise TypeError(f"Unknown expression node: {type(node).__name__}")


def evaluate(node: Expression, environment: Mapping[str, float]) -> float:
    """Evaluate the tree with Python floats, independently of SymPy."""

    if isinstance(node, NumberNode):
        return float(node.value)
    if isinstance(node, SymbolNode):
        try:
            return float(environment[node.name])
        except KeyError as exc:
            raise ValueError(f"No value was supplied for {node.name}.") from exc
    if isinstance(node, ConstantNode):
        return float(_CONSTANTS[node.name])
    if isinstance(node, UnaryNode):
        value = evaluate(node.operand, environment)
        return value if node.op == "+" else -value
    if isinstance(node, BinaryNode):
        left = evaluate(node.left, environment)
        right = evaluate(node.right, environment)
        if node.op == "+":
            return left + right
        if node.op == "-":
            return left - right
        if node.op == "*":
            return left * right
        if node.op == "/":
            if right == 0:
                raise ZeroDivisionError("Division by zero.")
            return left / right
        if node.op == "^":
            try:
                result = left**right
            except (OverflowError, ValueError) as exc:
                raise ValueError("The power could not be evaluated.") from exc
            if isinstance(result, complex):
                raise ValueError("A complex value is outside this numeric evaluator.")
            return float(result)
        raise ValueError(f"Unsupported operator: {node.op}")
    if isinstance(node, CallNode):
        value = evaluate(node.argument, environment)
        try:
            return float(_FUNCTIONS[node.function](value))
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            raise ValueError(f"{node.function} is undefined at this input.") from exc
    raise TypeError(f"Unknown expression node: {type(node).__name__}")


def free_symbols(node: Expression) -> set[str]:
    """Return variable names used by the expression, excluding constants."""

    if isinstance(node, SymbolNode):
        return {node.name}
    if isinstance(node, UnaryNode):
        return free_symbols(node.operand)
    if isinstance(node, BinaryNode):
        return free_symbols(node.left) | free_symbols(node.right)
    if isinstance(node, CallNode):
        return free_symbols(node.argument)
    return set()
