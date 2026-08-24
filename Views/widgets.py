"""Small reusable widgets and layout helpers for the CTs Manager UI.

Keeping these here lets the view builders stay short and consistent: every card,
section title and labelled field in the app is created through one of these
helpers, so spacing and object names never drift between screens.
"""

import os

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QFont, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES_DIR = os.path.join(PROJECT_ROOT, "Images")

# Application icon used for the window, the taskbar and the tray.
APP_ICON_FILE = "CT_ICON.ico"


def image_path(filename: str) -> str:
    """Absolute path for one file inside Images/."""
    return os.path.join(IMAGES_DIR, filename)


def set_button_icon(target, filename: str, size: int = 18) -> None:
    """Attach an Images/ icon to a button or action when the file exists."""
    path = image_path(filename)
    if not os.path.exists(path):
        return

    target.setIcon(QIcon(path))
    # QAction carries an icon but has no icon size of its own.
    if hasattr(target, "setIconSize"):
        target.setIconSize(QSize(size, size))


class NoWheelComboBox(QComboBox):
    """Combo box that ignores mouse-wheel changes.

    The CT form is long and scrollable; without this, scrolling past a combo
    silently changes an engineering value.
    """

    def wheelEvent(self, event):
        event.ignore()


def section_title(text: str) -> QLabel:
    """Small pill-style heading used to separate blocks inside a card."""
    label = QLabel(text)
    label.setObjectName("sectionTitle")
    label.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
    return label


def card_title(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("cardTitle")
    label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
    return label


def field_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("fieldLabel")
    return label


def make_card(object_name: str = "", margins: tuple = (12, 12, 12, 12), spacing: int = 8):
    """Create a themed QFrame card plus its vertical layout."""
    frame = QFrame()
    frame.setObjectName(object_name or "card")
    frame.setFrameShape(QFrame.Shape.StyledPanel)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return frame, layout


def horizontal_separator() -> QFrame:
    line = QFrame()
    line.setObjectName("separatorLine")
    line.setFrameShape(QFrame.Shape.HLine)
    line.setFixedHeight(1)
    return line


def primary_button(text: str, icon: str = "", tooltip: str = "") -> QPushButton:
    button = QPushButton(text)
    if icon:
        set_button_icon(button, icon)
    if tooltip:
        button.setToolTip(tooltip)
    return button


def secondary_button(text: str, icon: str = "", tooltip: str = "") -> QPushButton:
    button = primary_button(text, icon, tooltip)
    button.setObjectName("secondaryButton")
    return button


def danger_button(text: str, icon: str = "", tooltip: str = "") -> QPushButton:
    button = primary_button(text, icon, tooltip)
    button.setObjectName("dangerButton")
    return button


def logo_label(filename: str, size: int = 54) -> QLabel:
    """Scaled logo/illustration label, blank when the image is missing.

    Small source images are never upscaled past their native resolution, which
    keeps low-resolution icons crisp instead of blurry.
    """
    label = QLabel()
    path = image_path(filename)
    if os.path.exists(path):
        pixmap = QPixmap(path)
        if not pixmap.isNull():
            target = min(size, max(pixmap.width(), pixmap.height()))
            label.setPixmap(
                pixmap.scaled(
                    target,
                    target,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
    label.setFixedSize(size, size)
    label.setScaledContents(False)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label


def app_icon() -> QIcon:
    """The application icon, falling back to an empty icon when missing."""
    path = image_path(APP_ICON_FILE)
    return QIcon(path) if os.path.exists(path) else QIcon()


def pill(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("pillLabel")
    return label


def row(*widgets, spacing: int = 8, stretch_last: bool = False) -> QWidget:
    """Wrap widgets in a horizontal row container."""
    container = QWidget()
    layout = QHBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    for widget in widgets:
        layout.addWidget(widget)
    if stretch_last:
        layout.addStretch(1)
    container.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
    return container
