"""Convert real solution and verification records into Learn or Quick output."""

from __future__ import annotations

from solvex.core.exceptions import UnsupportedModeError
from solvex.core.models import (
    AssistanceMode,
    CheckReport,
    CheckVerdict,
    Explanation,
    ExplanationSection,
    ParsedQuestion,
    SolutionResult,
    SolutionStatus,
    VerificationStatus,
)

_SUPPORTED_HINT = (
    "This build supports mathematics, descriptive statistics and simple probability, "
    "chemistry formulas and balancing, constrained physics quantities, number-base and "
    "algorithm-complexity questions, plus source-attributed introductory biology, history, "
    "geography, and literature references. Humanities answers are curated, not computed."
)


class ExplanationBuilder:
    """Build presentation from solver output; never invent a calculation."""

    def build(
        self, question: ParsedQuestion, solution: SolutionResult, mode: AssistanceMode
    ) -> Explanation:
        if mode not in (AssistanceMode.LEARN, AssistanceMode.QUICK):
            raise UnsupportedModeError(f"{mode.label} mode is not available in this build yet.")

        if solution.status in (SolutionStatus.FAILED, SolutionStatus.UNSUPPORTED):
            return self._failure(question, solution, mode)

        if mode is AssistanceMode.QUICK:
            return self._quick(question, solution)
        return self._learn(question, solution)

    def build_check(
        self,
        question: ParsedQuestion,
        solution: SolutionResult,
        report: CheckReport,
    ) -> Explanation:
        """Build Check mode from the solved answer and the comparison record."""

        if solution.status in (SolutionStatus.FAILED, SolutionStatus.UNSUPPORTED):
            failure = self._failure(question, solution, AssistanceMode.CHECK)
            failure.sections.insert(
                0,
                ExplanationSection(title="Your answer", body=report.attempt or "(empty)"),
            )
            failure.headline = "Could not check this answer"
            failure.summary = report.feedback
            return failure

        headline = {
            CheckVerdict.CORRECT: "Correct final answer",
            CheckVerdict.INCORRECT: "Not quite",
            CheckVerdict.UNCLEAR: "Could not read that answer",
        }[report.verdict]
        sections = [
            ExplanationSection(title="Your answer", body=report.attempt),
            ExplanationSection(
                title="Comparison",
                body="\n".join(f"• {detail}" for detail in report.details)
                or "No additional comparison details.",
            ),
            ExplanationSection(title="Solved answer", body=report.expected),
            ExplanationSection(
                title="Correct working",
                steps=solution.explanation_steps,
            ),
        ]
        return Explanation(
            mode=AssistanceMode.CHECK,
            headline=headline,
            summary=report.feedback,
            sections=sections,
        )

    def _headline(self, solution: SolutionResult) -> str:
        if solution.status is SolutionStatus.PARTIAL:
            return "Partially solved"
        if solution.verification.status is VerificationStatus.FAILED:
            return "Verification found a problem"
        if solution.verification.status is VerificationStatus.VERIFIED:
            return "Solved and verified"
        if solution.verification.status is VerificationStatus.PARTIAL:
            return "Solved — partially verified"
        if solution.verification.status is VerificationStatus.UNSUPPORTED:
            return "Solved — verification unavailable"
        return "Solved — not independently verified"

    def _summary(self, question: ParsedQuestion, solution: SolutionResult) -> str:
        topic = question.topic or (question.subject.label if question.subject else "question")
        answer = solution.final_answer.display
        if solution.method:
            return f"{topic}: {solution.method}. Result: {answer}"
        return f"{topic}: {answer}"

    def _learn(self, question: ParsedQuestion, solution: SolutionResult) -> Explanation:
        sections: list[ExplanationSection] = []
        if solution.method:
            sections.append(
                ExplanationSection(
                    title="Method",
                    body=solution.method,
                )
            )
        sections.append(
            ExplanationSection(
                title="Working",
                steps=solution.explanation_steps,
            )
        )
        if solution.assumptions:
            sections.append(
                ExplanationSection(
                    title="Assumptions",
                    body="\n".join(f"• {item}" for item in solution.assumptions),
                )
            )
        return Explanation(
            mode=AssistanceMode.LEARN,
            headline=self._headline(solution),
            summary=self._summary(question, solution),
            sections=sections,
        )

    def _quick(self, question: ParsedQuestion, solution: SolutionResult) -> Explanation:
        essential_steps = solution.explanation_steps[-2:]
        return Explanation(
            mode=AssistanceMode.QUICK,
            headline=self._headline(solution),
            summary=self._summary(question, solution),
            sections=[
                ExplanationSection(
                    title="Essential calculation",
                    steps=essential_steps,
                )
            ],
        )

    def _failure(
        self, question: ParsedQuestion, solution: SolutionResult, mode: AssistanceMode
    ) -> Explanation:
        reasons = solution.warnings or [
            "SOLVEX could not map this question to a supported solving method."
        ]
        headline = (
            "Could not solve this"
            if solution.status is SolutionStatus.FAILED
            else "Not supported yet"
        )
        return Explanation(
            mode=mode,
            headline=headline,
            summary=reasons[0],
            sections=[
                ExplanationSection(
                    title="What happened",
                    body="\n\n".join(reasons),
                ),
                ExplanationSection(
                    title="What can be solved now",
                    body=_SUPPORTED_HINT,
                ),
            ],
        )
