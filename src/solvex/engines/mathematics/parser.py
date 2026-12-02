"""A deliberately restricted mathematical syntax.

User text is normalized, tokenized, and parsed with a small recursive-descent grammar.
The parser never evaluates Python code and never calls SymPy's eval-based ``parse_expr``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Final

from solvex.core.exceptions import QuestionParseError
from solvex.engines.mathematics.expression import (
    FUNCTION_NAMES,
    BinaryNode,
    CallNode,
    ConstantNode,
    Expression,
    NumberNode,
    SymbolNode,
    UnaryNode,
    evaluate,
    free_symbols,
)

MAX_INPUT_LENGTH: Final = 600
MAX_NODES: Final = 300
MAX_DEPTH: Final = 20
MAX_LITERAL_DIGITS: Final = 40
MAX_CONSTANT_EXPONENT: Final = 100

_SUPERSCRIPTS = {
    "⁰": "0",
    "¹": "1",
    "²": "2",
    "³": "3",
    "⁴": "4",
    "⁵": "5",
    "⁶": "6",
    "⁷": "7",
    "⁸": "8",
    "⁹": "9",
    "⁺": "+",
    "⁻": "-",
}

_OPERATOR_TRANSLATION = str.maketrans(
    {
        "−": "-",
        "–": "-",
        "—": "-",
        "×": "*",
        "·": "*",
        "÷": "/",
        "＝": "=",
        "＋": "+",
        "－": "-",
        "＊": "*",
        "／": "/",
        "＾": "^",
        "（": "(",
        "）": ")",
        "０": "0",
        "１": "1",
        "２": "2",
        "３": "3",
        "４": "4",
        "５": "5",
        "６": "6",
        "７": "7",
        "８": "8",
        "９": "9",
    }
)


@dataclass(frozen=True, slots=True)
class Token:
    kind: str
    text: str


@dataclass(frozen=True, slots=True)
class Relation:
    left: Expression
    right: Expression | None
    source: str

    @property
    def is_equation(self) -> bool:
        return self.right is not None


def normalize_math_text(text: str) -> str:
    """Normalize common mathematical notation without destroying superscripts."""

    value = text.strip()
    if not value:
        return value

    pieces: list[str] = []
    index = 0
    while index < len(value):
        character = value[index]
        if character in _SUPERSCRIPTS:
            run: list[str] = []
            while index < len(value) and value[index] in _SUPERSCRIPTS:
                run.append(_SUPERSCRIPTS[value[index]])
                index += 1
            pieces.append("^(" + "".join(run) + ")")
            continue
        pieces.append(character)
        index += 1

    value = "".join(pieces)
    value = value.replace("**", "^")
    return value.translate(_OPERATOR_TRANSLATION)


def _tokenize(text: str) -> list[Token]:
    tokens: list[Token] = []
    index = 0
    length = len(text)

    while index < length:
        character = text[index]

        if character.isspace():
            index += 1
            continue

        if character.isdigit() or (
            character == "." and index + 1 < length and text[index + 1].isdigit()
        ):
            start = index
            while index < length and text[index].isdigit():
                index += 1
            if index < length and text[index] == ".":
                index += 1
                if index >= length or not text[index].isdigit():
                    raise QuestionParseError(
                        "A decimal number is incomplete. Add digits after the decimal point."
                    )
                while index < length and text[index].isdigit():
                    index += 1
            literal = text[start:index]
            if len(literal.replace(".", "")) > MAX_LITERAL_DIGITS:
                raise QuestionParseError("A number in this expression is too long.")
            tokens.append(Token("NUMBER", literal))
            continue

        if character.isalpha():
            start = index
            while index < length and text[index].isalpha():
                index += 1
            name = text[start:index]
            if len(name) > 20:
                raise QuestionParseError("A name in this expression is too long.")
            tokens.append(Token("NAME", name))
            continue

        if character in "+-*/^()=":
            tokens.append(Token(character, character))
            index += 1
            continue

        raise QuestionParseError(
            f"SOLVEX does not understand the character {character!r}. "
            "Supported notation includes numbers, single-letter variables, "
            "+ - * / ^, brackets, and functions such as sqrt(x)."
        )

    return tokens


def _split_equation(tokens: list[Token]) -> tuple[list[Token], list[Token] | None]:
    depth = 0
    equals_index: int | None = None
    for index, token in enumerate(tokens):
        if token.kind == "(":
            depth += 1
        elif token.kind == ")":
            depth -= 1
            if depth < 0:
                raise QuestionParseError("There is a closing bracket without an opening bracket.")
        elif token.kind == "=" and depth == 0:
            if equals_index is not None:
                raise QuestionParseError("Only one equals sign is supported in an equation.")
            equals_index = index

    if depth != 0:
        raise QuestionParseError("The brackets are not balanced. Check for a missing bracket.")

    if equals_index is None:
        return tokens, None

    left = tokens[:equals_index]
    right = tokens[equals_index + 1 :]
    if not left or not right:
        raise QuestionParseError("The equation is missing one of its sides.")
    return left, right


class _Parser:
    def __init__(self, tokens: list[Token], source: str) -> None:
        self._tokens = tokens
        self._source = source
        self._position = 0
        self._node_count = 0
        self._depth = 0

    def parse(self) -> Expression:
        if not self._tokens:
            raise QuestionParseError("Enter a mathematical expression first.")
        result = self._parse_expression()
        if self._peek().kind != "EOF":
            token = self._peek()
            raise QuestionParseError(
                f"Unexpected '{token.text}' in the expression. Check the operators and brackets."
            )
        return result

    def _peek(self) -> Token:
        if self._position >= len(self._tokens):
            return Token("EOF", "")
        return self._tokens[self._position]

    def _advance(self) -> Token:
        token = self._peek()
        if token.kind != "EOF":
            self._position += 1
        return token

    def _error(self, message: str) -> QuestionParseError:
        return QuestionParseError(message)

    def _node(self, node: Expression) -> Expression:
        self._node_count += 1
        if self._node_count > MAX_NODES:
            raise self._error("This expression is too complex for SOLVEX to process safely.")
        return node

    def _parse_expression(self) -> Expression:
        node = self._parse_term()
        while self._peek().kind in ("+", "-"):
            operator = self._advance().kind
            right = self._parse_term()
            node = self._node(BinaryNode(operator, node, right))
        return node

    def _parse_term(self) -> Expression:
        node = self._parse_unary()
        while True:
            token = self._peek()
            if token.kind in ("*", "/"):
                operator = self._advance().kind
                right = self._parse_unary()
                node = self._node(BinaryNode(operator, node, right))
                continue
            if token.kind in ("NUMBER", "NAME", "("):
                right = self._parse_unary()
                node = self._node(BinaryNode("*", node, right))
                continue
            break
        return node

    def _parse_unary(self) -> Expression:
        token = self._peek()
        if token.kind in ("+", "-"):
            operator = self._advance().kind
            operand = self._parse_unary()
            return self._node(UnaryNode(operator, operand))
        return self._parse_power()

    def _parse_power(self) -> Expression:
        base = self._parse_primary()
        if self._peek().kind == "^":
            self._advance()
            exponent = self._parse_unary()
            self._guard_exponent(exponent)
            return self._node(BinaryNode("^", base, exponent))
        return base

    def _parse_primary(self) -> Expression:
        token = self._peek()

        if token.kind == "NUMBER":
            self._advance()
            try:
                value = Fraction(token.text)
            except (ValueError, ZeroDivisionError) as exc:
                raise self._error("A number in this expression could not be read.") from exc
            return self._node(NumberNode(value))

        if token.kind == "NAME":
            self._advance()
            name = token.text
            if name in FUNCTION_NAMES:
                if self._peek().kind != "(":
                    raise self._error(f"The function {name} needs brackets, for example {name}(x).")
                return self._parse_call(name)
            if name in ("pi", "i", "I"):
                return self._node(ConstantNode("i" if name == "I" else name))
            if len(name) != 1:
                if self._peek().kind == "(":
                    raise self._error(
                        f"'{name}' is not a function supported by SOLVEX. "
                        "Supported functions: sin, cos, tan, asin, acos, atan, sqrt, "
                        "exp, log, ln, abs."
                    )
                raise self._error(
                    f"SOLVEX does not recognise the name '{name}'. "
                    "Use single-letter variables such as x or y."
                )
            return self._node(SymbolNode(name))

        if token.kind == "(":
            self._advance()
            self._depth += 1
            if self._depth > MAX_DEPTH:
                raise self._error("These brackets are nested too deeply.")
            inner = self._parse_expression()
            if self._peek().kind != ")":
                raise self._error("A closing bracket is missing.")
            self._advance()
            self._depth -= 1
            return inner

        if token.kind == "EOF":
            raise self._error("The expression is incomplete.")
        if token.kind == "=":
            raise self._error("An equals sign can only separate the two sides of an equation.")
        raise self._error(f"Unexpected '{token.text}' in the expression.")

    def _parse_call(self, name: str) -> Expression:
        self._advance()  # opening bracket
        self._depth += 1
        if self._depth > MAX_DEPTH:
            raise self._error("These brackets are nested too deeply.")
        if self._peek().kind == ")":
            raise self._error(f"The function {name} needs an input value.")
        argument = self._parse_expression()
        if self._peek().kind != ")":
            raise self._error(f"The function {name} is missing a closing bracket.")
        self._advance()
        self._depth -= 1
        return self._node(CallNode(name, argument))

    def _guard_exponent(self, exponent: Expression) -> None:
        if free_symbols(exponent):
            return
        try:
            value = evaluate(exponent, {})
        except (ValueError, ZeroDivisionError, OverflowError):
            return
        if abs(value) > MAX_CONSTANT_EXPONENT:
            raise self._error(
                "That exponent is too large for SOLVEX to evaluate safely. "
                f"The current limit is {MAX_CONSTANT_EXPONENT}."
            )


def _parse_tokens(tokens: list[Token], source: str) -> Expression:
    return _Parser(tokens, source).parse()


def parse_expression(text: str) -> Expression:
    """Parse a single mathematical expression, rejecting anything outside the grammar."""

    if len(text) > MAX_INPUT_LENGTH:
        raise QuestionParseError(
            f"This input is too long. The limit is {MAX_INPUT_LENGTH} characters."
        )
    normalized = normalize_math_text(text)
    if not normalized:
        raise QuestionParseError("Enter a mathematical expression first.")
    tokens = _tokenize(normalized)
    return _parse_tokens(tokens, normalized)


def parse_relation(text: str) -> Relation:
    """Parse an expression or a single equation into a relation."""

    if len(text) > MAX_INPUT_LENGTH:
        raise QuestionParseError(
            f"This input is too long. The limit is {MAX_INPUT_LENGTH} characters."
        )
    normalized = normalize_math_text(text)
    if not normalized:
        raise QuestionParseError("Enter a mathematical expression first.")

    tokens = _tokenize(normalized)
    left_tokens, right_tokens = _split_equation(tokens)
    left = _parse_tokens(left_tokens, normalized)
    right = _parse_tokens(right_tokens, normalized) if right_tokens is not None else None
    return Relation(left=left, right=right, source=normalized)


def parse_system(text: str) -> tuple[Relation, ...]:
    """Parse two or more equations separated by semicolons or newlines."""

    if len(text) > MAX_INPUT_LENGTH:
        raise QuestionParseError(
            f"This system is too long. The limit is {MAX_INPUT_LENGTH} characters."
        )
    parts = [part.strip() for part in re.split(r"[;\n]+", text) if part.strip()]
    if len(parts) < 2:
        raise QuestionParseError(
            "A system needs at least two equations. Separate them with semicolons or new lines."
        )

    relations: list[Relation] = []
    for index, part in enumerate(parts, start=1):
        relation = parse_relation(part)
        if relation.right is None:
            raise QuestionParseError(f"Equation {index} is missing an equals sign.")
        relations.append(relation)
    return tuple(relations)
