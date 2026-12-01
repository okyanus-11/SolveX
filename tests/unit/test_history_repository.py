from __future__ import annotations

from pathlib import Path

from solvex.app.dependencies import build_services
from solvex.database.repositories import HistoryRepository


def _solve(tmp_path: Path):
    services = build_services(database_path=tmp_path / "history.sqlite3")
    outcome = services.question_service.solve("x^2 - 5x + 6 = 0")
    return services, outcome


def test_saving_and_loading_outcome(tmp_path: Path) -> None:
    services, outcome = _solve(tmp_path)
    entries = services.history.list_entries()
    assert len(entries) == 1
    assert entries[0].question == "x^2 - 5x + 6 = 0"
    assert entries[0].answer == outcome.solution.final_answer.display
    loaded = services.history.load_outcome(outcome.solution.id)
    assert loaded is not None
    assert loaded.solution.verification.status.value == "verified"


def test_library_filter_and_saved_toggle(tmp_path: Path) -> None:
    services, outcome = _solve(tmp_path)
    assert services.history.list_entries(saved_only=True) == []
    services.history.set_saved(outcome.solution.id, True)
    saved = services.history.list_entries(saved_only=True)
    assert len(saved) == 1
    assert saved[0].saved is True
    services.history.set_saved(outcome.solution.id, False)
    assert services.history.list_entries(saved_only=True) == []


def test_delete_and_clear(tmp_path: Path) -> None:
    services, outcome = _solve(tmp_path)
    services.history.delete(outcome.solution.id)
    assert services.history.count() == 0
    services.question_service.solve("2 + 2")
    assert services.history.count() == 1
    services.history.clear()
    assert services.history.count() == 0


def test_schema_version_is_current(tmp_path: Path) -> None:
    path = tmp_path / "db.sqlite3"
    repository = HistoryRepository(path)
    import sqlite3

    connection = sqlite3.connect(path)
    try:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
    finally:
        connection.close()
    assert version >= 1
    assert repository.count() == 0
