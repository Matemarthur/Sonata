"""Traducciones: catálogos JSON por idioma, con plurales y cambio de idioma en vivo."""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Property, QLocale, QObject, Signal, Slot

from .settings import Settings

LOCALES_DIR = Path(__file__).resolve().parent / "locales"
LANGUAGES = ("auto", "es", "en")
FALLBACK = "en"


def _load(lang: str) -> dict[str, str]:
    try:
        return json.loads((LOCALES_DIR / f"{lang}.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def system_language() -> str:
    name = QLocale.system().name().lower()  # p. ej. "es_mx"
    return "es" if name.startswith("es") else "en"


class I18n(QObject):
    changed = Signal()

    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._catalogs = {lang: _load(lang) for lang in ("es", "en")}
        value = settings.get("language")
        self._setting = value if value in LANGUAGES else "auto"
        self._revision = 0

    # ------------------------------------------------------------ propiedades
    def _get_setting(self):
        return self._setting

    def _set_setting(self, value):
        if value not in LANGUAGES or value == self._setting:
            return
        self._setting = value
        self._settings.set("language", value)
        self._revision += 1
        self.changed.emit()

    language = Property(str, _get_setting, _set_setting, notify=changed)

    @Property(str, notify=changed)
    def resolvedLanguage(self):
        return system_language() if self._setting == "auto" else self._setting

    @Property(int, notify=changed)
    def revision(self):
        return self._revision

    # ------------------------------------------------------------ traducción
    def _lookup(self, key: str) -> str:
        lang = self.resolvedLanguage
        return self._catalogs.get(lang, {}).get(key) or self._catalogs[FALLBACK].get(key) or key

    @Slot(str, "QVariantList", result=str)
    def translate(self, key: str, args) -> str:
        text = self._lookup(key)
        for i, value in enumerate(args or []):
            text = text.replace("{%d}" % i, str(value))
        return text

    @Slot(str, int, result=str)
    def plural(self, key: str, n: int) -> str:
        form = "one" if int(n) == 1 else "other"
        text = self._lookup(f"{key}.{form}")
        number = QLocale(self.resolvedLanguage).toString(int(n))
        return text.replace("{n}", number)

    def t(self, key: str, *args) -> str:
        return self.translate(key, list(args))

    def missing_keys(self) -> dict[str, set[str]]:
        """Claves que existen en un idioma y faltan en el otro (para las pruebas)."""
        es, en = set(self._catalogs["es"]), set(self._catalogs["en"])
        return {"falta_en_en": es - en, "falta_en_es": en - es}
