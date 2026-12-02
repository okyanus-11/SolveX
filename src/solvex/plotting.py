"""Safe numerical sampling for the local function plotter."""

from __future__ import annotations

import math

from solvex.core.exceptions import QuestionParseError
from solvex.engines.mathematics.expression import evaluate, free_symbols
from solvex.engines.mathematics.parser import parse_expression


def sample_function(
    expression_text: str,
    *,
    x_min: float = -10.0,
    x_max: float = 10.0,
    samples: int = 801,
) -> list[tuple[float, float] | None]:
    """Sample a single-variable real function; None marks a gap or discontinuity."""

    if not (math.isfinite(x_min) and math.isfinite(x_max) and x_min < x_max):
        raise ValueError("The graph range must be finite and increasing.")
    if not 2 <= samples <= 5000:
        raise ValueError("The graph sample count must be between 2 and 5000.")
    expression = parse_expression(expression_text)
    if free_symbols(expression) != {"x"}:
        raise QuestionParseError("Graphing currently supports expressions in x only.")

    step = (x_max - x_min) / (samples - 1)
    points: list[tuple[float, float] | None] = []
    for index in range(samples):
        x_value = x_min + index * step
        try:
            y_value = evaluate(expression, {"x": x_value})
        except (ValueError, ZeroDivisionError, OverflowError):
            points.append(None)
            continue
        if not math.isfinite(y_value) or abs(y_value) > 1_000_000:
            points.append(None)
        else:
            points.append((x_value, y_value))
    return points


def is_graphable(expression_text: str) -> bool:
    """Return whether the expression is a valid single-variable function of x."""

    try:
        return free_symbols(parse_expression(expression_text)) == {"x"}
    except QuestionParseError:
        return False
