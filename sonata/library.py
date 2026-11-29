"""Controlador de la biblioteca: secciones, búsqueda, orden, detalle y escaneo."""
from __future__ import annotations

import os
import random
from pathlib import Path

from PySide6.QtCore import Property, QObject, QStandardPaths, QUrl, Signal, Slot

from .db import ORDERABLE, Database, build_order, build_smart
from .models import DictListModel
from .player import TRACK_FIELDS, Player
from .scanner import ScanThread
from .settings import Settings

ALBUM_FIELDS = ["album", "artist", "art", "n", "year", "duration"]
ARTIST_FIELDS = ["artist", "art", "n", "albums"]
GENRE_FIELDS = ["genre", "art", "n", "artists"]
SMART_FIELDS = ["id", "name", "icon", "builtin"]

SMART_FIELD_COLUMNS = {
    "genre": "genre", "artist": "artist", "album": "album", "title": "title",
    "year": "year", "play_count": "play_count", "favorite": "favorite",
    "added_days": "added_days", "played_days": "played_days",
}


def _art_url(path: str) -> str:
    return QUrl.fromLocalFile(path).toString() if path else ""


def _prep_tracks(rows: list[dict]) -> list[dict]:
    for d in rows:
        d["favorite"] = bool(d["favorite"])
        d["art"] = _art_url(d["art"])
    return rows


def _prep_art(rows: list[dict]) -> list[dict]:
    for d in rows:
        d["art"] = _art_url(d.get("art") or "")
    return rows


def _fmt_int(n: int) -> str:
    return f"{n:,}"


def _fmt_duration(seconds: float) -> str:
    if seconds < 3600:
        return f"{max(1, round(seconds / 60))} minutos"
    if seconds < 2 * 86400:
        return f"{seconds / 3600:.1f} horas"
    return f"{seconds / 86400:.1f} días"


def _fmt_size(size: float) -> str:
    gb = size / 1024 ** 3
    if gb >= 1:
        return f"{gb:.1f} GB"
    return f"{size / 1024 ** 2:.0f} MB"


