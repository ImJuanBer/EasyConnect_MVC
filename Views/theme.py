"""Centralized dark blue theme for CTs Manager.

Every colour lives here as a named constant so table cells painted from Python
(see Views/main_app.py) stay in sync with the stylesheet.
"""

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
WINDOW_BG = "#070e15"
CARD_BG = "#0f1a24"
CARD_BORDER = "#1e3546"
HERO_BG = "#0d1f2e"
PANEL_BG = "#0e1d29"
PANEL_BORDER = "#204259"
GROUP_CARD_BG = "#0f1c27"
GROUP_CARD_BORDER = "#1f3b4f"
GROUP_CARD_HOVER_BG = "#132635"
GROUP_CARD_HOVER_BORDER = "#2b5c7d"

ACCENT = "#38bdf8"
ACCENT_HOVER = "#7dd3fc"
ACCENT_PRESSED = "#0ea5e9"
ACCENT_DEEP = "#2c6e9e"
ON_ACCENT = "#04121c"

TEXT_PRIMARY = "#e8f6ff"
TEXT_BRIGHT = "#f4fbff"
TEXT_MUTED = "#b3cfe0"
TEXT_DIM = "#a3c0d2"

INPUT_BG = "#101d28"
INPUT_BORDER = "#2a4a61"
INPUT_FOCUS_BG = "#14293a"
INPUT_READONLY_BG = "#0c1721"
INPUT_READONLY_TEXT = "#9ab4c6"

BUTTON_SOFT_BG = "#14293a"
BUTTON_SOFT_HOVER = "#1c4f70"

# Table surfaces. The old UI hardcoded white/black per cell; these replace them.
TABLE_BG = "#0c1822"
TABLE_ALT_BG = "#101d28"
TABLE_TEXT = "#e8f6ff"
TABLE_GRID = "#1e3546"
HEADER_BG = "#15293a"
HEADER_TEXT = "#bfe6fb"

DANGER = "#dc2626"
DANGER_HOVER = "#ef4444"
WARNING = "#f59e0b"

# Per-winding accent colours, used to tint each CT family card.
FAMILY_COLORS = {
    "CTH": "#38bdf8",  # HV
    "CTX": "#22d3ee",  # LV
    "CTT": "#c084fc",  # TV
}


