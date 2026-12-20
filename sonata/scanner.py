"""Escaneo de carpetas: lee etiquetas con mutagen y guarda las portadas en caché."""
from __future__ import annotations

import base64
import hashlib
import os
import re
import sqlite3
import time
from pathlib import Path

import mutagen
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage
from PySide6.QtCore import Qt

from .paths import art_dir

AUDIO_EXTENSIONS = {
    ".mp3", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".mp4", ".aac", ".wav",
    ".wma", ".ape", ".wv", ".aiff", ".aif", ".mka",
}
COVER_NAMES = ("cover", "folder", "front", "album", "albumart", "artwork")
COVER_EXTS = (".jpg", ".jpeg", ".png", ".webp")
ART_MAX = 640


def _first(tags, *keys) -> str:
    if not tags:
        return ""
    for key in keys:
        try:
            value = tags.get(key)
        except Exception:
            value = None
        if value:
            if isinstance(value, (list, tuple)):
                value = value[0] if value else ""
            text = str(value).strip()
            if text:
                return text
    return ""


def _to_int(text: str, default: int = 0) -> int:
    match = re.match(r"\s*(\d+)", text or "")
    return int(match.group(1)) if match else default


def read_tags(path: str) -> dict | None:
    try:
        audio = mutagen.File(path, easy=True)
    except Exception:
        return None
    if audio is None or getattr(audio, "info", None) is None:
        return None
    tags = audio.tags
    stem = Path(path).stem
    title = _first(tags, "title", "Title", "TITLE") or stem
    artist = _first(tags, "artist", "Author", "ARTIST")
    album = _first(tags, "album", "WM/AlbumTitle", "ALBUM")
    albumartist = _first(tags, "albumartist", "WM/AlbumArtist", "ALBUMARTIST") or artist
    return {
        "title": title,
        "artist": artist,
        "album": album,
        "albumartist": albumartist,
        "genre": _first(tags, "genre", "WM/Genre", "GENRE"),
        "year": _to_int(_first(tags, "date", "year", "originaldate", "WM/Year", "DATE")),
        "track_no": _to_int(_first(tags, "tracknumber", "WM/TrackNumber", "TRACKNUMBER")),
        "disc_no": _to_int(_first(tags, "discnumber", "DISCNUMBER"), 1) or 1,
        "duration": float(getattr(audio.info, "length", 0) or 0),
        "bitrate": int(getattr(audio.info, "bitrate", 0) or 0),
    }


def extract_embedded_art(path: str) -> bytes | None:
    try:
        f = mutagen.File(path)
    except Exception:
        return None
    if f is None:
        return None
    try:
        pictures = getattr(f, "pictures", None)
        if pictures:
            front = [p for p in pictures if getattr(p, "type", 3) == 3]
            return (front or list(pictures))[0].data
    except Exception:
        pass
    tags = getattr(f, "tags", None)
    if tags is None:
        return None
    try:  # ID3 (mp3, wav, aiff)
        if hasattr(tags, "getall"):
            apics = tags.getall("APIC")
            if apics:
                front = [a for a in apics if a.type == 3]
                return (front or apics)[0].data
    except Exception:
        pass
    try:  # MP4 / M4A
        covr = tags.get("covr")
        if covr:
            return bytes(covr[0])
    except Exception:
        pass
    try:  # Ogg Vorbis / Opus
        blocks = tags.get("metadata_block_picture")
        if blocks:
            from mutagen.flac import Picture
            return Picture(base64.b64decode(blocks[0])).data
    except Exception:
        pass
    try:  # WMA
        pics = tags.get("WM/Picture")
        if pics:
            return pics[0].value
    except Exception:
        pass
    return None


def find_folder_art(directory: Path) -> Path | None:
    try:
        names = {p.name.lower(): p for p in directory.iterdir() if p.is_file()}
    except OSError:
        return None
    for base in COVER_NAMES:
        for ext in COVER_EXTS:
            if base + ext in names:
                return names[base + ext]
    return None


