"""Structured rendering of a solve outcome."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtGui import QGuiApplication, QTextDocument
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from solvex.ai.service import AIExplainer
from solvex.core.models import (
    CheckOutcome,
    ExplanationStep,
    ProblemType,
    SolutionStatus,
    SolveOutcome,
    VerificationStatus,
)
from solvex.export.pdf import build_solution_html
from solvex.plotting import is_graphable
from solvex.ui.dialogs.graph_dialog import FunctionPlotDialog
from solvex.ui.workers.ai_worker import AIWorker

_STATUS_PILL = {
    SolutionStatus.SUCCESS: ("Solved", "PillSuccess"),
    SolutionStatus.PARTIAL: ("Partially solved", "PillWarning"),
    SolutionStatus.FAILED: ("Failed", "PillDanger"),
    SolutionStatus.UNSUPPORTED: ("Unsupported", "PillNeutral"),
}

_VERIFICATION_PILL = {
    VerificationStatus.VERIFIED: ("✓ Verified", "PillSuccess"),
    VerificationStatus.PARTIAL: ("◐ Partially verified", "PillWarning"),
    VerificationStatus.UNVERIFIED: ("○ Not independently verified", "PillNeutral"),
    VerificationStatus.FAILED: ("✕ Verification failed", "PillDanger"),
    VerificationStatus.UNSUPPORTED: ("— Verification unavailable", "PillNeutral"),
}

_CHECK_ICON = {
    CheckOutcome.PASS: ("✓", "CheckPass"),
    CheckOutcome.FAIL: ("✕", "CheckFail"),
    CheckOutcome.WARN: ("!", "CheckWarn"),
    CheckOutcome.SKIP: ("-", "CheckSkip"),
}


def _clear_layout(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item is None:
            continue
        widget = item.widget()
        child_layout = item.layout()
        if widget is not None:
            widget.deleteLater()
        elif child_layout is not None:
            _clear_layout(child_layout)


def _label(
    text: str,
    object_name: str | None = None,
    *,
    wrap: bool = True,
    selectable: bool = False,
) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(wrap)
    label.setTextFormat(Qt.TextFormat.PlainText)
    if object_name:
        label.setObjectName(object_name)
    if selectable:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def _card() -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("Card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(11)
    return frame, layout


def _pill(text: str, object_name: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


class SolutionPanel(QWidget):
    """The right-hand solution area. It renders only facts from the outcome."""

    def __init__(self, ai_explainer: AIExplainer | None = None) -> None:
        super().__init__()
        self._ai_explainer = ai_explainer
        self._ai_worker: AIWorker | None = None
        self._ai_card: QFrame | None = None
        self._outcome_id: str | None = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._content = QWidget()
        self._content.setObjectName("View")
        self._layout = QVBoxLayout(self._content)
        self._layout.setContentsMargins(0, 0, 8, 0)
        self._layout.setSpacing(14)
        self._scroll.setWidget(self._content)
        outer.addWidget(self._scroll)

        self.show_empty()

    def _reset(self) -> None:
        _clear_layout(self._layout)
        self._scroll.verticalScrollBar().setValue(0)

    def _finish(self) -> None:
        self._layout.addStretch(1)

    def show_empty(self) -> None:
        self._outcome_id = None
        self._ai_card = None
        self._reset()
        self._layout.addStretch(1)
        card, layout = _card()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(8)

        symbol = _label("∑", "EmptySymbol", wrap=False)
        symbol.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = _label("Your solution will appear here", "CardTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body = _label(
            "SOLVEX will show its method, the final answer, and how the result was "
            "checked. Start with a typed mathematics question.",
            "Muted",
        )
        body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(symbol)
        layout.addWidget(title)
        layout.addWidget(body)
        self._layout.addWidget(card)
        self._layout.addStretch(1)

    def show_loading(self) -> None:
        self._reset()
        card, layout = _card()
        title = _label("Working through your question", "CardTitle")
        body = _label(
            "Parsing the problem, selecting a method, solving, and checking the result. "
            "The interface stays responsive while this runs.",
            "Muted",
        )
        progress = QProgressBar()
        progress.setRange(0, 0)
        progress.setTextVisible(False)
        progress.setFixedHeight(4)
        layout.addWidget(title)
        layout.addWidget(body)
        layout.addSpacing(4)
        layout.addWidget(progress)
        self._layout.addWidget(card)
        self._finish()

    def show_error(self, message: str) -> None:
        self._reset()
        card = QFrame()
        card.setObjectName("WarningCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(8)
        layout.addWidget(_label("SOLVEX could not finish", "CardTitle"))
        layout.addWidget(_label(message, "Muted"))
        self._layout.addWidget(card)
        self._finish()

    def show_cancelled(self) -> None:
        self._reset()
        card, layout = _card()
        layout.addWidget(_label("Solve cancelled", "CardTitle"))
        layout.addWidget(
            _label(
                "No result was produced. You can edit the question and try again.",
                "Muted",
            )
        )
        self._layout.addWidget(card)
        self._finish()

    def show_outcome(self, outcome: SolveOutcome) -> None:
        self._reset()
        self._outcome_id = outcome.question.id
        self._ai_card = None
        solution = outcome.solution
        question = outcome.question
        explanation = outcome.explanation

        header = QHBoxLayout()
        header.setSpacing(12)
        header_text = QVBoxLayout()
        header_text.setSpacing(3)
        headline = _label(explanation.headline, "ResultHeadline")
        meta_parts: list[str] = []
        if question.subject is not None:
            meta_parts.append(question.subject.label)
        if question.topic:
            meta_parts.append(question.topic)
        meta_parts.append(f"{explanation.mode.label} mode")
        meta = _label(" · ".join(meta_parts), "SmallMuted")
        header_text.addWidget(headline)
        header_text.addWidget(meta)
        header.addLayout(header_text, 1)

        if solution.verification.status is VerificationStatus.FAILED:
            status_text, status_pill_name = "Verification failed", "PillDanger"
        else:
            status_text, status_pill_name = _STATUS_PILL[solution.status]
        header.addWidget(
            _pill(status_text, status_pill_name),
            0,
            Qt.AlignmentFlag.AlignTop,
        )
        self._layout.addLayout(header)

        if explanation.summary:
            self._layout.addWidget(_label(explanation.summary, "Muted"))

        self._add_answer_card(outcome)
        self._add_verification_card(outcome)

        assumptions_already_shown = any(
            section.title == "Assumptions" for section in explanation.sections
        )

        for section in explanation.sections:
            if not section.body and not section.steps:
                continue
            card, layout = _card()
            layout.addWidget(_label(section.title, "CardTitle"))
            if section.body:
                body = _label(section.body, "Muted", selectable=True)
                layout.addWidget(body)
            if section.steps:
                for index, step in enumerate(section.steps, start=1):
                    self._add_step(layout, index, step)
            self._layout.addWidget(card)

        if solution.assumptions and not assumptions_already_shown:
            card = QFrame()
            card.setObjectName("NoticeCard")
            layout = QVBoxLayout(card)
            layout.setContentsMargins(16, 14, 16, 14)
            layout.setSpacing(6)
            layout.addWidget(_label("ASSUMPTIONS", "SectionLabel"))
            layout.addWidget(
                _label(
                    "\n".join(f"• {item}" for item in solution.assumptions),
                    "Muted",
                )
            )
            self._layout.addWidget(card)

        if solution.warnings:
            card = QFrame()
            card.setObjectName("WarningCard")
            layout = QVBoxLayout(card)
            layout.setContentsMargins(16, 14, 16, 14)
            layout.setSpacing(6)
            layout.addWidget(_label("WARNINGS", "SectionLabel"))
            layout.addWidget(_label("\n".join(f"• {item}" for item in solution.warnings), "Muted"))
            self._layout.addWidget(card)

        source_question = question.raw_text.strip()
        if source_question:
            card, layout = _card()
            layout.addWidget(_label("ORIGINAL QUESTION", "SectionLabel"))
            layout.addWidget(_label(source_question, "Muted", selectable=True))
            self._layout.addWidget(card)

        self._finish()

    def _add_answer_card(self, outcome: SolveOutcome) -> None:
        answer_card = QFrame()
        answer_card.setObjectName("AnswerCard")
        layout = QVBoxLayout(answer_card)
        layout.setContentsMargins(20, 16, 20, 18)
        layout.setSpacing(9)

        top = QHBoxLayout()
        top.addWidget(_label("FINAL ANSWER", "SectionLabel"), 1)
        copy_button = QPushButton("Copy answer")
        copy_button.setObjectName("SecondaryButton")
        copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_button.clicked.connect(
            lambda: QGuiApplication.clipboard().setText(outcome.solution.final_answer.display)
        )
        top.addWidget(copy_button, 0, Qt.AlignmentFlag.AlignRight)
        export_button = QPushButton("Export PDF")
        export_button.setObjectName("SecondaryButton")
        export_button.setCursor(Qt.CursorShape.PointingHandCursor)
        export_button.clicked.connect(lambda: self._export_pdf(outcome))
        top.addWidget(export_button, 0, Qt.AlignmentFlag.AlignRight)
        if outcome.question.problem_type is ProblemType.EXPRESSION and is_graphable(
            outcome.question.normalized_text
        ):
            graph_button = QPushButton("Plot function")
            graph_button.setObjectName("SecondaryButton")
            graph_button.setCursor(Qt.CursorShape.PointingHandCursor)
            graph_button.clicked.connect(lambda: self._show_graph(outcome))
            top.addWidget(graph_button, 0, Qt.AlignmentFlag.AlignRight)
        if self._ai_explainer is not None and self._ai_explainer.available:
            ai_button = QPushButton("Explain with AI")
            ai_button.setObjectName("SecondaryButton")
            ai_button.setCursor(Qt.CursorShape.PointingHandCursor)
            ai_button.setToolTip(
                "Sends this question to the configured AI endpoint. The solver answer "
                "stays authoritative."
            )
            ai_button.clicked.connect(lambda: self._request_ai(outcome, ai_button))
            top.addWidget(ai_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addLayout(top)
        layout.addWidget(
            _label(outcome.solution.final_answer.display, "FinalAnswer", selectable=True)
        )
        self._layout.addWidget(answer_card)

    def _show_graph(self, outcome: SolveOutcome) -> None:
        try:
            dialog = FunctionPlotDialog(outcome.question.normalized_text, self)
            dialog.exec()
        except Exception as exc:
            QMessageBox.warning(self, "SOLVEX", f"The function could not be plotted: {exc}")

    def _export_pdf(self, outcome: SolveOutcome) -> None:
        path, _selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export solution as PDF",
            "SOLVEX-solution.pdf",
            "PDF files (*.pdf)",
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            printer.setOutputFileName(path)
            document = QTextDocument(self)
            document.setHtml(build_solution_html(outcome))
            document.print_(printer)
            output = Path(path)
            if not output.is_file() or output.stat().st_size == 0:
                raise OSError("The PDF file was not created.")
        except Exception as exc:
            QMessageBox.warning(
                self,
                "SOLVEX",
                f"The PDF report could not be created: {exc}",
            )
            return
        QMessageBox.information(self, "SOLVEX", f"Solution exported to:\\n{path}")

    def _request_ai(self, outcome: SolveOutcome, button: QPushButton) -> None:
        if self._ai_explainer is None or not self._ai_explainer.available:
            return
        button.setEnabled(False)
        button.setText("Asking AI…")
        worker = AIWorker(self._ai_explainer, outcome)
        worker.signals.finished.connect(
            lambda text, model: self._ai_finished(outcome.question.id, text, model, button)
        )
        worker.signals.failed.connect(
            lambda message: self._ai_failed(outcome.question.id, message, button)
        )
        self._ai_worker = worker
        QThreadPool.globalInstance().start(worker)

    def _ai_finished(self, outcome_id: str, text: str, model: str, button: QPushButton) -> None:
        button.setText("Explain with AI")
        button.setEnabled(True)
        if self._outcome_id != outcome_id or not self.isVisible():
            return
        if self._ai_card is not None:
            self._ai_card.deleteLater()
        card, layout = _card()
        layout.addWidget(_label("AI EXPLANATION · NOT VERIFIED", "SectionLabel"))
        layout.addWidget(_label(text, "Muted", selectable=True))
        layout.addWidget(
            _label(
                f"Generated by {model} through the configured endpoint. This text is "
                "supplementary and is not part of the solver's verification result.",
                "SmallMuted",
            )
        )
        self._ai_card = card
        self._layout.insertWidget(self._layout.count() - 1, card)

    def _ai_failed(self, outcome_id: str, message: str, button: QPushButton) -> None:
        button.setText("Explain with AI")
        button.setEnabled(True)
        if self._outcome_id != outcome_id or not self.isVisible():
            return
        card = QFrame()
        card.setObjectName("WarningCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)
        layout.addWidget(_label("AI EXPLANATION UNAVAILABLE", "SectionLabel"))
        layout.addWidget(_label(message, "Muted"))
        if self._ai_card is not None:
            self._ai_card.deleteLater()
        self._ai_card = card
        self._layout.insertWidget(self._layout.count() - 1, card)

    def _add_verification_card(self, outcome: SolveOutcome) -> None:
        verification = outcome.solution.verification
        card, layout = _card()
        top = QHBoxLayout()
        top.addWidget(_label("VERIFICATION", "SectionLabel"), 1)
        pill_text, pill_name = _VERIFICATION_PILL[verification.status]
        top.addWidget(_pill(pill_text, pill_name), 0, Qt.AlignmentFlag.AlignRight)
        layout.addLayout(top)

        if verification.method:
            layout.addWidget(_label(verification.method, "SmallMuted"))

        for note in verification.notes:
            layout.addWidget(_label(note, "SmallMuted"))

        if verification.status is VerificationStatus.FAILED:
            layout.addWidget(
                _label(
                    "An independent check did not pass. Review the details below before "
                    "using this answer.",
                    "Muted",
                )
            )

        for check in verification.checks:
            icon, icon_name = _CHECK_ICON[check.outcome]
            row = QHBoxLayout()
            row.setSpacing(9)
            icon_label = _label(icon, icon_name, wrap=False)
            row.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
            check_text = QVBoxLayout()
            check_text.setSpacing(1)
            check_text.addWidget(_label(check.name, "StepTitle"))
            if check.detail:
                check_text.addWidget(_label(check.detail, "SmallMuted"))
            row.addLayout(check_text, 1)
            layout.addLayout(row)

        self._layout.addWidget(card)

    def _add_step(self, layout: QVBoxLayout, number: int, step: ExplanationStep) -> None:
        row = QHBoxLayout()
        row.setSpacing(11)
        number_label = QLabel(str(number))
        number_label.setObjectName("StepNumber")
        number_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        number_label.setFixedSize(26, 26)
        row.addWidget(number_label, 0, Qt.AlignmentFlag.AlignTop)

        text = QVBoxLayout()
        text.setSpacing(4)
        text.addWidget(_label(step.title, "StepTitle"))
        if step.detail:
            text.addWidget(_label(step.detail, "StepDetail"))
        if step.expression:
            expression = _label(step.expression, "Expression", selectable=True)
            text.addWidget(expression)
        row.addLayout(text, 1)
        layout.addLayout(row)
