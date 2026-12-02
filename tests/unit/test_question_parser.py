from __future__ import annotations

import pytest

from solvex.core.exceptions import QuestionParseError
from solvex.core.models import ProblemType, Subject
from solvex.core.question_parser import QuestionParser


def test_arithmetic_question_is_normalized() -> None:
    question = QuestionParser().parse("What is 2 + 2?")
    assert question.subject is Subject.MATHEMATICS
    assert question.problem_type is ProblemType.EXPRESSION
    assert question.normalized_text == "2 + 2"
    assert question.topic == "Arithmetic"


def test_equation_with_solve_prefix() -> None:
    question = QuestionParser().parse("Solve for x: x² - 5x + 6 = 0")
    assert question.subject is Subject.MATHEMATICS
    assert question.problem_type is ProblemType.EQUATION
    assert question.unknowns == ["x"]
    assert question.equations == ["x² - 5x + 6 = 0"]


def test_derivative_prefix_and_suffix() -> None:
    question = QuestionParser().parse("Find the derivative of x^2 with respect to x")
    assert question.problem_type is ProblemType.DERIVATIVE
    assert question.normalized_text == "x^2"
    assert question.unknowns == ["x"]


def test_ddx_notation() -> None:
    question = QuestionParser().parse("d/dx x^3 - 3x")
    assert question.problem_type is ProblemType.DERIVATIVE
    assert question.unknowns == ["x"]
    assert question.normalized_text == "x^3 - 3x"


def test_natural_language_is_not_forced_into_mathematics() -> None:
    question = QuestionParser().parse("What is the meaning of life?")
    assert question.subject is None
    assert question.problem_type is ProblemType.EXPRESSION


def test_sentence_with_digits_is_not_forced_into_mathematics() -> None:
    question = QuestionParser().parse("I have 2 apples and 3 oranges")
    assert question.subject is None


def test_turkish_characters_are_detected() -> None:
    question = QuestionParser().parse("2x + 3 = 7 çöz")
    assert question.language == "tr"


def test_empty_question_is_rejected() -> None:
    with pytest.raises(QuestionParseError):
        QuestionParser().parse("   ")


def test_subject_hint_is_preserved() -> None:
    question = QuestionParser().parse("2 + 2", subject_hint=Subject.MATHEMATICS)
    assert question.subject is Subject.MATHEMATICS
    assert question.confidence == 0.99


def test_matrix_request_is_classified() -> None:
    question = QuestionParser().parse("determinant of [[1,2],[3,4]]")
    assert question.subject is Subject.MATHEMATICS
    assert question.problem_type is ProblemType.MATRIX
    assert question.parameters["operation"] == "determinant"
    assert question.normalized_text == "[[1,2],[3,4]]"
