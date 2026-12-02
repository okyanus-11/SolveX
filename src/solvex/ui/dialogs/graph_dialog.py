"""A lightweight, offline function graph dialog."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout, QWidget

from solvex.plotting import sample_function


class _PlotCanvas(QWidget):
    def __init__(self, expression: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._expression = expression
        self._points = sample_function(expression)
        self.setMinimumSize(680, 440)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#FFFFFF"))

        left, top, right, bottom = 48, 38, self.width() - 22, self.height() - 38
        plot_width = max(1, right - left)
        plot_height = max(1, bottom - top)

        painter.setPen(QPen(QColor("#E5E7EB"), 1))
        for tick in range(-10, 11, 2):
            x = left + int((tick + 10) / 20 * plot_width)
            y = top + int((10 - tick) / 20 * plot_height)
            painter.drawLine(x, top, x, bottom)
            painter.drawLine(left, y, right, y)
            painter.setPen(QPen(QColor("#52616B"), 1))
            painter.drawText(x - 7, bottom + 19, str(tick))
            painter.drawText(12, y + 4, str(tick))
            painter.setPen(QPen(QColor("#E5E7EB"), 1))

        x_axis = top + int(10 / 20 * plot_height)
        y_axis = left + int(10 / 20 * plot_width)
        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.drawLine(left, x_axis, right, x_axis)
        painter.drawLine(y_axis, top, y_axis, bottom)

        painter.save()
        painter.setClipRect(left, top, plot_width, plot_height)
        painter.setPen(QPen(QColor("#0F766E"), 2.5))
        previous: tuple[int, int] | None = None
        for point in self._points:
            if point is None:
                previous = None
                continue
            x_value, y_value = point
            if not -10 <= y_value <= 10:
                previous = None
                continue
            current = (
                left + int((x_value + 10) / 20 * plot_width),
                top + int((10 - y_value) / 20 * plot_height),
            )
            if previous is not None:
                painter.drawLine(previous[0], previous[1], current[0], current[1])
            previous = current
        painter.restore()

        painter.setPen(QPen(QColor("#17211F"), 1))
        painter.drawText(left, 22, f"y = {self._expression}")
        painter.end()


class FunctionPlotDialog(QDialog):
    """Show a sampled graph over x in [-10, 10] and y in [-10, 10]."""

    def __init__(self, expression: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("SOLVEX · Function graph")
        self.resize(760, 540)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(8)
        layout.addWidget(_PlotCanvas(expression, self), 1)
        note = QLabel(
            "Offline numerical plot · x range -10 to 10 · y range -10 to 10. "
            "Gaps mark undefined or out-of-range samples."
        )
        note.setWordWrap(True)
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(note)