THEME_QSS = f"""
QMainWindow, QWidget#centralRoot {{
    background-color: {WINDOW_BG};
}}

QMenuBar {{
    background-color: #0b1620;
    color: {TEXT_PRIMARY};
    border-bottom: 1px solid #1b3145;
}}
QMenuBar::item {{
    padding: 6px 10px;
}}
QMenuBar::item:selected {{
    background-color: #16283a;
    border-radius: 6px;
}}
QMenu {{
    background-color: #0f1b26;
    color: {TEXT_PRIMARY};
    border: 1px solid {PANEL_BORDER};
}}
QMenu::item {{
    padding: 6px 22px 6px 12px;
}}
QMenu::item:selected {{
    background-color: {ACCENT};
    color: {ON_ACCENT};
}}

QFrame {{
    background-color: {CARD_BG};
    border: 1px solid {CARD_BORDER};
    border-radius: 8px;
}}

QFrame#heroCard {{
    background-color: {HERO_BG};
    border: 1px solid {ACCENT};
}}

QFrame#generalCard, QFrame#infoCard {{
    background-color: {PANEL_BG};
    border: 1px solid {PANEL_BORDER};
}}

QFrame#ctGroupCard {{
    background-color: {GROUP_CARD_BG};
    border: 1px solid {GROUP_CARD_BORDER};
}}

QFrame#ctGroupCard:hover {{
    background-color: {GROUP_CARD_HOVER_BG};
    border: 1px solid {GROUP_CARD_HOVER_BORDER};
}}

QFrame#subCard {{
    background-color: #0b1926;
    border: 1px solid {PANEL_BORDER};
}}

QFrame#separatorLine {{
    background-color: {CARD_BORDER};
    border: none;
    border-radius: 0px;
    max-height: 1px;
}}

QLabel {{
    color: {TEXT_PRIMARY};
    background: transparent;
    border: none;
}}

QLabel#heroTitle {{
    color: #ffffff;
}}

QLabel#heroSubtitle {{
    color: {TEXT_MUTED};
}}

QLabel#sectionTitle {{
    color: {HEADER_TEXT};
    font-weight: 700;
    background-color: #0b1a26;
    border: 1px solid {PANEL_BORDER};
    border-radius: 6px;
    padding: 4px 8px;
}}

QLabel#cardTitle {{
    color: #ffffff;
    font-weight: 700;
    background: transparent;
    padding: 0px 0px 2px 0px;
}}

QLabel#fieldLabel {{
    color: {TEXT_MUTED};
}}

QLabel#hoverHint {{
    background-color: #0c1a26;
    border: 1px solid {ACCENT_DEEP};
    border-radius: 8px;
    color: #d6f0ff;
    padding: 8px 10px;
    font-size: 9pt;
}}

QLabel#pillLabel {{
    background-color: #102131;
    border: 1px solid {ACCENT_DEEP};
    border-radius: 12px;
    color: #dff2ff;
    padding: 6px 12px;
    font-weight: 700;
}}

QLabel#footerLabel {{
    color: {TEXT_DIM};
}}

QLabel#dimensionValue {{
    background-color: rgba(4, 18, 28, 200);
    border: 1px solid {ACCENT};
    border-radius: 5px;
    color: {ACCENT_HOVER};
    font-weight: 700;
    padding: 2px 6px;
}}

QLineEdit, QComboBox, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {INPUT_BG};
    color: {TEXT_BRIGHT};
    border: 1px solid {INPUT_BORDER};
    border-radius: 8px;
    padding: 6px 9px;
    selection-background-color: {ACCENT};
    selection-color: {ON_ACCENT};
}}

QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    background-color: {INPUT_FOCUS_BG};
    border: 1px solid {ACCENT_HOVER};
}}

QLineEdit:read-only {{
    background-color: {INPUT_READONLY_BG};
    color: {INPUT_READONLY_TEXT};
}}

QLineEdit#outputField {{
    background-color: #0b1a26;
    border: 1px solid {ACCENT_DEEP};
    color: {ACCENT_HOVER};
    font-weight: 700;
}}

QComboBox {{
    padding: 6px 30px 6px 10px;
    min-height: 18px;
}}

QComboBox:hover {{
    border: 1px solid {ACCENT_HOVER};
}}

QComboBox:disabled {{
    background-color: {INPUT_READONLY_BG};
    color: {INPUT_READONLY_TEXT};
}}

QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 22px;
    border-left: 1px solid {INPUT_BORDER};
    background-color: {BUTTON_SOFT_BG};
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
}}

QComboBox::down-arrow {{
    image: none;
    width: 0px;
    height: 0px;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 7px solid {TEXT_PRIMARY};
    margin-right: 6px;
}}

QComboBox QAbstractItemView {{
    background-color: {INPUT_BG};
    color: {TEXT_BRIGHT};
    border: 1px solid {INPUT_BORDER};
    selection-background-color: {ACCENT};
    selection-color: {ON_ACCENT};
    outline: 0;
}}

QPushButton {{
    background-color: {ACCENT};
    color: {ON_ACCENT};
    border: none;
    border-radius: 16px;
    padding: 9px 16px;
    font-weight: 700;
}}

QPushButton:hover {{
    background-color: {ACCENT_HOVER};
}}

QPushButton:pressed {{
    background-color: {ACCENT_PRESSED};
}}

QPushButton:disabled {{
    background-color: #24333f;
    color: #7d94a3;
}}

QPushButton#secondaryButton {{
    background-color: {BUTTON_SOFT_BG};
    color: {TEXT_PRIMARY};
    border: 1px solid {ACCENT_DEEP};
}}

QPushButton#secondaryButton:hover {{
    background-color: {BUTTON_SOFT_HOVER};
}}

QPushButton#dangerButton {{
    background-color: {DANGER};
    color: #fff5f5;
}}

QPushButton#dangerButton:hover {{
    background-color: {DANGER_HOVER};
}}

QToolButton {{
    background-color: {BUTTON_SOFT_BG};
    color: {TEXT_PRIMARY};
    border: 1px solid {ACCENT_DEEP};
    border-radius: 7px;
    padding: 4px 8px;
    font-weight: 700;
}}

QToolButton:hover {{
    background-color: {BUTTON_SOFT_HOVER};
}}

QToolButton[active="true"] {{
    background-color: {ACCENT};
    color: {ON_ACCENT};
    border-color: {ACCENT_HOVER};
}}

QTabWidget::pane {{
    background-color: {WINDOW_BG};
    border: 1px solid {CARD_BORDER};
    border-radius: 8px;
    top: -1px;
}}

QTabBar::tab {{
    background-color: #0b1620;
    color: {TEXT_MUTED};
    border: 1px solid {CARD_BORDER};
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 8px 18px;
    margin-right: 3px;
    font-weight: 700;
}}

QTabBar::tab:hover {{
    background-color: {HEADER_BG};
    color: {TEXT_PRIMARY};
}}

QTabBar::tab:selected {{
    background-color: {ACCENT};
    color: {ON_ACCENT};
    border-color: {ACCENT_HOVER};
}}

QTableWidget, QTableView {{
    background-color: {TABLE_BG};
    alternate-background-color: {TABLE_ALT_BG};
    color: {TABLE_TEXT};
    gridline-color: {TABLE_GRID};
    border: 1px solid {CARD_BORDER};
    border-radius: 8px;
    selection-background-color: {ACCENT};
    selection-color: {ON_ACCENT};
}}

QTableWidget::item {{
    padding: 3px 6px;
    border: none;
}}

QTableWidget::item:selected {{
    background-color: {ACCENT};
    color: {ON_ACCENT};
}}

QHeaderView {{
    background-color: {HEADER_BG};
    border: none;
}}

QHeaderView::section {{
    background-color: {HEADER_BG};
    color: {HEADER_TEXT};
    border: none;
    border-right: 1px solid {TABLE_GRID};
    border-bottom: 1px solid {TABLE_GRID};
    padding: 5px 8px;
    font-weight: 700;
}}

QHeaderView::section:hover {{
    background-color: #1c3d52;
}}

QTableCornerButton::section {{
    background-color: {HEADER_BG};
    border: none;
}}

QDockWidget {{
    color: {TEXT_PRIMARY};
    font-weight: 700;
}}

QDockWidget::title {{
    background: {PANEL_BG};
    border-bottom: 1px solid {PANEL_BORDER};
    padding: 7px 8px;
    text-align: left;
}}

QTreeWidget {{
    background-color: {INPUT_BG};
    color: {TEXT_BRIGHT};
    border: 1px solid {INPUT_BORDER};
    border-radius: 8px;
    padding: 4px;
}}

QTreeWidget::item {{
    padding: 4px 2px;
}}

QTreeWidget::item:selected {{
    background-color: {ACCENT};
    color: {ON_ACCENT};
}}

QScrollArea {{
    background-color: {WINDOW_BG};
    border: none;
}}

QScrollArea > QWidget > QWidget {{
    background-color: transparent;
}}

QScrollBar:vertical {{
    background-color: #08121a;
    width: 12px;
    margin: 0px;
}}

QScrollBar:horizontal {{
    background-color: #08121a;
    height: 12px;
    margin: 0px;
}}

QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
    background-color: {ACCENT_DEEP};
    border-radius: 6px;
    min-height: 36px;
    min-width: 36px;
}}

QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
    background-color: {ACCENT_HOVER};
}}

QScrollBar::add-line, QScrollBar::sub-line {{
    width: 0px;
    height: 0px;
    background: transparent;
}}

QScrollBar::add-page, QScrollBar::sub-page {{
    background: transparent;
}}

QMessageBox {{
    background-color: {CARD_BG};
}}

QStatusBar {{
    background-color: #0b1620;
    color: {TEXT_DIM};
    border-top: 1px solid #1b3145;
}}

QSplitter::handle {{
    background-color: {CARD_BORDER};
}}
"""


def apply_theme(widget) -> None:
    """Apply the PTI dark blue theme to a top-level widget."""
    widget.setStyleSheet(THEME_QSS)
