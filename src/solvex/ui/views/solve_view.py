"""The primary Solve workspace."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThreadPool, Slot
from PySide6.QtGui import QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QProgressDialog,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from solvex.ai.service import AIExplainer
from solvex.core.models import AssistanceMode, SolveOutcome, Subject
from solvex.documents.models import ExtractedDocument
from solvex.documents.service import DocumentService
from solvex.services.question_service import QuestionService
from solvex.ui.components.solution_panel import SolutionPanel, _label
from solvex.ui.dialogs.document_review_dialog import DocumentReviewDialog
from solvex.ui.examples import EXAMPLE_QUESTIONS
from solvex.ui.workers.document_worker import DocumentWorker
from solvex.ui.workers.solve_worker import SolveWorker


class SolveView(QWidget):
    def __init__(
        self,
        service: QuestionService,
        default_mode: AssistanceMode,
        ai_explainer: AIExplainer | None = None,
    ) -> None:
        super().__init__()
        self._service = service
        self._document_service = DocumentService()
        self._thread_pool = QThreadPool.globalInstance()
        self._worker: SolveWorker | None = None
        self._document_worker: DocumentWorker | None = None
        self._document_progress: QProgressDialog | None = None
        self._document_cancelled = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 26)
        layout.setSpacing(16)

        title = _label("Solve a question", "PageTitle")
        subtitle = _label(
            "Mathematics, sciences, and source-attributed humanities references. "
            "Results are checked independently whenever a verifier exists.",
            "PageSubtitle",
        )
        layout.addWidget(title)
        layout.addWidget(subtitle)

        columns = QHBoxLayout()
        columns.setSpacing(20)

        input_column = QWidget()
        input_column.setFixedWidth(398)
        input_layout = QVBoxLayout(input_column)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(0)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(19, 18, 19, 18)
        card_layout.setSpacing(11)

        card_layout.addWidget(_label("YOUR QUESTION", "SectionLabel"))
        self._question_input = QPlainTextEdit()
        self._question_input.setObjectName("QuestionInput")
        self._question_input.setPlaceholderText(
            "Type a mathematics question…\n\nExamples:\n2/3 + 5/6\n3x - 7 = 11\nx² - 5x + 6 = 0"
        )
        self._question_input.setFixedHeight(142)
        self._question_input.setTabChangesFocus(True)
        card_layout.addWidget(self._question_input)

        import_row = QHBoxLayout()
        import_row.setSpacing(8)
        self._import_button = QPushButton("Import image or PDF")
        self._import_button.setObjectName("SecondaryButton")
        self._import_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._import_button.setToolTip(
            "Read a printed worksheet locally, then review the recognized text before solving."
        )
        self._import_button.clicked.connect(self._import_document)
        import_row.addWidget(self._import_button)
        import_row.addWidget(_label("Local OCR · review required", "SmallMuted"), 1)
        card_layout.addLayout(import_row)

        selectors = QHBoxLayout()
        selectors.setSpacing(12)

        subject_box = QVBoxLayout()
        subject_box.setSpacing(4)
        subject_box.addWidget(_label("SUBJECT", "FieldLabel"))
        self._subject_selector = QComboBox()
        self._subject_selector.addItem("Auto-detect", None)
        self._subject_selector.addItem("Mathematics", Subject.MATHEMATICS)
        self._subject_selector.addItem("Statistics", Subject.STATISTICS)
        self._subject_selector.addItem("Physics", Subject.PHYSICS)
        self._subject_selector.addItem("Chemistry", Subject.CHEMISTRY)
        self._subject_selector.addItem("Computer Science", Subject.COMPUTER_SCIENCE)
        self._subject_selector.addItem("Biology", Subject.BIOLOGY)
        self._subject_selector.addItem("History", Subject.HISTORY)
        self._subject_selector.addItem("Geography", Subject.GEOGRAPHY)
        self._subject_selector.addItem("Literature", Subject.LITERATURE)
        subject_box.addWidget(self._subject_selector)
        selectors.addLayout(subject_box, 1)

        mode_box = QVBoxLayout()
        mode_box.setSpacing(4)
        mode_box.addWidget(_label("MODE", "FieldLabel"))
        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        self._mode_group = QButtonGroup(self)
        self._learn_button = QPushButton("Learn")
        self._quick_button = QPushButton("Quick")
        self._check_button = QPushButton("Check")
        for index, button in enumerate(
            (self._learn_button, self._quick_button, self._check_button)
        ):
            button.setObjectName("ModeButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self._mode_group.addButton(button, index)
            mode_row.addWidget(button)
        self._learn_button.setToolTip("Full method, all working, assumptions, and checks.")
        self._quick_button.setToolTip("Answer, essential calculation, and verification.")
        self._check_button.setToolTip("Compare your final answer with the solved result.")
        mode_row.addStretch(1)
        mode_box.addLayout(mode_row)
        selectors.addLayout(mode_box, 1)
        card_layout.addLayout(selectors)

        self._attempt_container = QWidget()
        attempt_layout = QVBoxLayout(self._attempt_container)
        attempt_layout.setContentsMargins(0, 0, 0, 0)
        attempt_layout.setSpacing(5)
        attempt_layout.addWidget(_label("YOUR FINAL ANSWER", "FieldLabel"))
        self._attempt_input = QPlainTextEdit()
        self._attempt_input.setObjectName("QuestionInput")
        self._attempt_input.setPlaceholderText("x = 2 or 3")
        self._attempt_input.setFixedHeight(70)
        self._attempt_input.setTabChangesFocus(True)
        attempt_layout.addWidget(self._attempt_input)
        self._attempt_container.setVisible(False)
        card_layout.addWidget(self._attempt_container)

        self._solve_button = QPushButton("Solve question")
        self._solve_button.setObjectName("PrimaryButton")
        self._solve_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._solve_button.setMinimumHeight(40)
        self._solve_button.clicked.connect(self._start_solve)
        card_layout.addWidget(self._solve_button)

        self._progress_row = QWidget()
        progress_layout = QHBoxLayout(self._progress_row)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(8)
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(4)
        self._progress_label = _label("Working…", "SmallMuted")
        self._cancel_button = QPushButton("Cancel")
        self._cancel_button.setObjectName("SecondaryButton")
        self._cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_button.clicked.connect(self._cancel)
        progress_layout.addWidget(self._progress_label, 1)
        progress_layout.addWidget(self._cancel_button, 0)
        self._progress_row.setVisible(False)
        card_layout.addWidget(self._progress)
        card_layout.addWidget(self._progress_row)

        card_layout.addStretch(1)
        card_layout.addWidget(_label("EXAMPLES", "SectionLabel"))
        examples_grid = QGridLayout()
        examples_grid.setHorizontalSpacing(6)
        examples_grid.setVerticalSpacing(6)
        for index, example in enumerate(EXAMPLE_QUESTIONS):
            chip = QPushButton(example)
            chip.setObjectName("Chip")
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(lambda checked=False, value=example: self._use_example(value))
            examples_grid.addWidget(chip, index // 2, index % 2)
        card_layout.addLayout(examples_grid)

        hint = _label("Ctrl+Enter to solve · No network required", "SmallMuted")
        card_layout.addWidget(hint)

        input_layout.addWidget(card)
        input_layout.addStretch(1)
        columns.addWidget(input_column, 0)

        self._panel = SolutionPanel(ai_explainer)
        columns.addWidget(self._panel, 1)
        layout.addLayout(columns, 1)

        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        shortcut.activated.connect(self._start_solve)
        self._mode_group.buttonClicked.connect(self._mode_changed)

        self.set_default_mode(default_mode)

    def _selected_mode(self) -> AssistanceMode:
        if self._check_button.isChecked():
            return AssistanceMode.CHECK
        if self._quick_button.isChecked():
            return AssistanceMode.QUICK
        return AssistanceMode.LEARN

    def _mode_changed(self, _button=None) -> None:
        checking = self._check_button.isChecked()
        self._attempt_container.setVisible(checking)
        self._solve_button.setText(self._idle_action_text())
        if checking:
            self._attempt_input.setFocus()

    def _idle_action_text(self) -> str:
        return "Check my answer" if self._check_button.isChecked() else "Solve question"

    def set_default_mode(self, mode: AssistanceMode) -> None:
        if mode is AssistanceMode.QUICK:
            self._quick_button.setChecked(True)
        else:
            self._learn_button.setChecked(True)
        self._mode_changed()

    def set_question(self, text: str) -> None:
        self._question_input.setPlainText(text)
        self._question_input.setFocus()

    def _use_example(self, text: str) -> None:
        self.set_question(text)
        self._question_input.moveCursor(QTextCursor.MoveOperation.End)

    def start_solve(self) -> None:
        self._start_solve()

    @Slot()
    def _start_solve(self) -> None:
        if self._worker is not None or self._document_worker is not None:
            return
        text = self._question_input.toPlainText().strip()
        if not text:
            self._question_input.setFocus()
            return

        mode = self._selected_mode()
        attempt = self._attempt_input.toPlainText().strip()
        if mode is AssistanceMode.CHECK and not attempt:
            self._attempt_input.setFocus()
            return

        subject = self._subject_selector.currentData()
        if not isinstance(subject, Subject):
            subject = None

        self._panel.show_loading()
        self._set_busy(True)

        worker = SolveWorker(self._service, text, mode, subject, attempt)
        worker.signals.finished.connect(self._on_finished)
        worker.signals.failed.connect(self._on_failed)
        worker.signals.cancelled.connect(self._on_cancelled)
        self._worker = worker
        self._thread_pool.start(worker)

    @Slot(object)
    def _on_finished(self, outcome: SolveOutcome) -> None:
        self._worker = None
        self._set_busy(False)
        self._panel.show_outcome(outcome)

    @Slot(str)
    def _on_failed(self, message: str) -> None:
        self._worker = None
        self._set_busy(False)
        self._panel.show_error(message)

    @Slot()
    def _on_cancelled(self) -> None:
        self._worker = None
        self._set_busy(False)
        self._panel.show_cancelled()

    @Slot()
    def _cancel(self) -> None:
        if self._worker is None:
            return
        self._worker.cancel()
        self._cancel_button.setEnabled(False)
        self._progress_label.setText("Cancelling…")

    @Slot()
    def _import_document(self) -> None:
        if self._worker is not None or self._document_worker is not None:
            return
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open a worksheet or PDF",
            "",
            "Worksheets (*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff *.pdf);;All files (*)",
        )
        if not filename:
            return

        self._document_cancelled = False
        self._document_progress = QProgressDialog(
            "Reading the document and recognizing text locally…",
            "Cancel",
            0,
            0,
            self,
        )
        self._document_progress.setWindowTitle("Import worksheet")
        self._document_progress.setWindowModality(Qt.WindowModality.WindowModal)
        self._document_progress.setMinimumDuration(0)
        self._document_progress.setAutoClose(False)
        self._document_progress.canceled.connect(self._cancel_document)

        worker = DocumentWorker(self._document_service, Path(filename))
        worker.signals.finished.connect(self._on_document_finished)
        worker.signals.failed.connect(self._on_document_failed)
        worker.signals.cancelled.connect(self._on_document_cancelled)
        self._document_worker = worker
        self._solve_button.setEnabled(False)
        self._import_button.setEnabled(False)
        self._document_progress.show()
        self._thread_pool.start(worker)

    @Slot()
    def _cancel_document(self) -> None:
        self._document_cancelled = True
        if self._document_worker is not None:
            self._document_worker.cancel()
        self._close_document_progress()
        self._reset_import_controls()

    def _close_document_progress(self) -> None:
        if self._document_progress is not None:
            self._document_progress.close()
            self._document_progress.deleteLater()
            self._document_progress = None

    def _reset_import_controls(self) -> None:
        self._document_worker = None
        self._import_button.setEnabled(True)
        self._solve_button.setEnabled(self._worker is None)

    @Slot(object)
    def _on_document_finished(self, document: ExtractedDocument) -> None:
        self._close_document_progress()
        cancelled = self._document_cancelled
        self._reset_import_controls()
        if cancelled:
            return
        dialog = DocumentReviewDialog(document, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        text = dialog.reviewed_text()
        if text:
            self._question_input.setPlainText(text)
            self._question_input.setFocus()

    @Slot(str)
    def _on_document_failed(self, message: str) -> None:
        self._close_document_progress()
        self._reset_import_controls()
        QMessageBox.warning(self, "Could not read document", message)

    @Slot()
    def _on_document_cancelled(self) -> None:
        self._close_document_progress()
        self._reset_import_controls()

    def _set_busy(self, busy: bool) -> None:
        self._solve_button.setEnabled(not busy)
        self._solve_button.setText("Working…" if busy else self._idle_action_text())
        self._import_button.setEnabled(not busy and self._document_worker is None)
        self._attempt_input.setEnabled(not busy)
        self._progress_row.setVisible(busy)
        self._progress_label.setText("Parsing, solving, and verifying…")
        self._cancel_button.setEnabled(busy)
        if busy:
            self._progress.setRange(0, 0)
            self._progress.setVisible(True)
        else:
            self._progress.setVisible(False)

    def cancel_active_request(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
        if self._document_worker is not None:
            self._document_worker.cancel()
