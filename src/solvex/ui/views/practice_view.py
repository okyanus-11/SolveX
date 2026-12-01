"""Exam Prep: generated practice questions checked by the real solver."""

from __future__ import annotations

import contextlib

from PySide6.QtCore import Qt, QThreadPool, Slot
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from solvex.core.models import AssistanceMode, CheckVerdict, SolveOutcome, Subject
from solvex.database.repositories import HistoryRepository
from solvex.services.practice import (
    PRACTICE_DIFFICULTIES,
    PRACTICE_TOPICS,
    PracticeGenerator,
    PracticeQuestion,
)
from solvex.services.question_service import QuestionService
from solvex.ui.components.solution_panel import SolutionPanel, _label
from solvex.ui.workers.solve_worker import SolveWorker


class PracticeView(QWidget):
    """A small practice loop: generate, answer, check, repeat."""

    def __init__(
        self,
        service: QuestionService,
        history: HistoryRepository | None,
    ) -> None:
        super().__init__()
        self._service = service
        self._history = history
        self._generator = PracticeGenerator()
        self._thread_pool = QThreadPool.globalInstance()
        self._worker: SolveWorker | None = None
        self._current: PracticeQuestion | None = None
        self._attempt = ""
        self._score = 0
        self._attempted = 0
        self._answered = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 26)
        layout.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(3)
        title_box.addWidget(_label("Exam Prep", "PageTitle"))
        title_box.addWidget(
            _label(
                "Practise with generated questions. Every answer is checked by the same "
                "solver and verifier used in Solve.",
                "PageSubtitle",
            )
        )
        header.addLayout(title_box, 1)
        self._score_label = _label("0 / 0 correct", "SmallMuted")
        header.addWidget(self._score_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        controls = QFrame()
        controls.setObjectName("Card")
        controls_layout = QHBoxLayout(controls)
        controls_layout.setContentsMargins(16, 12, 16, 12)
        controls_layout.setSpacing(10)
        controls_layout.addWidget(_label("TOPIC", "FieldLabel"))
        self._topic_combo = QComboBox()
        self._topic_combo.addItems(PRACTICE_TOPICS)
        controls_layout.addWidget(self._topic_combo, 1)
        controls_layout.addWidget(_label("DIFFICULTY", "FieldLabel"))
        self._difficulty_combo = QComboBox()
        self._difficulty_combo.addItems(PRACTICE_DIFFICULTIES)
        controls_layout.addWidget(self._difficulty_combo)
        new_button = QPushButton("New question")
        new_button.setObjectName("SecondaryButton")
        new_button.setCursor(Qt.CursorShape.PointingHandCursor)
        new_button.clicked.connect(self._new_question)
        controls_layout.addWidget(new_button)
        layout.addWidget(controls)

        columns = QHBoxLayout()
        columns.setSpacing(18)

        left = QFrame()
        left.setObjectName("Card")
        left.setFixedWidth(430)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(20, 18, 20, 18)
        left_layout.setSpacing(11)
        left_layout.addWidget(_label("QUESTION", "SectionLabel"))
        self._prompt_label = _label("", "CardTitle")
        self._prompt_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        left_layout.addWidget(self._prompt_label)
        left_layout.addWidget(_label("YOUR FINAL ANSWER", "FieldLabel"))
        self._answer_input = QPlainTextEdit()
        self._answer_input.setObjectName("QuestionInput")
        self._answer_input.setPlaceholderText("Type your final answer, for example x = 2 or 3")
        self._answer_input.setFixedHeight(92)
        self._answer_input.setTabChangesFocus(True)
        left_layout.addWidget(self._answer_input)
        self._check_button = QPushButton("Check answer")
        self._check_button.setObjectName("PrimaryButton")
        self._check_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._check_button.setMinimumHeight(38)
        self._check_button.clicked.connect(self._check_answer)
        left_layout.addWidget(self._check_button)
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(4)
        self._progress.setVisible(False)
        left_layout.addWidget(self._progress)
        left_layout.addWidget(
            _label(
                "Practice checks the final answer only. It does not grade your method.",
                "SmallMuted",
            )
        )
        left_layout.addStretch(1)
        columns.addWidget(left, 0)

        self._panel = SolutionPanel()
        columns.addWidget(self._panel, 1)
        layout.addLayout(columns, 1)

        self._topic_combo.currentIndexChanged.connect(self._new_question)
        self._difficulty_combo.currentIndexChanged.connect(self._new_question)
        self._new_question()

    def _new_question(self, _index=None) -> None:
        if self._worker is not None:
            return
        topic = self._topic_combo.currentText()
        difficulty = self._difficulty_combo.currentText()
        self._current = self._generator.generate(topic, difficulty)
        self._prompt_label.setText(self._current.prompt)
        self._answer_input.clear()
        self._answer_input.setReadOnly(False)
        self._answered = False
        self._check_button.setEnabled(True)
        self._check_button.setText("Check answer")
        self._panel.show_empty()
        self._answer_input.setFocus()

    def _check_answer(self) -> None:
        if self._worker is not None or self._current is None or self._answered:
            return
        attempt = self._answer_input.toPlainText().strip()
        if not attempt:
            self._answer_input.setFocus()
            return
        self._attempt = attempt
        self._set_busy(True)
        self._panel.show_loading()
        worker = SolveWorker(
            self._service,
            self._current.prompt,
            AssistanceMode.CHECK,
            Subject.MATHEMATICS,
            attempt,
        )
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
        self._answered = True
        self._attempted += 1
        self._answer_input.setReadOnly(True)
        self._check_button.setEnabled(False)
        self._check_button.setText("Answer checked")
        correct = outcome.check is not None and outcome.check.verdict is CheckVerdict.CORRECT
        if correct:
            self._score += 1
        self._score_label.setText(f"{self._score} / {self._attempted} correct")
        if self._history is not None and self._current is not None:
            with contextlib.suppress(Exception):
                self._history.record_practice_answer(
                    subject=Subject.MATHEMATICS.value,
                    topic=self._current.topic,
                    difficulty=self._current.difficulty,
                    question_data=self._current.prompt,
                    user_answer=self._attempt,
                    evaluation_data=(
                        outcome.check.model_dump_json() if outcome.check is not None else "{}"
                    ),
                    correct=correct,
                )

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

    def _set_busy(self, busy: bool) -> None:
        self._check_button.setEnabled(not busy and not self._answered)
        self._check_button.setText("Checking…" if busy else "Check answer")
        self._progress.setVisible(busy)
        self._topic_combo.setEnabled(not busy)
        self._difficulty_combo.setEnabled(not busy)
        self._answer_input.setEnabled(not busy)

    def cancel_active_request(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
