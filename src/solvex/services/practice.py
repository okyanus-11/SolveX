"""Deterministic templates for offline Exam Prep questions."""

from __future__ import annotations

import random
from dataclasses import dataclass

PRACTICE_TOPICS: tuple[str, ...] = (
    "Arithmetic",
    "Linear equations",
    "Quadratic equations",
    "Differentiation",
)
PRACTICE_DIFFICULTIES: tuple[str, ...] = ("Foundation", "Intermediate", "Advanced")


@dataclass(frozen=True, slots=True)
class PracticeQuestion:
    prompt: str
    topic: str
    difficulty: str


def _signed_term(coefficient: int, variable: str = "") -> str:
    if coefficient == 0:
        return ""
    sign = "+" if coefficient > 0 else "-"
    magnitude = abs(coefficient)
    if variable and magnitude == 1:
        body = variable
    elif variable:
        body = f"{magnitude}{variable}"
    else:
        body = str(magnitude)
    return f" {sign} {body}"


def _quadratic_prompt(a: int, root_one: int, root_two: int) -> str:
    b = -a * (root_one + root_two)
    c = a * root_one * root_two
    return f"{a}x^2{_signed_term(b, 'x')}{_signed_term(c)} = 0"


class PracticeGenerator:
    """Generate prompts in the syntax the deterministic engine supports."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self._random = rng or random.Random()

    def generate(self, topic: str, difficulty: str) -> PracticeQuestion:
        if topic not in PRACTICE_TOPICS:
            raise ValueError(f"Unknown practice topic: {topic}")
        if difficulty not in PRACTICE_DIFFICULTIES:
            raise ValueError(f"Unknown difficulty: {difficulty}")
        prompt = {
            "Arithmetic": self._arithmetic,
            "Linear equations": self._linear,
            "Quadratic equations": self._quadratic,
            "Differentiation": self._differentiation,
        }[topic](difficulty)
        return PracticeQuestion(prompt=prompt, topic=topic, difficulty=difficulty)

    def _arithmetic(self, difficulty: str) -> str:
        denominator_one = self._random.randint(2, 9)
        denominator_two = self._random.randint(2, 9)
        numerator_one = self._random.randint(1, denominator_one - 1)
        numerator_two = self._random.randint(1, denominator_two - 1)
        operator = "+"
        if difficulty != "Foundation" and self._random.random() < 0.5:
            operator = "-"
        if difficulty == "Advanced":
            denominator_three = self._random.randint(2, 9)
            numerator_three = self._random.randint(1, denominator_three - 1)
            return (
                f"{numerator_one}/{denominator_one} {operator} "
                f"{numerator_two}/{denominator_two} + "
                f"{numerator_three}/{denominator_three}"
            )
        return f"{numerator_one}/{denominator_one} {operator} {numerator_two}/{denominator_two}"

    def _linear(self, difficulty: str) -> str:
        root = self._random.randint(-9, 9)
        if difficulty == "Advanced":
            factor = self._random.randint(2, 8)
            offset = self._random.randint(-6, 6)
            right = factor * (root + offset)
            return f"{factor}(x{_signed_term(offset)}) = {right}"
        coefficient = self._random.randint(2, 9)
        constant = self._random.randint(-12, 12)
        right = coefficient * root + constant
        return f"{coefficient}x{_signed_term(constant)} = {right}"

    def _quadratic(self, difficulty: str) -> str:
        root_one = self._random.randint(-6, 6)
        root_two = self._random.randint(-6, 6)
        if difficulty == "Foundation" and root_one == root_two:
            root_two = root_one + self._random.choice((-1, 1))
        leading = self._random.randint(2, 4) if difficulty == "Advanced" else 1
        return _quadratic_prompt(leading, root_one, root_two)

    def _differentiation(self, difficulty: str) -> str:
        exponent = self._random.randint(2, 4 if difficulty == "Advanced" else 3)
        coefficient = self._random.randint(1, 7)
        constant = self._random.randint(-8, 8)
        prompt = f"{coefficient}x^{exponent}{_signed_term(constant)}"
        if difficulty != "Foundation":
            second_coefficient = self._random.randint(1, 5)
            second_power = self._random.randint(2, 4)
            prompt = f"{prompt}{_signed_term(second_coefficient, f'x^{second_power}')}"
        return f"derivative of {prompt}"
