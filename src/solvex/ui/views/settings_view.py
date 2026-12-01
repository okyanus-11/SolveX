"""Application settings and diagnostics."""

from __future__ import annotations

import platform

import PySide6
import sympy
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from solvex import __version__
from solvex.ai.service import AIExplainer
from solvex.core.configuration import app_data_dir
from solvex.core.engine_registry import EngineRegistry
from solvex.core.models import AssistanceMode


def _label(
    text: str,
    object_name: str | None = None,
    *,
    selectable: bool = False,
    wrap: bool = True,
) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(wrap)
    label.setTextFormat(Qt.TextFormat.PlainText)
    if object_name:
        label.setObjectName(object_name)
    if selectable:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


class SettingsView(QWidget):
    theme_changed = Signal(str)
    default_mode_changed = Signal(str)

    def __init__(
        self,
        registry: EngineRegistry,
        theme: str,
        default_mode: AssistanceMode,
        *,
        ai: AIExplainer | None = None,
        database_path: str | None = None,
    ) -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("View")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(32, 26, 32, 26)
        layout.setSpacing(16)

        layout.addWidget(_label("Settings", "PageTitle"))
        layout.addWidget(
            _label(
                "Local preferences and the current engine diagnostics.",
                "PageSubtitle",
            )
        )

        preferences_card, preferences_layout = self._card("Appearance and defaults")
        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(12)
        grid.addWidget(_label("Theme", "FieldLabel"), 0, 0)
        self._theme_combo = QComboBox()
        self._theme_combo.addItem("Light", "light")
        self._theme_combo.addItem("Dark", "dark")
        self._set_combo_value(self._theme_combo, theme)
        grid.addWidget(self._theme_combo, 0, 1)

        grid.addWidget(_label("Default mode", "FieldLabel"), 1, 0)
        self._mode_combo = QComboBox()
        self._mode_combo.addItem("Learn", AssistanceMode.LEARN.value)
        self._mode_combo.addItem("Quick", AssistanceMode.QUICK.value)
        self._set_combo_value(self._mode_combo, default_mode.value)
        grid.addWidget(self._mode_combo, 1, 1)
        grid.setColumnStretch(1, 1)
        preferences_layout.addLayout(grid)
        preferences_layout.addWidget(
            _label(
                "Theme changes are applied immediately. Learn is the default because it "
                "shows the full method and working.",
                "SmallMuted",
            )
        )
        layout.addWidget(preferences_card)

        diagnostics_card, diagnostics_layout = self._card("Diagnostics")
        diagnostics_grid = QGridLayout()
        diagnostics_grid.setHorizontalSpacing(18)
        diagnostics_grid.setVerticalSpacing(9)
        rows = (
            ("Application", f"SOLVEX {__version__}"),
            ("Python", platform.python_version()),
            ("PySide6", PySide6.__version__),
            ("SymPy", sympy.__version__),
            ("Data location", str(app_data_dir())),
            ("History database", database_path or "Not enabled in this session"),
        )
        for row, (name, value) in enumerate(rows):
            diagnostics_grid.addWidget(_label(name, "FieldLabel"), row, 0)
            diagnostics_grid.addWidget(_label(value, "SmallMuted", selectable=True), row, 1)
        diagnostics_grid.setColumnStretch(1, 1)
        diagnostics_layout.addLayout(diagnostics_grid)

        diagnostics_layout.addSpacing(4)
        diagnostics_layout.addWidget(_label("ENGINES", "SectionLabel"))
        health = registry.health()
        for capabilities in registry.capabilities():
            status = health.get(capabilities.engine_id)
            if status is None:
                status_text = "No health report"
                status_ok = False
            else:
                status_text = status.detail if status.available else "Unavailable"
                status_ok = status.available
            engine_row = QHBoxLayout()
            engine_name = _label(f"{capabilities.display_name} · {capabilities.engine_id}", "Muted")
            badge = _label(
                f"{'●' if status_ok else '○'} {status_text}",
                "CheckPass" if status_ok else "CheckFail",
            )
            engine_row.addWidget(engine_name, 1)
            engine_row.addWidget(badge, 0, Qt.AlignmentFlag.AlignRight)
            diagnostics_layout.addLayout(engine_row)
        if not registry.capabilities():
            diagnostics_layout.addWidget(_label("No engines registered.", "Muted"))

        layout.addWidget(diagnostics_card)

        ai_card, ai_layout = self._card("AI explanation (optional)")
        if ai is None:
            ai_layout.addWidget(_label("AI explanation is not configured.", "Muted"))
        else:
            ai_layout.addWidget(_label(ai.status, "Muted"))
        ai_layout.addWidget(
            _label(
                "AI is off by default. To opt in, set SOLVEX_AI_ENABLED=1, "
                "SOLVEX_AI_BASE_URL, and SOLVEX_AI_MODEL before starting SOLVEX. "
                "SOLVEX_AI_API_KEY is optional for a local endpoint and is never stored "
                "in the settings database. The solver answer remains authoritative; AI "
                "text is labelled as not verified.",
                "SmallMuted",
            )
        )
        if ai is not None and ai.available:
            ai_layout.addWidget(_label(f"Model: {ai.model}", "SmallMuted"))
        layout.addWidget(ai_card)

        data_card, data_layout = self._card("Storage and data")
        data_layout.addWidget(
            _label(
                "Questions, solutions, and library selections are stored in a local "
                "SQLite database. You can delete individual entries or clear all history "
                "from the History screen. No telemetry or question content leaves this "
                "computer.",
                "Muted",
            )
        )
        reset_button = QPushButton("Reset preferences")
        reset_button.setObjectName("SecondaryButton")
        reset_button.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_button.clicked.connect(self._reset_preferences)
        reset_row = QHBoxLayout()
        reset_row.addStretch(1)
        reset_row.addWidget(reset_button)
        data_layout.addLayout(reset_row)
        layout.addWidget(data_card)

        layout.addStretch(1)
        scroll.setWidget(content)
        outer.addWidget(scroll)

        self._theme_combo.currentIndexChanged.connect(self._theme_selected)
        self._mode_combo.currentIndexChanged.connect(self._mode_selected)

    def _card(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        layout.addWidget(_label(title, "CardTitle"))
        return card, layout

    @staticmethod
    def _set_combo_value(combo: QComboBox, value: str) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _theme_selected(self, _index: int = -1) -> None:
        value = self._theme_combo.currentData()
        if isinstance(value, str):
            self.theme_changed.emit(value)

    def _mode_selected(self, _index: int = -1) -> None:
        value = self._mode_combo.currentData()
        if isinstance(value, str):
            self.default_mode_changed.emit(value)

    def _reset_preferences(self) -> None:
        self._set_combo_value(self._theme_combo, "light")
        self._set_combo_value(self._mode_combo, AssistanceMode.LEARN.value)
        self.theme_changed.emit("light")
        self.default_mode_changed.emit(AssistanceMode.LEARN.value)
