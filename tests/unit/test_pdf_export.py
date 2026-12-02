from __future__ import annotations

import sys

import pytest

from solvex.app.dependencies import build_services
from solvex.export.pdf import build_solution_html


def test_solution_report_contains_answer_working_and_verification() -> None:
    outcome = build_services().question_service.solve("2 + 2")
    report = build_solution_html(outcome)

    assert "<!doctype html>" in report
    assert "SOLVEX · Solution report" in report
    assert "<strong>4</strong>" in report
    assert "VERIFIED" in report or "Verified" in report
    assert "Question" in report


def test_solution_report_escapes_user_text_and_includes_sources() -> None:
    outcome = build_services().question_service.solve("2 + 2")
    outcome.question.raw_text = "<script>alert(1)</script>"
    outcome.solution.assumptions = ["<img src=x>"]
    outcome.solution.sources = ["<a href=x>source</a>"]

    report = build_solution_html(outcome)

    assert "&lt;script&gt;" in report
    assert "&lt;img" in report
    assert "&lt;a href=x&gt;" in report
    assert "<script>" not in report
    assert "<img src=x>" not in report


@pytest.mark.skipif(
    sys.platform != "win32",
    reason="Qt PDF printing integration is exercised by the Windows release build.",
)
def test_writes_a_real_pdf_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from solvex.export.pdf import write_solution_pdf

    application = QApplication.instance() or QApplication([])
    assert application is not None

    outcome = build_services().question_service.solve("2 + 2")
    output = tmp_path / "solution.pdf"
    write_solution_pdf(outcome, output)

    assert output.is_file()
    assert output.read_bytes().startswith(b"%PDF")
