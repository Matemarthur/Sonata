"""Escritura de etiquetas (título, artista…) dentro de los archivos de audio, con mutagen."""
from __future__ import annotations

import mutagen

# campo de Sonata -> nombre de la etiqueta en el modo "easy" de mutagen
# (el mismo nombre sirve para MP3, FLAC, OGG, M4A… mutagen traduce cada formato)
EASY_NAMES = {
    "title": "title",
    "artist": "artist",
    "albumartist": "albumartist",
    "album": "album",
    "genre": "genre",
    "year": "date",
    "track_no": "tracknumber",
}

EDITABLE = tuple(EASY_NAMES)


class TagError(Exception):
    """No se pudieron escribir las etiquetas. `code` es una clave de traducción."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def write_tags(path: str, changes: dict) -> None:
    """Escribe en el archivo los campos de `changes`. Un valor vacío (o 0) borra la etiqueta."""
    unknown = set(changes) - set(EASY_NAMES)
    if unknown:
        raise ValueError(f"campos no editables: {sorted(unknown)}")
    try:
        audio = mutagen.File(path, easy=True)
    except PermissionError:
        raise TagError("info.err_perm")
    except Exception:
        raise TagError("info.err_format")
    if audio is None:
        raise TagError("info.err_format")
    try:
        if audio.tags is None:
            audio.add_tags()
        for key, value in changes.items():
            name = EASY_NAMES[key]
            text = str(value).strip()
            if text in ("", "0"):
                if name in audio:
                    del audio[name]
            else:
                audio[name] = [text]
        audio.save()
    except PermissionError:
        raise TagError("info.err_perm")
    except OSError:
        raise TagError("info.err_write")
    except Exception:
        raise TagError("info.err_format")
