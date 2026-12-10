"""Entry point for Meeting Glossary AI (Windows all-in-one Python app)."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtGui import QFont, QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication

from config import AppConfig, get_resource_path
from ui.overlay import APP_STYLESHEET, OverlayWindow


def _set_windows_app_id() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "MeetingGlossaryAI.DesktopApp.1"
            )
        except Exception:
            pass


def _get_app_font() -> QFont:
    """Use San Francisco when available, with clean system font fallbacks."""
    available = set(QFontDatabase.families())
    for family in ("SF Pro Text", "SF Pro Display", "Inter", "Segoe UI Variable", "Segoe UI"):
        if family in available:
            font = QFont(family, 10)
            font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
            return font
    return QFont()


def main() -> int:
    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName("Meeting Glossary AI")
    app.setStyle("Fusion")
    app.setFont(_get_app_font())
    app.setStyleSheet(APP_STYLESHEET)

    icon_path = get_resource_path("assets/icon.ico")
    if not icon_path.exists():
        icon_path = get_resource_path("assets/icon.png")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    config = AppConfig.load()
    window = OverlayWindow(config)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
