"""Ajustes persistentes en JSON (~/.config/sonata/settings.json)."""
from __future__ import annotations

import json
from pathlib import Path

from .paths import config_dir

DEFAULTS = {
    "volume": 80,
    "shuffle": False,
    "repeat": 0,  # 0 = no repetir, 1 = repetir todo, 2 = repetir una
    "eq_enabled": False,
    "eq_bands": [0.0] * 10,
    "eq_preamp": 0.0,
    "eq_preset": "flat",
    "replaygain": "no",  # no | track | album
    "folders": [],
    "theme": "dark",  # system | dark | midnight | light
    "accent": "orange",
    "cover_accent": True,
    "language": "auto",  # auto | es | en
    "scan_on_start": True,
    "show_spectrum": True,
}


class Settings:
    def __init__(self, path: Path | None = None):
        self.path = path or (config_dir() / "settings.json")
        self.data = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}
        self._dirty = False
        try:
            self.data.update(json.loads(self.path.read_text("utf-8")))
        except (OSError, ValueError):
            pass

    def get(self, key, default=None):
        return self.data.get(key, DEFAULTS.get(key, default))

    def set(self, key, value, defer: bool = False):
        if self.data.get(key) == value:
            return
        self.data[key] = value
        self._dirty = True
        if not defer:
            self.flush()

    def flush(self):
        if not self._dirty:
            return
        tmp = self.path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), "utf-8")
            tmp.replace(self.path)
            self._dirty = False
        except OSError:
            pass
