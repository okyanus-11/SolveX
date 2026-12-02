"""Safe parsing for small exact numeric matrices."""

from __future__ import annotations

import re

import sympy

from solvex.core.exceptions import QuestionParseError
from solvex.engines.mathematics.expression import to_sympy
from solvex.engines.mathematics.parser import parse_expression

_MAX_MATRIX_DIMENSION = 5
_MAX_MATRIX_TEXT = 500


def parse_matrix(text: str) -> sympy.MatrixBase:
    """Parse a bounded rectangular matrix without evaluating arbitrary Python."""

    if len(text) > _MAX_MATRIX_TEXT:
        raise QuestionParseError("This matrix is too large to process safely.")
    rows = re.findall(r"\[([^\[\]]*)\]", text)
    remainder = re.sub(r"\[[^\[\]]*\]", "", text)
    if not rows or remainder.strip("[] ,\t\r\n"):
        raise QuestionParseError("Use matrix notation such as [[1, 2], [3, 4]].")
    if len(rows) > _MAX_MATRIX_DIMENSION:
        raise QuestionParseError(f"Matrices are limited to {_MAX_MATRIX_DIMENSION} rows.")
    parsed_rows: list[list[sympy.Expr]] = []
    width: int | None = None
    for row in rows:
        entries = [entry.strip() for entry in row.split(",")]
        if not entries or any(not entry for entry in entries):
            raise QuestionParseError("Every matrix row must contain numeric entries.")
        if len(entries) > _MAX_MATRIX_DIMENSION:
            raise QuestionParseError(f"Matrices are limited to {_MAX_MATRIX_DIMENSION} columns.")
        if width is None:
            width = len(entries)
        elif len(entries) != width:
            raise QuestionParseError("Every matrix row must have the same number of entries.")
        values: list[sympy.Expr] = []
        for entry in entries:
            try:
                value = to_sympy(parse_expression(entry))
            except QuestionParseError as exc:
                raise QuestionParseError(f"Invalid matrix entry {entry!r}: {exc}") from exc
            if value.free_symbols or value.is_finite is not True:
                raise QuestionParseError("Matrix entries must be finite numeric expressions.")
            values.append(value)
        parsed_rows.append(values)
    return sympy.Matrix(parsed_rows)
