"""Small, explicit SQLite migration chain.

The schema version lives in ``PRAGMA user_version``. Each migration is applied exactly
once, inside a transaction.
"""

from __future__ import annotations

import sqlite3

MIGRATIONS: tuple[str, ...] = (
    """
    CREATE TABLE questions (
        id TEXT PRIMARY KEY,
        created_at TEXT NOT NULL,
        raw_text TEXT NOT NULL,
        normalized_text TEXT NOT NULL,
        language TEXT NOT NULL,
        subject TEXT,
        topic TEXT,
        problem_type TEXT,
        source_type TEXT NOT NULL DEFAULT 'text',
        source_meta_json TEXT NOT NULL DEFAULT '{}'
    );

    CREATE TABLE solutions (
        id TEXT PRIMARY KEY,
        question_id TEXT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
        engine_id TEXT NOT NULL,
        status TEXT NOT NULL,
        final_answer TEXT NOT NULL,
        verification_status TEXT NOT NULL,
        outcome_json TEXT NOT NULL,
        saved INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    );

    CREATE INDEX idx_solutions_created_at ON solutions(created_at DESC);
    CREATE INDEX idx_solutions_saved ON solutions(saved, created_at DESC);

    CREATE TABLE attachments (
        id TEXT PRIMARY KEY,
        question_id TEXT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
        original_filename TEXT NOT NULL,
        stored_path TEXT NOT NULL,
        file_type TEXT NOT NULL,
        checksum TEXT NOT NULL,
        created_at TEXT NOT NULL
    );

    CREATE INDEX idx_attachments_question ON attachments(question_id);

    CREATE TABLE practice_sessions (
        id TEXT PRIMARY KEY,
        subject TEXT NOT NULL,
        topic TEXT NOT NULL,
        difficulty TEXT NOT NULL,
        created_at TEXT NOT NULL
    );

    CREATE TABLE practice_answers (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL REFERENCES practice_sessions(id) ON DELETE CASCADE,
        question_data TEXT NOT NULL,
        user_answer TEXT NOT NULL,
        evaluation_data TEXT NOT NULL,
        correct INTEGER NOT NULL,
        created_at TEXT NOT NULL
    );

    CREATE INDEX idx_practice_answers_session ON practice_answers(session_id);
    """,
)


def current_version(connection: sqlite3.Connection) -> int:
    return int(connection.execute("PRAGMA user_version").fetchone()[0])


def migrate(connection: sqlite3.Connection) -> int:
    """Apply pending migrations and return the resulting schema version."""

    version = current_version(connection)
    for target_version in range(version + 1, len(MIGRATIONS) + 1):
        script = MIGRATIONS[target_version - 1]
        try:
            connection.executescript(
                "BEGIN;\n" + script + f"\nPRAGMA user_version = {target_version}; COMMIT;"
            )
        except sqlite3.Error:
            connection.rollback()
            raise
    return current_version(connection)
