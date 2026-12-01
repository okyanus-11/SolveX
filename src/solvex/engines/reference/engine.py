"""Source-attributed answers from small local reference packs."""

from __future__ import annotations

import re
from time import perf_counter

from solvex.core.capabilities import EngineCapabilities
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
from solvex.engines.base.results import build_solution, unsupported_result
from solvex.engines.reference.packs import PACKS, ReferenceEntry

_HUMANITIES = (
    Subject.BIOLOGY,
    Subject.HISTORY,
    Subject.GEOGRAPHY,
    Subject.LITERATURE,
)


def _score(entry: ReferenceEntry, query: str) -> int:
    score = 0
    for trigger in entry.triggers:
        if re.search(rf"\b{re.escape(trigger)}\b", query):
            score = max(score, len(trigger))
    return score


class ReferenceEngine(SolverEngine):
    engine_id = "reference.curated"

    def __init__(self) -> None:
        self._capabilities = EngineCapabilities(
            engine_id=self.engine_id,
            display_name="Curated reference",
            subjects=list(_HUMANITIES),
            problem_types=[ProblemType.EXPRESSION, ProblemType.UNKNOWN],
            offline=True,
            requires_ai=False,
            languages=["en"],
            limitations=[
                "Only a finite set of introductory topics is answered.",
                "Answers are curated summaries, not generated analysis.",
                "They are not independently verified; the cited source is shown.",
            ],
        )

    @property
    def capabilities(self) -> EngineCapabilities:
        return self._capabilities

    def validate(self, question: ParsedQuestion) -> list[str]:
        errors: list[str] = []
        if question.subject not in _HUMANITIES:
            errors.append("The reference engine only handles curated humanities topics.")
        if question.problem_type not in self._capabilities.problem_types:
            errors.append("This reference problem type is not supported.")
        if not question.normalized_text.strip():
            errors.append("The question does not contain a topic to look up.")
        return errors

    def solve(self, question: ParsedQuestion, context: SolveContext) -> SolutionResult:
        started = perf_counter()
        context.check_cancelled()
        query = question.normalized_text.lower()
        candidates = [entry for entry in PACKS if entry.subject is question.subject]
        scored = [(score, entry) for entry in candidates if (score := _score(entry, query))]
        if not scored:
            result = unsupported_result(
                question,
                self.engine_id,
                "This topic is not in the local reference pack. Curated topics include "
                "photosynthesis, cellular respiration, mitosis, DNA, natural selection, "
                "World War I, the French Revolution, the Industrial Revolution, the Cold War, "
                "the Treaty of Versailles, the water cycle, plate tectonics, climate zones, "
                "erosion, capital cities, Hamlet, Macbeth, Romeo and Juliet, Pride and "
                "Prejudice, Nineteen Eighty-Four, and metaphor/simile.",
            )
        else:
            best_score = max(score for score, _entry in scored)
            winners = [entry for score, entry in scored if score == best_score]
            if len(winners) > 1:
                titles = ", ".join(entry.title for entry in winners)
                result = unsupported_result(
                    question,
                    self.engine_id,
                    f"More than one reference topic matched ({titles}). Add a more specific "
                    "title or detail.",
                )
            else:
                entry = winners[0]
                steps = [
                    ExplanationStep(
                        title="Matched local topic",
                        detail="The question matched a curated, source-attributed reference.",
                        expression=entry.title,
                    ),
                    ExplanationStep(
                        title="Key points",
                        detail="\n".join(f"• {point}" for point in entry.key_points),
                    ),
                    ExplanationStep(
                        title="Source",
                        detail=entry.source,
                    ),
                ]
                result = build_solution(
                    question,
                    self.engine_id,
                    status=SolutionStatus.SUCCESS,
                    answer=FinalAnswer(
                        display=entry.summary,
                        values=[entry.title],
                        kind="reference",
                    ),
                    steps=steps,
                    method="Curated local reference matching",
                    assumptions=[
                        "This is an introductory summary from a fixed local pack, not a "
                        "computed or independently verified result."
                    ],
                    warnings=[
                        "Curated reference answer. Read the cited source before relying on it "
                        "for assessed work."
                    ],
                    confidence=0.8,
                )
                result.sources = [entry.source]
        result.processing_time = perf_counter() - started
        return result
