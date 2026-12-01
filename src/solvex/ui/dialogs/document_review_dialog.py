"""Review extracted document text before it is allowed into the solver."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from solvex.documents.models import ExtractedDocument


def _label(text: str, object_name: str | None = None) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    if object_name:
        label.setObjectName(object_name)
    return label


class DocumentReviewDialog(QDialog):
    """Show OCR/native text and require the user to confirm or correct it."""

    def __init__(self, document: ExtractedDocument, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._document = document
        self.setWindowTitle("Review extracted question")
        self.setModal(True)
        self.resize(760, 650)
        self.setMinimumSize(600, 480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(_label("Review the extracted question", "PageTitle"))
        details = [
            Path(document.source_path).name,
            f"{document.page_count} page{'s' if document.page_count != 1 else ''}",
            "Offline OCR" if document.used_ocr else "Native PDF text",
        ]
        if document.confidence is not None:
            details.append(f"{document.confidence:.0%} average confidence")
        layout.addWidget(_label(" · ".join(details), "SmallMuted"))

        layout.addWidget(
            _label(
                "Recognition can confuse symbols, superscripts, and decimal points. "
                "Correct the text and keep only the question you want SOLVEX to solve.",
                "Muted",
            )
        )

        if document.warnings:
            warning = QFrame()
            warning.setObjectName("WarningCard")
            warning_layout = QVBoxLayout(warning)
            warning_layout.setContentsMargins(14, 12, 14, 12)
            warning_layout.setSpacing(5)
            warning_layout.addWidget(_label("REVIEW NOTES", "SectionLabel"))
            warning_layout.addWidget(
                _label("\n".join(f"• {item}" for item in document.warnings), "Muted")
            )
            layout.addWidget(warning)

        self._text_edit = QPlainTextEdit()
        self._text_edit.setObjectName("QuestionInput")
        self._text_edit.setPlainText(document.text)
        self._text_edit.setPlaceholderText("Extracted text will appear here…")
        layout.addWidget(self._text_edit, 1)

        self._validation = _label("", "CheckFail")
        self._validation.setVisible(False)
        layout.addWidget(self._validation)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        buttons.addStretch(1)
        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("SecondaryButton")
        cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_button.clicked.connect(self.reject)
        use_button = QPushButton("Use this question")
        use_button.setObjectName("PrimaryButton")
        use_button.setCursor(Qt.CursorShape.PointingHandCursor)
        use_button.clicked.connect(self._accept_reviewed_text)
        buttons.addWidget(cancel_button)
        buttons.addWidget(use_button)
        layout.addLayout(buttons)

        self._text_edit.setFocus()

    def reviewed_text(self) -> str:
        return self._text_edit.toPlainText().strip()

    def _accept_reviewed_text(self) -> None:
        if not self.reviewed_text():
            self._validation.setText("Enter or keep at least one line of text before continuing.")
            self._validation.setVisible(True)
            self._text_edit.setFocus()
            return
        self.accept()
