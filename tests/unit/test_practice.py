from __future__ import annotations

import random

import pytest

from solvex.app.dependencies import build_services
from solvex.services.practice import (
    PRACTICE_DIFFICULTIES,
    PRACTICE_TOPICS,
    PracticeGenerator,
)


@pytest.mark.parametrize("topic", PRACTICE_TOPICS)
@pytest.mark.parametrize("difficulty", PRACTICE_DIFFICULTIES)
def test_generated_questions_are_solvable(topic: str, difficulty: str) -> None:
    services = build_services()
    generator = PracticeGenerator(random.Random(42))
    for _ in range(5):
        question = generator.generate(topic, difficulty)
        outcome = services.question_service.solve(question.prompt)
        assert outcome.solution.status.value == "success", (
            topic,
            difficulty,
            question.prompt,
            outcome.solution.warnings,
        )


def test_generation_is_deterministic_with_a_seed() -> None:
    first = PracticeGenerator(random.Random(7)).generate("Linear equations", "Advanced")
    second = PracticeGenerator(random.Random(7)).generate("Linear equations", "Advanced")
    assert first == second
