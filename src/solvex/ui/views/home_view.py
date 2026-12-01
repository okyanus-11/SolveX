"""Home view: the first screen and quick question entry."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from solvex.ui.examples import EXAMPLE_QUESTIONS


def _label(text: str, object_name: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


class HomeView(QWidget):
    ask_requested = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 28, 34, 26)
        layout.setSpacing(18)

        hero = QFrame()
        hero.setObjectName("HeroCard")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(30, 25, 30, 27)
        hero_layout.setSpacing(9)

        hero_layout.addWidget(_label("OFFLINE-FIRST STUDY", "HeroEyebrow"))
        hero_layout.addWidget(_label("What are you solving today?", "HeroTitle"))
        hero_layout.addWidget(
            _label(
                "Type a mathematics question. SOLVEX chooses a method, solves it, and "
                "shows you how the answer was checked.",
                "HeroSubtitle",
            )
        )
        hero_layout.addSpacing(7)

        entry_row = QHBoxLayout()
        entry_row.setSpacing(9)
        self._input = QLineEdit()
        self._input.setObjectName("HeroInput")
        self._input.setPlaceholderText("Try  3x - 7 = 11  or  x² - 5x + 6 = 0")
        self._input.setMinimumHeight(42)
        self._input.returnPressed.connect(self._submit)
        ask_button = QPushButton("Ask SOLVEX")
        ask_button.setObjectName("HeroButton")
        ask_button.setCursor(Qt.CursorShape.PointingHandCursor)
        ask_button.setMinimumHeight(42)
        ask_button.clicked.connect(self._submit)
        entry_row.addWidget(self._input, 1)
        entry_row.addWidget(ask_button, 0)
        hero_layout.addLayout(entry_row)
        layout.addWidget(hero)

        examples_row = QHBoxLayout()
        examples_row.setSpacing(8)
        examples_row.addWidget(_label("TRY AN EXAMPLE", "SectionLabel"))
        for example in EXAMPLE_QUESTIONS[:4]:
            button = QPushButton(example)
            button.setObjectName("Chip")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, value=example: self.ask_requested.emit(value)
            )
            examples_row.addWidget(button)
        examples_row.addStretch(1)
        layout.addLayout(examples_row)

        layout.addSpacing(4)
        layout.addWidget(_label("HOW SOLVEX WORKS", "SectionLabel"))
        features = QHBoxLayout()
        features.setSpacing(12)

        feature_data = (
            (
                "01",
                "Interpret",
                "The question parser separates what you wrote from what SOLVEX inferred, "
                "and declines to guess when the subject is unclear.",
            ),
            (
                "02",
                "Solve",
                "A registered engine uses exact symbolic methods. Typed mathematics never "
                "touches Python eval or unrestricted expression parsing.",
            ),
            (
                "03",
                "Verify",
                "A separate verifier substitutes solutions, samples expressions, and checks "
                "derivatives with finite differences.",
            ),
        )
        for number, title, body in feature_data:
            card = QFrame()
            card.setObjectName("Card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 16, 18, 16)
            card_layout.setSpacing(5)
            card_layout.addWidget(_label(number, "FeatureNumber"))
            card_layout.addWidget(_label(title, "FeatureTitle"))
            card_layout.addWidget(_label(body, "FeatureBody"))
            features.addWidget(card, 1)
        layout.addLayout(features)

        layout.addStretch(1)
        layout.addWidget(
            _label(
                "Core solving works offline. No account, API key, or language model is required.",
                "SmallMuted",
            )
        )

    def _submit(self) -> None:
        text = self._input.text().strip()
        if not text:
            self._input.setFocus()
            return
        self.ask_requested.emit(text)
