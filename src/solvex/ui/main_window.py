"""SOLVEX main window."""

from __future__ import annotations

from PySide6.QtCore import QSettings
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from solvex.app.dependencies import AppServices
from solvex.core.models import AssistanceMode
from solvex.ui.navigation import Sidebar
from solvex.ui.themes.style import build_stylesheet
from solvex.ui.views.history_view import HistoryView
from solvex.ui.views.home_view import HomeView
from solvex.ui.views.practice_view import PracticeView
from solvex.ui.views.settings_view import SettingsView
from solvex.ui.views.solve_view import SolveView


class MainWindow(QMainWindow):
    def __init__(self, services: AppServices) -> None:
        super().__init__()
        self._services = services
        self._settings = QSettings()

        self._theme = str(self._settings.value("appearance/theme", "light"))
        if self._theme not in ("light", "dark"):
            self._theme = "light"

        mode_value = str(self._settings.value("solving/default_mode", AssistanceMode.LEARN.value))
        try:
            default_mode = AssistanceMode(mode_value)
        except ValueError:
            default_mode = AssistanceMode.LEARN
        if default_mode not in (AssistanceMode.LEARN, AssistanceMode.QUICK):
            default_mode = AssistanceMode.LEARN

        self.setWindowTitle("SOLVEX — Offline study companion")
        self.resize(1240, 820)
        self.setMinimumSize(1040, 700)

        root = QWidget()
        root.setObjectName("Root")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        health = services.registry.health()
        engines_ready = bool(health) and all(status.available for status in health.values())
        self._sidebar = Sidebar(
            "Core engine ready" if engines_ready else "Engine unavailable",
            engines_ready,
        )
        root_layout.addWidget(self._sidebar)

        self._stack = QStackedWidget()
        root_layout.addWidget(self._stack, 1)

        self._home = HomeView()
        self._solve = SolveView(services.question_service, default_mode, services.ai)
        self._practice = PracticeView(services.question_service, services.history)
        self._library: HistoryView | QWidget
        self._history: HistoryView | QWidget
        if services.history is not None:
            self._library = HistoryView(services.history, saved_only=True)
            self._history = HistoryView(services.history)
        else:
            self._library = QWidget()
            self._history = QWidget()
        self._settings_view = SettingsView(
            services.registry,
            self._theme,
            default_mode,
            ai=services.ai,
            database_path=str(services.history.path) if services.history else None,
        )
        self._stack.addWidget(self._home)
        self._stack.addWidget(self._solve)
        self._stack.addWidget(self._practice)
        self._stack.addWidget(self._library)
        self._stack.addWidget(self._history)
        self._stack.addWidget(self._settings_view)

        self.setCentralWidget(root)

        self._sidebar.navigated.connect(self._navigate)
        self._home.ask_requested.connect(self._ask_from_home)
        self._settings_view.theme_changed.connect(self._set_theme)
        self._settings_view.default_mode_changed.connect(self._set_default_mode)

        self._apply_theme(self._theme)
        self._center_on_screen()

    def _navigate(self, index: int) -> None:
        if 0 <= index < self._stack.count():
            self._stack.setCurrentIndex(index)
            self._sidebar.set_current(index)
            page = self._stack.widget(index)
            if isinstance(page, HistoryView):
                page.refresh()

    def _ask_from_home(self, text: str) -> None:
        self._navigate(1)
        self._solve.set_question(text)
        self._solve.start_solve()

    def _set_theme(self, theme: str) -> None:
        if theme not in ("light", "dark"):
            return
        self._theme = theme
        self._settings.setValue("appearance/theme", theme)
        self._apply_theme(theme)

    def _set_default_mode(self, mode_value: str) -> None:
        try:
            mode = AssistanceMode(mode_value)
        except ValueError:
            return
        if mode not in (AssistanceMode.LEARN, AssistanceMode.QUICK):
            return
        self._settings.setValue("solving/default_mode", mode.value)
        self._solve.set_default_mode(mode)

    def _apply_theme(self, theme: str) -> None:
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyleSheet(build_stylesheet(theme))

    def _center_on_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        frame = self.frameGeometry()
        frame.moveCenter(screen.availableGeometry().center())
        self.move(frame.topLeft())

    def closeEvent(self, event: QCloseEvent) -> None:
        self._solve.cancel_active_request()
        self._practice.cancel_active_request()
        super().closeEvent(event)