def save_art(image: QImage, key: str) -> str:
    if image.isNull():
        return ""
    if max(image.width(), image.height()) > ART_MAX:
        image = image.scaled(
            ART_MAX, ART_MAX,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    out = art_dir() / f"{key}.jpg"
    if image.save(str(out), "JPG", 88):
        return str(out)
    return ""


def art_key(tags: dict, path: str) -> str:
    if tags["album"]:
        raw = f"{tags['albumartist'].lower()}|{tags['album'].lower()}"
    else:
        raw = path
    return hashlib.sha1(raw.encode("utf-8", "replace")).hexdigest()[:16]


class ScanThread(QThread):
    progress = Signal(int, int)  # hechos, total
    finishedScan = Signal(int, int, int)  # nuevas, actualizadas, eliminadas

    def __init__(self, db_path: Path, folders: list[str], missing: list[str] | None = None, parent=None):
        super().__init__(parent)
        self._db_path = db_path
        self._folders = list(folders)
        self._missing = [m.rstrip(os.sep) for m in (missing or [])]
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def _collect(self) -> list[str]:
        found: list[str] = []
        for folder in self._folders:
            for root, _dirs, files in os.walk(folder):
                for name in files:
                    if os.path.splitext(name)[1].lower() in AUDIO_EXTENSIONS:
                        found.append(os.path.join(root, name))
        return list(dict.fromkeys(found))  # sin duplicados si hay carpetas anidadas

    def run(self):
        conn = sqlite3.connect(self._db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        added = updated = removed = 0
        try:
            files = self._collect()
            total = len(files)
            known = {
                r["path"]: r["mtime"]
                for r in conn.execute("SELECT path, mtime FROM tracks")
            }
            art_cache: dict[str, str] = {}
            now = time.time()
            for i, path in enumerate(files, 1):
                if self._cancel:
                    break
                try:
                    st = os.stat(path)
                except OSError:
                    continue
                if path in known and abs(known[path] - st.st_mtime) < 1:
                    if i % 50 == 0:
                        self.progress.emit(i, total)
                    continue
                tags = read_tags(path)
                if tags is None:
                    continue
                key = art_key(tags, path)
                art = art_cache.get(key)
                if art is None:
                    cached = art_dir() / f"{key}.jpg"
                    if cached.exists():
                        art = str(cached)
                    else:
                        art = ""
                        data = extract_embedded_art(path)
                        if data:
                            img = QImage()
                            if img.loadFromData(data):
                                art = save_art(img, key)
                        if not art:
                            cover = find_folder_art(Path(path).parent)
                            if cover:
                                art = save_art(QImage(str(cover)), key)
                    art_cache[key] = art
                if path in known:
                    updated += 1
                else:
                    added += 1
                conn.execute(
                    """
                    INSERT INTO tracks(path, title, artist, album, albumartist, genre, year,
                        track_no, disc_no, duration, bitrate, size, mtime, added_at, art)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(path) DO UPDATE SET
                        title=excluded.title, artist=excluded.artist, album=excluded.album,
                        albumartist=excluded.albumartist, genre=excluded.genre,
                        year=excluded.year, track_no=excluded.track_no,
                        disc_no=excluded.disc_no, duration=excluded.duration,
                        bitrate=excluded.bitrate, size=excluded.size,
                        mtime=excluded.mtime, art=excluded.art
                    """,
                    (
                        path, tags["title"], tags["artist"], tags["album"],
                        tags["albumartist"], tags["genre"], tags["year"],
                        tags["track_no"], tags["disc_no"], tags["duration"],
                        tags["bitrate"], st.st_size, st.st_mtime, now, art,
                    ),
                )
                if i % 100 == 0:
                    conn.commit()
                if i % 20 == 0:
                    self.progress.emit(i, total)
            if not self._cancel:
                seen = set(files)
                # lo que está en una carpeta no disponible (p. ej. un disco desconectado) se conserva
                gone = [
                    p for p in known
                    if p not in seen and not any(p.startswith(m + os.sep) for m in self._missing)
                ]
                for p in gone:
                    conn.execute(
                        "DELETE FROM playlist_tracks WHERE track_id IN "
                        "(SELECT id FROM tracks WHERE path = ?)", (p,)
                    )
                    conn.execute("DELETE FROM tracks WHERE path = ?", (p,))
                removed = len(gone)
            conn.commit()
            self.progress.emit(total, total)
        finally:
            conn.close()
        self.finishedScan.emit(added, updated, removed)
