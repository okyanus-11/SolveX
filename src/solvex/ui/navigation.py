"""Sidebar navigation for the main window."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from solvex import __version__


class Sidebar(QFrame):
    navigated = Signal(int)

    def __init__(self, status_text: str, status_ok: bool) -> None:
        super().__init__()
        self.setObjectName("Sidebar")
        self.setFixedWidth(228)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 26, 20, 22)
        layout.setSpacing(6)

        wordmark = QLabel("SOLVEX")
        wordmark.setObjectName("Wordmark")
        tagline = QLabel("Understand. Verify. Learn.")
        tagline.setObjectName("Tagline")
        layout.addWidget(wordmark)
        layout.addWidget(tagline)
        layout.addSpacing(28)

        self._buttons: list[QPushButton] = []
        group = QButtonGroup(self)
        group.setExclusive(True)
        for index, label in enumerate(
            ("Home", "Solve", "Exam Prep", "Library", "History", "Settings")
        ):
            button = QPushButton(label)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, page=index: self.navigated.emit(page))
            group.addButton(button, index)
            layout.addWidget(button)
            self._buttons.append(button)

        self._buttons[0].setChecked(True)
        layout.addStretch(1)

        status_card = QFrame()
        status_card.setObjectName("StatusCard")
        status_layout = QHBoxLayout(status_card)
        status_layout.setContentsMargins(11, 9, 11, 9)
        status_layout.setSpacing(9)

        dot = QLabel("●")
        dot.setObjectName("StatusDotOk" if status_ok else "StatusDotWarn")
        status_layout.addWidget(dot, 0, Qt.AlignmentFlag.AlignTop)

        status_text_layout = QVBoxLayout()
        status_text_layout.setSpacing(1)
        primary = QLabel(status_text)
        primary.setObjectName("StatusText")
        secondary = QLabel("All processing stays local")
        secondary.setObjectName("StatusSubtext")
        secondary.setWordWrap(True)
        status_text_layout.addWidget(primary)
        status_text_layout.addWidget(secondary)
        status_layout.addLayout(status_text_layout, 1)
        layout.addWidget(status_card)

        version = QLabel(f"Version {__version__}")
        version.setObjectName("SidebarVersion")
        layout.addSpacing(8)
        layout.addWidget(version)

    def set_current(self, index: int) -> None:
        if 0 <= index < len(self._buttons):
            self._buttons[index].setChecked(True)
