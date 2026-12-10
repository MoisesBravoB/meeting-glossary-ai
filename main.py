"""Entry point for Meeting Glossary AI (Windows all-in-one Python app)."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from config import AppConfig, get_resource_path
from ui.overlay import OverlayWindow


def _set_windows_app_id() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "MeetingGlossaryAI.DesktopApp.1"
            )
        except Exception:
            pass


def main() -> int:
    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName("Meeting Glossary AI")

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
