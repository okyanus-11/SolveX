"""The reference engine is intentionally not presented as verified."""

from __future__ import annotations

from solvex.core.models import (
    ParsedQuestion,
    SolutionResult,
    VerificationResult,
    VerificationStatus,
)
from solvex.engines.base.interface import SolveContext


class ReferenceVerifier:
    def verify(
        self, question: ParsedQuestion, solution: SolutionResult, context: SolveContext
    ) -> VerificationResult:
        context.check_cancelled()
        return VerificationResult(
            status=VerificationStatus.UNVERIFIED,
            method="Curated local reference",
            notes=[
                "This answer is a fixed, source-attributed summary. It was not computed or "
                "independently verified.",
                "The cited source is the authoritative reference for this topic.",
            ],
        )
