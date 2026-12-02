"""Validated data contracts shared by the application, engines, and verifiers."""

from __future__ import annotations

from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field


class Subject(StrEnum):
    """Academic subjects SOLVEX can route to an engine."""

    MATHEMATICS = "mathematics"
    PHYSICS = "physics"
    CHEMISTRY = "chemistry"
    BIOLOGY = "biology"
    STATISTICS = "statistics"
    COMPUTER_SCIENCE = "computer_science"
    HISTORY = "history"
    GEOGRAPHY = "geography"
    LITERATURE = "literature"

    @property
    def label(self) -> str:
        return self.value.replace("_", " ").title()


class AssistanceMode(StrEnum):
    """How much explanation the user wants."""

    LEARN = "learn"
    QUICK = "quick"
    CHECK = "check"
    EXAM_PREP = "exam_prep"

    @property
    def label(self) -> str:
        return {
            AssistanceMode.LEARN: "Learn",
            AssistanceMode.QUICK: "Quick",
            AssistanceMode.CHECK: "Check",
            AssistanceMode.EXAM_PREP: "Exam Prep",
        }[self]


class ProblemType(StrEnum):
    """The shape of the request, before a subject engine adds detail."""

    EXPRESSION = "expression"
    EQUATION = "equation"
    DERIVATIVE = "derivative"
    INTEGRAL = "integral"
    LIMIT = "limit"
    SYSTEM = "system"
    MATRIX = "matrix"
    UNKNOWN = "unknown"


class SolutionStatus(StrEnum):
    """Whether the selected engine produced a usable result."""

    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"


class VerificationStatus(StrEnum):
    """The trustworthiness of a solution after independent checks."""

    VERIFIED = "verified"
    PARTIAL = "partial"
    UNVERIFIED = "unverified"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"

    @property
    def label(self) -> str:
        return {
            VerificationStatus.VERIFIED: "Verified",
            VerificationStatus.PARTIAL: "Partially verified",
            VerificationStatus.UNVERIFIED: "Not independently verified",
            VerificationStatus.FAILED: "Verification failed",
            VerificationStatus.UNSUPPORTED: "Verification not available",
        }[self]


class CheckOutcome(StrEnum):
    """The outcome of one verification check."""

    PASS = "pass"
    FAIL = "fail"
    WARN = "warn"
    SKIP = "skip"


class CheckVerdict(StrEnum):
    """The result of comparing a user's attempt with the solved answer."""

    CORRECT = "correct"
    INCORRECT = "incorrect"
    UNCLEAR = "unclear"


class SourceRegion(BaseModel):
    """Where a piece of extracted text came from in an image or PDF."""

    page: int | None = None
    bbox: list[float] | None = None
    text: str | None = None
    confidence: float | None = None


class ParsedQuestion(BaseModel):
    """The structured interpretation of the user's input.

    Raw user text, normalized text, inferred fields, and assumptions are kept distinct so
    the interface can be honest about what SOLVEX read and what it guessed.
    """

    id: str = Field(default_factory=lambda: uuid4().hex)
    original_input_id: str = ""
    raw_text: str
    normalized_text: str = ""
    language: str = "en"
    subject: Subject | None = None
    topic: str | None = None
    problem_type: ProblemType | None = None
    givens: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    equations: list[str] = Field(default_factory=list)
    parameters: dict[str, str] = Field(default_factory=dict)
    units: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    source_regions: list[SourceRegion] = Field(default_factory=list)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    warnings: list[str] = Field(default_factory=list)


class FinalAnswer(BaseModel):
    """A display-ready answer plus machine-readable components."""

    display: str
    values: list[str] = Field(default_factory=list)
    kind: str = "text"


class ExplanationStep(BaseModel):
    """One ordered step of the actual solution."""

    title: str
    detail: str = ""
    expression: str | None = None


class VerificationCheck(BaseModel):
    """One independent check performed on a solution."""

    name: str
    outcome: CheckOutcome
    detail: str = ""


class VerificationResult(BaseModel):
    """The verifier's verdict and the evidence behind it."""

    status: VerificationStatus = VerificationStatus.UNVERIFIED
    method: str | None = None
    checks: list[VerificationCheck] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class SolutionResult(BaseModel):
    """The shared result contract returned by every solver engine."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    question_id: str
    engine_id: str
    status: SolutionStatus
    final_answer: FinalAnswer
    explanation_steps: list[ExplanationStep] = Field(default_factory=list)
    method: str | None = None
    assumptions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    verification: VerificationResult = Field(default_factory=VerificationResult)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    sources: list[str] = Field(default_factory=list)
    processing_time: float = 0.0


class ExplanationSection(BaseModel):
    """A display section produced for a specific assistance mode."""

    title: str
    body: str = ""
    steps: list[ExplanationStep] = Field(default_factory=list)


class Explanation(BaseModel):
    """Mode-specific presentation built from the real solution and verification."""

    mode: AssistanceMode
    headline: str
    summary: str
    sections: list[ExplanationSection] = Field(default_factory=list)


class CheckReport(BaseModel):
    """A transparent comparison of the student's attempt with the solved answer."""

    verdict: CheckVerdict
    attempt: str
    expected: str
    feedback: str
    details: list[str] = Field(default_factory=list)


class SolveOutcome(BaseModel):
    """Everything the presentation layer needs for one completed request."""

    question: ParsedQuestion
    solution: SolutionResult
    explanation: Explanation
    check: CheckReport | None = None
