import os
import sys
import traceback

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from Views.main_app import MainApp
from Views.widgets import app_icon

APP_NAME = "CTs Manager"


def exception_hook(exctype, value, tb):
    """Print unhandled exceptions instead of dying silently."""
    traceback_string = "".join(traceback.format_exception(exctype, value, tb))
    print(traceback_string, file=sys.stderr)
    sys.__excepthook__(exctype, value, tb)


def build_tray(app: QApplication, window: MainApp, icon: QIcon) -> QSystemTrayIcon | None:
    """Keep the app alive in the notification area when the window is closed."""
    if not QSystemTrayIcon.isSystemTrayAvailable():
        return None

    # A tool window stays out of the Windows taskbar; the tray icon becomes the
    # permanent entry point once the window is hidden.
    window.setWindowFlag(Qt.WindowType.Tool, True)

    tray = QSystemTrayIcon(icon, app)
    tray.setToolTip(APP_NAME)

    tray_menu = QMenu()
    action_open = tray_menu.addAction(f"Open {APP_NAME}")
    action_export = tray_menu.addAction("Export summary to Excel + Outlook")
    tray_menu.addSeparator()
    action_exit = tray_menu.addAction(f"Exit {APP_NAME}")

    action_open.triggered.connect(window.restore_from_tray)
    action_export.triggered.connect(window.export_from_tray)
    action_exit.triggered.connect(window.exit_from_tray)

    tray.setContextMenu(tray_menu)
    tray.activated.connect(window.on_tray_activated)
    window.set_tray_icon(tray)

    app.aboutToQuit.connect(tray.hide)
    tray.show()
    return tray


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    # Closing the window hides it to the tray; only the tray Exit action quits.
    app.setQuitOnLastWindowClosed(False)

    icon = app_icon()
    app.setWindowIcon(icon)

    window = MainApp()
    window.setWindowIcon(icon)

    build_tray(app, window, icon)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    sys._excepthook = sys.excepthook
    sys.excepthook = exception_hook
    main()
