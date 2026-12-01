"""SOLVEX visual theme: warm paper light mode and deep teal dark mode."""

from __future__ import annotations

from string import Template

_LIGHT = {
    "bg": "#F4F2EC",
    "surface": "#FFFFFF",
    "surface_alt": "#F7F5F0",
    "sidebar": "#0E1B20",
    "sidebar_text": "#EDF4F2",
    "sidebar_muted": "#8FA5A0",
    "text": "#16211F",
    "muted": "#5E6E69",
    "border": "#E2DED4",
    "accent": "#0F766E",
    "accent_hover": "#0B5F58",
    "accent_soft": "#DFF0EC",
    "on_accent": "#FFFFFF",
    "success": "#15803D",
    "success_soft": "#DCFCE7",
    "warning": "#B45309",
    "warning_soft": "#FEF3C7",
    "danger": "#B91C1C",
    "danger_soft": "#FEE2E2",
    "hero_start": "#0B3D3A",
    "hero_end": "#0F766E",
}

_DARK = {
    "bg": "#0B1417",
    "surface": "#122024",
    "surface_alt": "#17292E",
    "sidebar": "#071012",
    "sidebar_text": "#E6F2EF",
    "sidebar_muted": "#7F9994",
    "text": "#E9F2F0",
    "muted": "#96AAA6",
    "border": "#22383D",
    "accent": "#2DD4BF",
    "accent_hover": "#5EEAD4",
    "accent_soft": "#113A36",
    "on_accent": "#06201D",
    "success": "#4ADE80",
    "success_soft": "#12301F",
    "warning": "#FBBF24",
    "warning_soft": "#3A2C0E",
    "danger": "#F87171",
    "danger_soft": "#3A1717",
    "hero_start": "#0B3D3A",
    "hero_end": "#115E59",
}

