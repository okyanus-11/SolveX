from __future__ import annotations

import pytest

from solvex.core.exceptions import QuestionParseError
from solvex.plotting import is_graphable, sample_function


def test_samples_polynomial_function() -> None:
    points = sample_function("x^2", x_min=-2, x_max=2, samples=5)
    assert points == [(-2.0, 4.0), (-1.0, 1.0), (0.0, 0.0), (1.0, 1.0), (2.0, 4.0)]


def test_marks_division_by_zero_as_a_plot_gap() -> None:
    points = sample_function("1/x", x_min=-1, x_max=1, samples=3)
    assert points[0] == (-1.0, -1.0)
    assert points[1] is None
    assert points[2] == (1.0, 1.0)


def test_only_single_x_variable_expressions_are_graphable() -> None:
    assert is_graphable("sin(x) + x^2")
    assert not is_graphable("x + y")
    assert not is_graphable("4")


def test_rejects_other_variables_and_unbounded_sample_counts() -> None:
    with pytest.raises(QuestionParseError):
        sample_function("x + y")
    with pytest.raises(ValueError):
        sample_function("x", samples=5001)