class Library(QObject):
    sectionChanged = Signal()
    detailChanged = Signal()
    searchChanged = Signal()
    sortChanged = Signal()
    statsChanged = Signal()
    scanningChanged = Signal()
    scanProgressChanged = Signal()
    foldersChanged = Signal()
    smartChanged = Signal()
    toast = Signal(str)

    def __init__(self, db: Database, settings: Settings, player: Player, parent=None):
        super().__init__(parent)
        self._db = db
        self._settings = settings
        self._player = player

        self._tracks = DictListModel(TRACK_FIELDS, self)
        self._albums = DictListModel(ALBUM_FIELDS, self)
        self._artists = DictListModel(ARTIST_FIELDS, self)
        self._genres = DictListModel(GENRE_FIELDS, self)
        self._smart = DictListModel(SMART_FIELDS, self)

        self._section = "songs"
        self._smart_id = 0
        self._detail: dict = {}
        self._search = ""
        self._sort_field = ""
        self._sort_asc = True
        self._stats = ""
        self._scanning = False
        self._scan_progress = 0.0
        self._scan_thread: ScanThread | None = None

        player.playCounted.connect(self._on_play_counted)
        self._reload_smart()
        self.refresh()
        if self._settings.get("folders") and self._db.track_count() == 0:
            self.rescan()

    # ----------------------------------------------------------- modelos
    trackModel = Property(QObject, lambda self: self._tracks, constant=True)
    albumModel = Property(QObject, lambda self: self._albums, constant=True)
    artistModel = Property(QObject, lambda self: self._artists, constant=True)
    genreModel = Property(QObject, lambda self: self._genres, constant=True)
    smartModel = Property(QObject, lambda self: self._smart, constant=True)

    # ----------------------------------------------------------- estado
    def _get_section(self):
        return self._section

    section = Property(str, _get_section, notify=sectionChanged)

    def _get_smart_id(self):
        return self._smart_id

    smartId = Property(int, _get_smart_id, notify=sectionChanged)

    def _get_detail(self):
        return dict(self._detail)

    detail = Property("QVariantMap", _get_detail, notify=detailChanged)

    def _get_search(self):
        return self._search

    def _set_search(self, text):
        text = text.strip()
        if text == self._search:
            return
        self._search = text
        self.searchChanged.emit()
        self.refresh()

    search = Property(str, _get_search, _set_search, notify=searchChanged)

    @Property(str, notify=sectionChanged)
    def viewTitle(self):
        if self._section == "smart":
            playlist = self._db.smart_playlist(self._smart_id)
            return playlist["name"] if playlist else "Playlist"
        return "Canciones"

    sortField = Property(str, lambda self: self._sort_field, notify=sortChanged)
    sortAscending = Property(bool, lambda self: self._sort_asc, notify=sortChanged)
    statsText = Property(str, lambda self: self._stats, notify=statsChanged)
    scanning = Property(bool, lambda self: self._scanning, notify=scanningChanged)
    scanProgress = Property(float, lambda self: self._scan_progress, notify=scanProgressChanged)
    folders = Property("QVariantList", lambda self: list(self._settings.get("folders")), notify=foldersChanged)
    hasLibrary = Property(bool, lambda self: self._db.track_count() > 0, notify=statsChanged)

    @Property(str, constant=True)
    def defaultMusicFolder(self):
        path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MusicLocation)
        return path if path and os.path.isdir(path) else ""

    # ----------------------------------------------------------- navegación
    @Slot(str)
    def setSection(self, name: str):
        self._section = name
        self._smart_id = 0
        self._detail = {}
        self._sort_field = ""
        self._sort_asc = True
        self.sectionChanged.emit()
        self.detailChanged.emit()
        self.sortChanged.emit()
        self.refresh()

    @Slot(int)
    def openSmart(self, smart_id: int):
        self._section = "smart"
        self._smart_id = smart_id
        self._detail = {}
        self._sort_field = ""
        self._sort_asc = True
        self.sectionChanged.emit()
        self.detailChanged.emit()
        self.sortChanged.emit()
        self.refresh()

    def _open_detail(self, detail: dict):
        self._detail = detail
        self._sort_field = ""
        self._sort_asc = True
        self.detailChanged.emit()
        self.sortChanged.emit()
        self.refresh()

    @Slot(str, str)
    def openAlbum(self, album: str, artist: str):
        info = next((a for a in self._albums.rows() if a["album"] == album and a["artist"] == artist), {})
        self._open_detail({
            "kind": "album", "title": album, "subtitle": artist,
            "art": info.get("art", ""), "year": info.get("year", 0),
            "album": album, "artist": artist,
        })

    @Slot(str)
    def openArtist(self, artist: str):
        info = next((a for a in self._artists.rows() if a["artist"] == artist), {})
        self._open_detail({
            "kind": "artist", "title": artist,
            "subtitle": f"{info.get('albums', 0)} álbumes · {info.get('n', 0)} canciones",
            "art": info.get("art", ""), "year": 0, "artist": artist,
        })

    @Slot(str)
    def openGenre(self, genre: str):
        info = next((g for g in self._genres.rows() if g["genre"] == genre), {})
        self._open_detail({
            "kind": "genre", "title": genre,
            "subtitle": f"{info.get('n', 0)} canciones", "art": info.get("art", ""),
            "year": 0, "genre": genre,
        })

    @Slot()
    def back(self):
        self._detail = {}
        self._sort_field = ""
        self._sort_asc = True
        self.detailChanged.emit()
        self.sortChanged.emit()
        self.refresh()

    @Slot(str)
    def sortBy(self, field: str):
        if field not in ORDERABLE:
            return
        if field == self._sort_field:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_field = field
            self._sort_asc = field not in ("play_count", "added_at", "last_played")
        self.sortChanged.emit()
        self.refresh()

    # ----------------------------------------------------------- consultas
    def _search_clause(self, fields: list[str]) -> tuple[str, list]:
        words = self._search.split()
        if not words:
            return "1=1", []
        clauses, params = [], []
        for word in words:
            like = "%" + word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            clauses.append("(" + " OR ".join(f"{f} LIKE ? ESCAPE '\\'" for f in fields) + ")")
            params.extend([like] * len(fields))
        return " AND ".join(clauses), params

    def refresh(self):
        track_fields = ["title", "artist", "album", "genre", "albumartist"]
        search_where, search_params = self._search_clause(track_fields)

        if self._section == "albums" and not self._detail:
            where, params = self._search_clause(["album", "albumartist", "artist"])
            self._albums.setRows(_prep_art(self._db.albums(where, params)))
        elif self._section == "artists" and not self._detail:
            where, params = self._search_clause(["albumartist", "artist"])
            self._artists.setRows(_prep_art(self._db.artists(where, params)))
        elif self._section == "genres" and not self._detail:
            where, params = self._search_clause(["genre"])
            self._genres.setRows(_prep_art(self._db.genres(where, params)))
        else:
            rows = self._query_tracks(search_where, search_params)
            self._tracks.setRows(_prep_tracks(rows))
        # los álbumes/artistas/géneros se necesitan para abrir el detalle
        if self._detail and self._section == "albums" and not self._albums.rows():
            self._albums.setRows(_prep_art(self._db.albums()))
        if self._detail and self._section == "artists" and not self._artists.rows():
            self._artists.setRows(_prep_art(self._db.artists()))
        if self._detail and self._section == "genres" and not self._genres.rows():
            self._genres.setRows(_prep_art(self._db.genres()))
        self._update_stats()

    def _query_tracks(self, search_where: str, search_params: list) -> list[dict]:
        where, params = search_where, list(search_params)
        order = build_order(self._sort_field or None, self._sort_asc)
        limit = 0
        kind = self._detail.get("kind")
        if self._section == "smart" and not self._detail:
            playlist = self._db.smart_playlist(self._smart_id)
            if playlist:
                s_where, s_params, s_order, limit = build_smart(playlist["spec"])
                where = f"({s_where}) AND ({where})"
                params = list(s_params) + params
                if not self._sort_field:
                    order = s_order
        elif kind == "album":
            where += " AND album = ? AND albumartist = ?"
            params += [self._detail["album"], self._detail["artist"]]
        elif kind == "artist":
            where += " AND albumartist = ?"
            params.append(self._detail["artist"])
        elif kind == "genre":
            where += " AND genre = ?"
            params.append(self._detail["genre"])
        elif not self._sort_field:
            order = build_order("title", True)
        return self._db.tracks(where, params, order, limit)

    def _update_stats(self):
        if self._section == "albums" and not self._detail:
            n = self._albums.count
            self._stats = f"{_fmt_int(n)} álbum{'es' if n != 1 else ''}"
        elif self._section == "artists" and not self._detail:
            n = self._artists.count
            self._stats = f"{_fmt_int(n)} artista{'s' if n != 1 else ''}"
        elif self._section == "genres" and not self._detail:
            n = self._genres.count
            self._stats = f"{_fmt_int(n)} género{'s' if n != 1 else ''}"
        else:
            rows = self._tracks.rows()
            n = len(rows)
            if n == 0:
                self._stats = "Sin canciones"
            else:
                duration = sum(r["duration"] for r in rows)
                size = sum(r["size"] for r in rows)
                self._stats = (
                    f"{_fmt_int(n)} canci{'ones' if n != 1 else 'ón'}, "
                    f"{_fmt_duration(duration)}, {_fmt_size(size)}"
                )
        self.statsChanged.emit()

    # ----------------------------------------------------------- reproducción
    @Slot(int)
    def playRow(self, index: int):
        rows = self._tracks.rows()
        if 0 <= index < len(rows):
            self._player.set_queue(rows, index)

    @Slot(bool)
    def playAll(self, shuffle: bool):
        rows = self._tracks.rows()
        if not rows:
            return
        self._player.shuffle = shuffle
        self._player.set_queue(rows, random.randrange(len(rows)) if shuffle else 0)

    @Slot(str, str, bool)
    def playAlbum(self, album: str, artist: str, shuffle: bool):
        rows = _prep_tracks(
            self._db.tracks("album = ? AND albumartist = ?", [album, artist], build_order(None))
        )
        if rows:
            self._player.shuffle = shuffle
            self._player.set_queue(rows, random.randrange(len(rows)) if shuffle else 0)

    @Slot(int)
    def enqueueRow(self, index: int):
        rows = self._tracks.rows()
        if 0 <= index < len(rows):
            self._player.enqueue([rows[index]])

    @Slot(int)
    def playNextRow(self, index: int):
        rows = self._tracks.rows()
        if 0 <= index < len(rows):
            self._player.play_next([rows[index]])

    @Slot(int)
    def toggleFavoriteRow(self, index: int):
        rows = self._tracks.rows()
        if 0 <= index < len(rows):
            self.setFavorite(rows[index]["id"], not rows[index]["favorite"])

    @Slot(int, bool)
    def setFavorite(self, track_id: int, value: bool):
        self._db.set_favorite(track_id, value)
        self._tracks.updateWhere("id", track_id, favorite=value)
        self._player.update_track(track_id, favorite=value)

    @Slot()
    def toggleCurrentFavorite(self):
        track = self._player.currentTrack
        if track:
            self.setFavorite(track["id"], not track["favorite"])

    def _on_play_counted(self, track_id: int):
        count = self._db.register_play(track_id)
        self._tracks.updateWhere("id", track_id, play_count=count)
        self._player.update_track(track_id, play_count=count)

    # ----------------------------------------------------------- carpetas y escaneo
    @staticmethod
    def _to_path(value: str) -> str:
        url = QUrl(value)
        return url.toLocalFile() if url.isLocalFile() else value

    @Slot(str)
    def addFolder(self, folder: str):
        path = self._to_path(folder)
        if not path or not os.path.isdir(path):
            self.toast.emit("La carpeta no existe")
            return
        folders = list(self._settings.get("folders"))
        if path not in folders:
            folders.append(path)
            self._settings.set("folders", folders)
            self.foldersChanged.emit()
        self.rescan()

    @Slot(str)
    def removeFolder(self, folder: str):
        folders = [f for f in self._settings.get("folders") if f != folder]
        self._settings.set("folders", folders)
        self.foldersChanged.emit()
        self.rescan()

    @Slot()
    def rescan(self):
        if self._scanning:
            return
        folders = [f for f in self._settings.get("folders") if os.path.isdir(f)]
        self._scan_thread = ScanThread(self._db.path, folders, self)
        self._scan_thread.progress.connect(self._on_scan_progress)
        self._scan_thread.finishedScan.connect(self._on_scan_finished)
        self._scanning = True
        self._scan_progress = 0.0
        self.scanningChanged.emit()
        self.scanProgressChanged.emit()
        self._scan_thread.start()

    def _on_scan_progress(self, done: int, total: int):
        self._scan_progress = done / total if total else 0.0
        self.scanProgressChanged.emit()

    def _on_scan_finished(self, added: int, updated: int, removed: int):
        self._scanning = False
        self.scanningChanged.emit()
        self._reload_smart()
        self.refresh()
        parts = []
        if added:
            parts.append(f"{added} nueva{'s' if added != 1 else ''}")
        if updated:
            parts.append(f"{updated} actualizada{'s' if updated != 1 else ''}")
        if removed:
            parts.append(f"{removed} eliminada{'s' if removed != 1 else ''}")
        self.toast.emit("Biblioteca actualizada: " + ", ".join(parts) if parts else "La biblioteca está al día")

    def wait_for_scan(self):
        if self._scan_thread is not None:
            self._scan_thread.wait()

    # ----------------------------------------------------------- playlists inteligentes
    def _reload_smart(self):
        rows = [
            {"id": p["id"], "name": p["name"], "icon": p["icon"], "builtin": p["builtin"]}
            for p in self._db.smart_playlists()
        ]
        self._smart.setRows(rows)
        self.smartChanged.emit()

    @Slot(str, str, str, str, str, int, result=bool)
    def createSmartPlaylist(self, name, field, op, value, order, limit):
        name = name.strip()
        if not name or field not in SMART_FIELD_COLUMNS:
            self.toast.emit("Escribe un nombre para la playlist")
            return False
        value = value.strip()
        if field not in ("favorite",) and value == "":
            self.toast.emit("Escribe un valor para la regla")
            return False
        if field == "favorite":
            value, op = "1", "eq"
        if field in ("added_days", "played_days"):
            op = "within"
        spec = {
            "match": "all",
            "rules": [{"field": field, "op": op, "value": value}],
            "order": order if order in ORDERABLE else "title",
            "dir": "desc" if order in ("play_count", "added_at", "last_played") else "asc",
            "limit": max(0, int(limit)),
        }
        try:
            build_smart(spec)
            float(value) if field in ("year", "play_count", "favorite", "added_days", "played_days") else None
        except (ValueError, TypeError):
            self.toast.emit("El valor no es válido para ese campo")
            return False
        new_id = self._db.add_smart_playlist(name, spec)
        self._reload_smart()
        self.openSmart(new_id)
        return True

    @Slot(int)
    def deleteSmartPlaylist(self, smart_id: int):
        self._db.delete_smart_playlist(smart_id)
        self._reload_smart()
        if self._section == "smart" and self._smart_id == smart_id:
            self.setSection("songs")