_STYLESHEET = Template(
    """
QWidget {
    color: $text;
    font-family: "Segoe UI";
    font-size: 13px;
}

QMainWindow, QWidget#Root, QStackedWidget {
    background: $bg;
}

QScrollArea, QScrollArea > QWidget > QWidget {
    background: transparent;
    border: none;
}

QFrame#Sidebar {
    background: $sidebar;
}

QLabel#Wordmark {
    color: $sidebar_text;
    font-size: 24px;
    font-weight: 700;
}

QLabel#Tagline {
    color: $sidebar_muted;
    font-size: 11px;
}

QPushButton#NavButton {
    color: $sidebar_muted;
    background: transparent;
    border: none;
    border-radius: 9px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 700;
}

QPushButton#NavButton:hover {
    color: $sidebar_text;
    background: rgba(255, 255, 255, 0.07);
}

QPushButton#NavButton:checked {
    color: $on_accent;
    background: $accent;
}

QFrame#StatusCard {
    background: rgba(255, 255, 255, 0.05);
    border-radius: 10px;
}

QLabel#StatusDotOk {
    color: #4ADE80;
    font-size: 14px;
}

QLabel#StatusDotWarn {
    color: #FBBF24;
    font-size: 14px;
}

QLabel#StatusText {
    color: $sidebar_text;
    font-size: 11px;
    font-weight: 700;
}

QLabel#StatusSubtext {
    color: $sidebar_muted;
    font-size: 10px;
}

QLabel#SidebarVersion {
    color: $sidebar_muted;
    font-size: 10px;
}

QLabel#PageTitle {
    color: $text;
    font-size: 28px;
    font-weight: 700;
}

QLabel#PageSubtitle {
    color: $muted;
    font-size: 14px;
}

QLabel#SectionLabel {
    color: $muted;
    font-size: 10px;
    font-weight: 700;
}

QLabel#CardTitle {
    color: $text;
    font-size: 17px;
    font-weight: 700;
}

QLabel#FieldLabel {
    color: $muted;
    font-size: 11px;
    font-weight: 700;
}

QLabel#Muted {
    color: $muted;
}

QLabel#SmallMuted {
    color: $muted;
    font-size: 11px;
}

QLabel#ResultHeadline {
    color: $text;
    font-size: 24px;
    font-weight: 700;
}

QLabel#FinalAnswer {
    color: $text;
    font-size: 25px;
    font-weight: 700;
}

QLabel#StepTitle {
    color: $text;
    font-size: 13px;
    font-weight: 700;
}

QLabel#StepDetail {
    color: $muted;
    font-size: 12px;
}

QLabel#StepNumber {
    background: $accent_soft;
    color: $accent;
    border-radius: 13px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#Expression {
    background: $surface_alt;
    color: $text;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 8px 11px;
    font-family: "Cascadia Mono", "Consolas";
    font-size: 12px;
}

QFrame#Card {
    background: $surface;
    border: 1px solid $border;
    border-radius: 14px;
}

QFrame#AnswerCard {
    background: $accent_soft;
    border: 1px solid $border;
    border-radius: 14px;
}

QFrame#WarningCard {
    background: $warning_soft;
    border: 1px solid $border;
    border-radius: 12px;
}

QFrame#NoticeCard {
    background: $surface_alt;
    border: 1px solid $border;
    border-radius: 12px;
}

QFrame#HeroCard {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 $hero_start,
        stop: 1 $hero_end
    );
    border-radius: 18px;
}

QLabel#HeroEyebrow {
    color: rgba(255, 255, 255, 0.72);
    font-size: 10px;
    font-weight: 700;
}

QLabel#HeroTitle {
    color: #FFFFFF;
    font-size: 30px;
    font-weight: 700;
}

QLabel#HeroSubtitle {
    color: rgba(255, 255, 255, 0.82);
    font-size: 13px;
}

QLineEdit#HeroInput {
    background: #FFFFFF;
    color: #16211F;
    border: 2px solid transparent;
    border-radius: 10px;
    padding: 9px 13px;
    font-size: 14px;
    selection-background-color: #0F766E;
    selection-color: #FFFFFF;
}

QLineEdit#HeroInput:focus {
    border: 2px solid #5EEAD4;
}

QPushButton#HeroButton {
    background: #FFFFFF;
    color: #0F766E;
    border: none;
    border-radius: 10px;
    padding: 10px 18px;
    font-size: 13px;
    font-weight: 700;
}

QPushButton#HeroButton:hover {
    background: #ECFDF5;
}

QPushButton#HeroButton:pressed {
    background: #D1FAE5;
}

QPushButton#PrimaryButton {
    background: $accent;
    color: $on_accent;
    border: none;
    border-radius: 10px;
    padding: 10px 18px;
    font-size: 13px;
    font-weight: 700;
}

QPushButton#PrimaryButton:hover {
    background: $accent_hover;
}

QPushButton#PrimaryButton:disabled {
    background: $border;
    color: $muted;
}

QPushButton#SecondaryButton {
    background: transparent;
    color: $text;
    border: 1px solid $border;
    border-radius: 9px;
    padding: 7px 12px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#SecondaryButton:hover {
    border-color: $accent;
    color: $accent;
}

QPushButton#SecondaryButton:disabled {
    color: $muted;
    border-color: $border;
}

QPushButton#Chip {
    background: $surface;
    color: $text;
    border: 1px solid $border;
    border-radius: 14px;
    padding: 6px 12px;
    font-size: 11px;
}

QPushButton#Chip:hover {
    color: $accent;
    border-color: $accent;
    background: $accent_soft;
}

QPushButton#ModeButton {
    background: transparent;
    color: $muted;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 700;
}

QPushButton#ModeButton:hover {
    color: $text;
}

QPushButton#ModeButton:checked {
    background: $accent_soft;
    color: $accent;
    border-color: $accent;
}

QListWidget#HistoryList {
    background: transparent;
    border: none;
    outline: none;
}

QListWidget#HistoryList::item {
    background: $surface_alt;
    color: $text;
    border: 1px solid $border;
    border-radius: 10px;
    padding: 9px 10px;
    margin-bottom: 6px;
}

QListWidget#HistoryList::item:hover {
    border-color: $accent;
}

QListWidget#HistoryList::item:selected {
    background: $accent_soft;
    color: $text;
    border-color: $accent;
}

QLabel#PillSuccess {
    background: $success_soft;
    color: $success;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#PillWarning {
    background: $warning_soft;
    color: $warning;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#PillDanger {
    background: $danger_soft;
    color: $danger;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#PillNeutral {
    background: $surface_alt;
    color: $muted;
    border: 1px solid $border;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#CheckPass {
    color: $success;
    font-size: 13px;
    font-weight: 700;
}

QLabel#CheckFail {
    color: $danger;
    font-size: 13px;
    font-weight: 700;
}

QLabel#CheckWarn {
    color: $warning;
    font-size: 13px;
    font-weight: 700;
}

QLabel#CheckSkip {
    color: $muted;
    font-size: 13px;
    font-weight: 700;
}

QLabel#FeatureNumber {
    color: $accent;
    font-size: 11px;
    font-weight: 700;
}

QLabel#FeatureTitle {
    color: $text;
    font-size: 15px;
    font-weight: 700;
}

QLabel#FeatureBody {
    color: $muted;
    font-size: 11px;
}

QLabel#EmptySymbol {
    color: $accent;
    font-size: 42px;
    font-weight: 700;
}

QPlainTextEdit#QuestionInput {
    background: $surface_alt;
    color: $text;
    border: 1px solid $border;
    border-radius: 10px;
    padding: 10px;
    font-size: 14px;
    selection-background-color: $accent;
    selection-color: $on_accent;
}

QPlainTextEdit#QuestionInput:focus {
    border: 1px solid $accent;
}

QLineEdit#SettingsInput {
    background: $surface_alt;
    color: $text;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 7px 10px;
    font-size: 12px;
}

QComboBox {
    background: $surface_alt;
    color: $text;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 6px 10px;
    min-height: 22px;
    font-size: 12px;
}

QComboBox:hover {
    border-color: $accent;
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}

QComboBox QAbstractItemView {
    background: $surface;
    color: $text;
    border: 1px solid $border;
    selection-background-color: $accent_soft;
    selection-color: $text;
    outline: none;
}

QProgressBar {
    background: $surface_alt;
    border: none;
    border-radius: 2px;
    max-height: 4px;
}

QProgressBar::chunk {
    background: $accent;
    border-radius: 2px;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background: $border;
    min-height: 30px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: $muted;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}

QToolTip {
    background: $sidebar;
    color: $sidebar_text;
    border: 1px solid $border;
    padding: 5px;
}
"""
)


def build_stylesheet(theme: str) -> str:
    """Return the application stylesheet for ``light`` or ``dark``."""

    palette = _DARK if theme == "dark" else _LIGHT
    return _STYLESHEET.substitute(palette)
