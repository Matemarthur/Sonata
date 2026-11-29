"""Preferencias de apariencia y comportamiento (tema, acento, opciones). El idioma vive en translator.py."""
from __future__ import annotations

from PySide6.QtCore import Property, QObject, QUrl, Qt, Signal, Slot
from PySide6.QtGui import QDesktopServices, QGuiApplication

from . import __version__
from .paths import data_dir
from .settings import Settings

THEMES = ("system", "dark", "midnight", "light")
ACCENTS = ("orange", "red", "pink", "purple", "blue", "teal", "green")


class Preferences(QObject):
    changed = Signal()

    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self._s = settings
        hints = QGuiApplication.styleHints()
        if hints is not None and hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(lambda *_: self.changed.emit())

    # ------------------------------------------------------------ ayudantes
    def _choice(self, key: str, valid: tuple[str, ...]) -> str:
        value = self._s.get(key)
        return value if value in valid else valid[0]

    def _put(self, key: str, value):
        if self._s.get(key) != value:
            self._s.set(key, value)
            self.changed.emit()

    # ------------------------------------------------------------ tema
    def _get_theme(self):
        return self._choice("theme", THEMES)

    def _set_theme(self, value):
        if value in THEMES:
            self._put("theme", value)

    theme = Property(str, _get_theme, _set_theme, notify=changed)

    @Property(str, notify=changed)
    def resolvedTheme(self):
        theme = self._get_theme()
        if theme != "system":
            return theme
        hints = QGuiApplication.styleHints()
        scheme = hints.colorScheme() if hints is not None else Qt.ColorScheme.Unknown
        return "light" if scheme == Qt.ColorScheme.Light else "dark"

    @Property(bool, notify=changed)
    def isLight(self):
        return self.resolvedTheme == "light"

    # ------------------------------------------------------------ acento
    def _get_accent(self):
        return self._choice("accent", ACCENTS)

    def _set_accent(self, value):
        if value in ACCENTS:
            self._put("accent", value)

    accent = Property(str, _get_accent, _set_accent, notify=changed)

    def _get_cover_accent(self):
        return bool(self._s.get("cover_accent"))

    def _set_cover_accent(self, value):
        self._put("cover_accent", bool(value))

    coverAccent = Property(bool, _get_cover_accent, _set_cover_accent, notify=changed)

    # ------------------------------------------------------------ comportamiento
    def _get_scan_on_start(self):
        return bool(self._s.get("scan_on_start"))

    def _set_scan_on_start(self, value):
        self._put("scan_on_start", bool(value))

    scanOnStart = Property(bool, _get_scan_on_start, _set_scan_on_start, notify=changed)

    def _get_show_spectrum(self):
        return bool(self._s.get("show_spectrum"))

    def _set_show_spectrum(self, value):
        self._put("show_spectrum", bool(value))

    showSpectrum = Property(bool, _get_show_spectrum, _set_show_spectrum, notify=changed)

    # ------------------------------------------------------------ informativas
    @Property(str, constant=True)
    def version(self):
        return __version__

    @Property(str, constant=True)
    def dataPath(self):
        return str(data_dir())

    @Slot()
    def openDataFolder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(data_dir())))
