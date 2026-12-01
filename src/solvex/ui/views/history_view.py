"""History and saved-solution library screens."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from solvex.database.models import HistoryEntry
from solvex.database.repositories import HistoryRepository
from solvex.ui.components.solution_panel import SolutionPanel


def _label(text: str, object_name: str | None = None, *, wrap: bool = True) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(wrap)
    label.setTextFormat(Qt.TextFormat.PlainText)
    if object_name:
        label.setObjectName(object_name)
    return label


def _format_date(value: datetime) -> str:
    try:
        return value.astimezone().strftime("%d %b %Y · %H:%M")
    except (ValueError, OSError):
        return value.strftime("%d %b %Y · %H:%M")


class HistoryView(QWidget):
    """A list of local solve outcomes with a full solution preview.

    The same widget powers History (everything) and Library (entries the user pinned).
    It never transmits or copies question text outside the local database.
    """

    def __init__(
        self,
        repository: HistoryRepository,
        *,
        saved_only: bool = False,
    ) -> None:
        super().__init__()
        self._repository = repository
        self._saved_only = saved_only
        self._entries: list[HistoryEntry] = []
        self._selected_id: str | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 26)
        layout.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(3)
        title = "Library" if saved_only else "History"
        subtitle = (
            "Solutions you marked to keep. They stay on this computer."
            if saved_only
            else "Every solved question is stored locally so you can revisit the working."
        )
        title_box.addWidget(_label(title, "PageTitle"))
        title_box.addWidget(_label(subtitle, "PageSubtitle"))
        header.addLayout(title_box, 1)
        self._count_label = _label("", "SmallMuted")
        header.addWidget(self._count_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(18)

        left = QFrame()
        left.setObjectName("Card")
        left.setFixedWidth(372)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(14, 14, 14, 14)
        left_layout.setSpacing(9)

        self._list = QListWidget()
        self._list.setObjectName("HistoryList")
        self._list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self._list.currentItemChanged.connect(self._selection_changed)
        left_layout.addWidget(self._list, 1)

        self._empty_list = _label(
            "No solutions yet.\nSolve a question and it will appear here.",
            "SmallMuted",
        )
        self._empty_list.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_layout.addWidget(self._empty_list)
        self._empty_list.setVisible(False)

        actions = QHBoxLayout()
        actions.setSpacing(7)
        self._save_button = QPushButton("Save to library")
        self._save_button.setObjectName("SecondaryButton")
        self._save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._save_button.clicked.connect(self._toggle_saved)
        self._delete_button = QPushButton("Delete")
        self._delete_button.setObjectName("SecondaryButton")
        self._delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._delete_button.clicked.connect(self._delete_selected)
        actions.addWidget(self._save_button, 1)
        actions.addWidget(self._delete_button, 1)
        left_layout.addLayout(actions)

        if not saved_only:
            clear_row = QHBoxLayout()
            clear_row.addStretch(1)
            self._clear_button = QPushButton("Clear all history")
            self._clear_button.setObjectName("SecondaryButton")
            self._clear_button.setCursor(Qt.CursorShape.PointingHandCursor)
            self._clear_button.clicked.connect(self._clear_all)
            clear_row.addWidget(self._clear_button)
            left_layout.addLayout(clear_row)

        refresh_button = QPushButton("Refresh")
        refresh_button.setObjectName("SecondaryButton")
        refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_button.clicked.connect(self.refresh)
        refresh_row = QHBoxLayout()
        refresh_row.addStretch(1)
        refresh_row.addWidget(refresh_button)
        left_layout.addLayout(refresh_row)

        body.addWidget(left, 0)
        self._panel = SolutionPanel()
        body.addWidget(self._panel, 1)
        layout.addLayout(body, 1)

        self._update_actions()
        self.refresh()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()

    @property
    def selected_id(self) -> str | None:
        return self._selected_id

    def _update_actions(self) -> None:
        entry = self._selected_entry()
        has_entry = entry is not None
        self._save_button.setEnabled(has_entry)
        self._delete_button.setEnabled(has_entry)
        if entry is None:
            self._save_button.setText("Save to library")
            self._delete_button.setText("Delete")
            return
        self._save_button.setText("Remove from library" if entry.saved else "Save to library")
        self._delete_button.setText("Delete permanently")

    def _selected_entry(self) -> HistoryEntry | None:
        if self._selected_id is None:
            return None
        for entry in self._entries:
            if entry.solution_id == self._selected_id:
                return entry
        return None

    @Slot()
    def refresh(self) -> None:
        try:
            entries = self._repository.list_entries(saved_only=self._saved_only)
        except Exception:
            self._list.clear()
            self._entries = []
            self._empty_list.setText("History could not be loaded from local storage.")
            self._empty_list.setVisible(True)
            self._panel.show_error("The local history database could not be read.")
            self._update_actions()
            return

        self._entries = entries
        existing = {entry.solution_id for entry in entries}
        keep_id = self._selected_id if self._selected_id in existing else None

        self._list.blockSignals(True)
        self._list.clear()
        for entry in entries:
            item = QListWidgetItem(self._list)
            topic = entry.topic or entry.subject.label if entry.subject else entry.topic
            meta_parts = [part for part in (topic, _format_date(entry.created_at)) if part]
            item.setText(f"{entry.question}\n{entry.answer}  ·  {' · '.join(meta_parts)}")
            item.setData(Qt.ItemDataRole.UserRole, entry.solution_id)
            item.setToolTip(f"{entry.question}\n\nAnswer: {entry.answer}")
        self._list.blockSignals(False)

        self._empty_list.setVisible(not entries)
        self._count_label.setText(f"{len(entries)} solution{'s' if len(entries) != 1 else ''}")
        self._count_label.setVisible(bool(entries))

        if keep_id is not None:
            self._select_id(keep_id)
        elif entries:
            self._list.setCurrentRow(0)
        else:
            self._selected_id = None
            self._panel.show_empty()
            self._update_actions()

    def _select_id(self, solution_id: str) -> None:
        for row in range(self._list.count()):
            item = self._list.item(row)
            if item is not None and item.data(Qt.ItemDataRole.UserRole) == solution_id:
                self._list.setCurrentRow(row)
                return

    @Slot(object, object)
    def _selection_changed(
        self, current: QListWidgetItem | None, _previous: QListWidgetItem | None
    ) -> None:
        self._selected_id = (
            str(current.data(Qt.ItemDataRole.UserRole)) if current is not None else None
        )
        self._update_actions()
        if self._selected_id is None:
            self._panel.show_empty()
            return
        outcome = self._repository.load_outcome(self._selected_id)
        if outcome is None:
            self._panel.show_error("This saved solution could not be read.")
        else:
            self._panel.show_outcome(outcome)

    @Slot()
    def _toggle_saved(self) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        try:
            self._repository.set_saved(entry.solution_id, not entry.saved)
        except Exception:
            QMessageBox.warning(self, "SOLVEX", "The library entry could not be updated.")
            return
        self._selected_id = entry.solution_id
        self.refresh()

    @Slot()
    def _delete_selected(self) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        answer = QMessageBox.question(
            self,
            "Delete solution",
            "Delete this solution and its question from this computer?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer is not QMessageBox.StandardButton.Yes:
            return
        try:
            self._repository.delete(entry.solution_id)
        except Exception:
            QMessageBox.warning(self, "SOLVEX", "The solution could not be deleted.")
            return
        self._selected_id = None
        self.refresh()

    @Slot()
    def _clear_all(self) -> None:
        if self._repository.count() == 0:
            return
        answer = QMessageBox.question(
            self,
            "Clear history",
            "Delete every question and solution stored by SOLVEX on this computer? "
            "This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer is not QMessageBox.StandardButton.Yes:
            return
        try:
            self._repository.clear()
        except Exception:
            QMessageBox.warning(self, "SOLVEX", "History could not be cleared.")
            return
        self._selected_id = None
        self.refresh()
