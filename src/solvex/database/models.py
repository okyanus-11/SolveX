"""Records returned by the local persistence layer."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from solvex.core.models import SolutionStatus, Subject, VerificationStatus


class HistoryEntry(BaseModel):
    """A lightweight row for history and library lists."""

    solution_id: str
    question_id: str
    created_at: datetime
    question: str
    subject: Subject | None = None
    topic: str | None = None
    answer: str
    status: SolutionStatus
    verification_status: VerificationStatus
    saved: bool = False
    source_type: str = "text"
