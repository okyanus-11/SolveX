"""SQLite repositories for solved questions and future practice records."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from solvex.core.models import SolutionStatus, SolveOutcome, Subject, VerificationStatus
from solvex.database.migrations import migrate
from solvex.database.models import HistoryEntry

logger = logging.getLogger(__name__)


class HistoryRepository:
    """Persist typed solve outcomes without storing attachments as database blobs."""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            migrate(connection)

    @property
    def path(self) -> Path:
        return self._path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self._path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def save_outcome(
        self,
        outcome: SolveOutcome,
        *,
        source_type: str = "text",
        saved: bool = False,
    ) -> str:
        """Insert or update the outcome. Returns the solution id."""

        question = outcome.question
        solution = outcome.solution
        created_at = datetime.now(UTC).isoformat()
        payload = outcome.model_dump_json()

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO questions (
                    id, created_at, raw_text, normalized_text, language, subject,
                    topic, problem_type, source_type
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    raw_text = excluded.raw_text,
                    normalized_text = excluded.normalized_text,
                    language = excluded.language,
                    subject = excluded.subject,
                    topic = excluded.topic,
                    problem_type = excluded.problem_type,
                    source_type = excluded.source_type
                """,
                (
                    question.id,
                    created_at,
                    question.raw_text,
                    question.normalized_text,
                    question.language,
                    question.subject.value if question.subject else None,
                    question.topic,
                    question.problem_type.value if question.problem_type else None,
                    source_type,
                ),
            )
            connection.execute(
                """
                INSERT INTO solutions (
                    id, question_id, engine_id, status, final_answer,
                    verification_status, outcome_json, saved, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    final_answer = excluded.final_answer,
                    verification_status = excluded.verification_status,
                    outcome_json = excluded.outcome_json,
                    saved = MAX(solutions.saved, excluded.saved)
                """,
                (
                    solution.id,
                    question.id,
                    solution.engine_id,
                    solution.status.value,
                    solution.final_answer.display,
                    solution.verification.status.value,
                    payload,
                    int(saved),
                    created_at,
                ),
            )
        return solution.id

    def list_entries(
        self, *, saved_only: bool = False, limit: int = 100, offset: int = 0
    ) -> list[HistoryEntry]:
        where = "WHERE s.saved = 1" if saved_only else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT s.id AS solution_id, s.question_id, s.created_at,
                       q.raw_text AS question, q.subject, q.topic,
                       s.final_answer AS answer, s.status,
                       s.verification_status, s.saved, q.source_type
                FROM solutions s
                JOIN questions q ON q.id = s.question_id
                {where}
                ORDER BY s.created_at DESC
                LIMIT ? OFFSET ?
                """,
                (max(1, min(limit, 500)), max(0, offset)),
            ).fetchall()

        entries: list[HistoryEntry] = []
        for row in rows:
            subject = Subject(row["subject"]) if row["subject"] else None
            entries.append(
                HistoryEntry(
                    solution_id=row["solution_id"],
                    question_id=row["question_id"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    question=row["question"],
                    subject=subject,
                    topic=row["topic"],
                    answer=row["answer"],
                    status=SolutionStatus(row["status"]),
                    verification_status=VerificationStatus(row["verification_status"]),
                    saved=bool(row["saved"]),
                    source_type=row["source_type"],
                )
            )
        return entries

    def load_outcome(self, solution_id: str) -> SolveOutcome | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT outcome_json FROM solutions WHERE id = ?", (solution_id,)
            ).fetchone()
        if row is None:
            return None
        try:
            return SolveOutcome.model_validate_json(row["outcome_json"])
        except Exception:
            logger.exception("Stored solution %s could not be deserialized", solution_id)
            return None

    def set_saved(self, solution_id: str, saved: bool) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE solutions SET saved = ? WHERE id = ?",
                (int(saved), solution_id),
            )

    def delete(self, solution_id: str) -> None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT question_id FROM solutions WHERE id = ?", (solution_id,)
            ).fetchone()
            if row is None:
                return
            connection.execute("DELETE FROM solutions WHERE id = ?", (solution_id,))
            connection.execute(
                "DELETE FROM questions WHERE id = ? AND NOT EXISTS "
                "(SELECT 1 FROM solutions WHERE question_id = ?)",
                (row["question_id"], row["question_id"]),
            )

    def clear(self) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM solutions")
            connection.execute("DELETE FROM questions")

    def count(self) -> int:
        with self._connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS count FROM solutions").fetchone()
        return int(row["count"])

    # Practice records are written by a later milestone; the schema is ready.
    def record_practice_answer(
        self,
        *,
        subject: str,
        topic: str,
        difficulty: str,
        question_data: str,
        user_answer: str,
        evaluation_data: str,
        correct: bool,
    ) -> str:
        session_id = uuid4().hex
        answer_id = uuid4().hex
        created_at = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO practice_sessions (id, subject, topic, difficulty, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (session_id, subject, topic, difficulty, created_at),
            )
            connection.execute(
                """
                INSERT INTO practice_answers (
                    id, session_id, question_data, user_answer, evaluation_data,
                    correct, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    answer_id,
                    session_id,
                    question_data,
                    user_answer,
                    evaluation_data,
                    int(correct),
                    created_at,
                ),
            )
        return answer_id
