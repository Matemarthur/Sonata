"""Arranque de la aplicación."""
from __future__ import annotations

import os
import sys
from pathlib import Path


from PySide6.QtCore import QEvent, QObject, QUrl, Signal
from PySide6.QtGui import QGuiApplication, QIcon, QWindow
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from .db import Database
from .library import Library
from .player import Player
from .prefs import Preferences
from .settings import Settings
from .translator import I18n
from .visualizer import Visualizer

ROOT = Path(__file__).resolve().parent.parent
QML_DIR = ROOT / "qml"
ICON = ROOT / "assets" / "sonata.svg"

class ClickWatcher(QObject):
    """Avisa a QML de cada clic en la ventana, sin quitárselo a nadie."""

    pressed = Signal(float, float)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.MouseButtonPress and isinstance(obj, QWindow):
            p = event.position()
            self.pressed.emit(p.x(), p.y())
        return False


class Context:
    """Agrupa los objetos vivos para que Python no los libere."""

    def __init__(self, argv=None):
        QQuickStyle.setStyle("Basic")
        self.app = QGuiApplication(argv if argv is not None else sys.argv)
        self.app.setApplicationName("Sonata")
        self.app.setOrganizationName("Sonata")
        self.app.setDesktopFileName("sonata")
        if ICON.exists():
            self.app.setWindowIcon(QIcon(str(ICON)))

        self.settings = Settings()
        self.db = Database()
        self.db.init()
        self.i18n = I18n(self.settings)
        self.prefs = Preferences(self.settings)
        self.player = Player(self.settings, self.i18n, self.prefs)
        self.visualizer = Visualizer(self.player)
        self.library = Library(self.db, self.settings, self.player, self.i18n)

        self.engine = QQmlApplicationEngine()
        self.engine.addImportPath(str(QML_DIR))
        root = self.engine.rootContext()
        self.clicks = ClickWatcher()
        self.app.installEventFilter(self.clicks)
        root.setContextProperty("player", self.player)
        root.setContextProperty("viz", self.visualizer)
        root.setContextProperty("library", self.library)
        root.setContextProperty("i18n", self.i18n)
        root.setContextProperty("prefs", self.prefs)
        root.setContextProperty("clicks", self.clicks)
        self.engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
        self.app.aboutToQuit.connect(self.shutdown)

    @property
    def root_window(self):
        roots = self.engine.rootObjects()
        return roots[0] if roots else None

    def shutdown(self):
        self.library.wait_for_scan()
        self.player.shutdown()
        self.settings.flush()


def main() -> int:
    ctx = Context()
    if ctx.root_window is None:
        return 1
    return ctx.app.exec()


if __name__ == "__main__":
    sys.exit(main())
