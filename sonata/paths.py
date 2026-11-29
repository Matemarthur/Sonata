"""Rutas de configuración, datos y caché (respeta XDG; SONATA_HOME sirve para pruebas)."""
from __future__ import annotations

import os
from pathlib import Path

APP_DIR_NAME = "sonata"


def _dir(kind: str) -> Path:
    override = os.environ.get("SONATA_HOME")
    if override:
        path = Path(override) / kind
    else:
        home = Path.home()
        base = {
            "config": Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config"),
            "data": Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share"),
            "cache": Path(os.environ.get("XDG_CACHE_HOME") or home / ".cache"),
        }[kind]
        path = base / APP_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_dir() -> Path:
    return _dir("config")


def data_dir() -> Path:
    return _dir("data")


def cache_dir() -> Path:
    return _dir("cache")


def art_dir() -> Path:
    p = cache_dir() / "art"
    p.mkdir(parents=True, exist_ok=True)
    return p
