"""Controlador de la biblioteca: secciones, búsqueda, orden, detalle, carpetas y escaneo."""
from __future__ import annotations

import os
import random

from PySide6.QtCore import Property, QObject, QStandardPaths, QUrl, Signal, Slot

from .db import ORDERABLE, PLAYLIST_MEMBERS, Database, build_order, build_smart, playlist_order
from .models import DictListModel
from .player import TRACK_FIELDS, Player
from .scanner import ScanThread
from .tags import EDITABLE, TagError, write_tags
from .settings import Settings
from .translator import I18n

ALBUM_FIELDS = ["album", "artist", "art", "n", "year", "duration"]
ARTIST_FIELDS = ["artist", "art", "n", "albums"]
GENRE_FIELDS = ["genre", "art", "n", "artists"]
SMART_FIELDS = ["id", "name", "icon", "builtin"]
PLAYLIST_FIELDS = ["id", "name", "art", "n", "duration"]

SMART_FIELD_COLUMNS = {
    "genre": "genre", "artist": "artist", "album": "album", "title": "title",
    "year": "year", "play_count": "play_count", "favorite": "favorite",
    "added_days": "added_days", "played_days": "played_days",
}
NUMERIC_FIELDS = ("year", "play_count", "favorite", "added_days", "played_days")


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


def _like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class Library(QObject):
    sectionChanged = Signal()
    titleChanged = Signal()
    detailChanged = Signal()
    searchChanged = Signal()
    sortChanged = Signal()
    statsChanged = Signal()
    scanningChanged = Signal()
    scanProgressChanged = Signal()
    foldersChanged = Signal()
    smartChanged = Signal()
    toast = Signal(str)

    def __init__(self, db: Database, settings: Settings, player: Player, i18n: I18n, parent=None):
        super().__init__(parent)
        self._db = db
        self._settings = settings
        self._player = player
        self._i18n = i18n

        self._tracks = DictListModel(TRACK_FIELDS, self)
        self._albums = DictListModel(ALBUM_FIELDS, self)
        self._artists = DictListModel(ARTIST_FIELDS, self)
        self._genres = DictListModel(GENRE_FIELDS, self)
        self._smart = DictListModel(SMART_FIELDS, self)
        self._playlists = DictListModel(PLAYLIST_FIELDS, self)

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
        self._rescan_pending = False

        player.playCounted.connect(self._on_play_counted)
        i18n.changed.connect(self._on_language_changed)
        self._reload_smart()
        self.refresh()
        if self._settings.get("folders") and (
            self._db.track_count() == 0 or self._settings.get("scan_on_start")
        ):
            self.rescan()

    # ----------------------------------------------------------- modelos
    trackModel = Property(QObject, lambda self: self._tracks, constant=True)
    albumModel = Property(QObject, lambda self: self._albums, constant=True)
    artistModel = Property(QObject, lambda self: self._artists, constant=True)
    genreModel = Property(QObject, lambda self: self._genres, constant=True)
    smartModel = Property(QObject, lambda self: self._smart, constant=True)
    playlistModel = Property(QObject, lambda self: self._playlists, constant=True)

    # ----------------------------------------------------------- estado
    section = Property(str, lambda self: self._section, notify=sectionChanged)
    smartId = Property(int, lambda self: self._smart_id, notify=sectionChanged)
    detail = Property("QVariantMap", lambda self: dict(self._detail), notify=detailChanged)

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

    @Property(str, notify=titleChanged)
    def viewTitle(self):
        if self._section == "smart":
            playlist = self._db.smart_playlist(self._smart_id)
            return self._smart_name(playlist) if playlist else ""
        return self._i18n.t("nav.songs")

    sortField = Property(str, lambda self: self._sort_field, notify=sortChanged)
    sortAscending = Property(bool, lambda self: self._sort_asc, notify=sortChanged)
    statsText = Property(str, lambda self: self._stats, notify=statsChanged)
    scanning = Property(bool, lambda self: self._scanning, notify=scanningChanged)
    scanProgress = Property(float, lambda self: self._scan_progress, notify=scanProgressChanged)
    hasLibrary = Property(bool, lambda self: self._db.track_count() > 0, notify=statsChanged)

    @Property("QVariantList", notify=foldersChanged)
    def foldersInfo(self):
        """Carpetas configuradas con su número de canciones y si están disponibles."""
        info = []
        for folder in self._settings.get("folders"):
            pattern = _like(folder.rstrip(os.sep)) + os.sep + "%"
            count = self._db.conn.execute(
                "SELECT COUNT(*) FROM tracks WHERE path LIKE ? ESCAPE '\\'", (pattern,)
            ).fetchone()[0]
            info.append({"path": folder, "count": count, "available": os.path.isdir(folder)})
        return info

    @Property(str, constant=True)
    def defaultMusicFolder(self):
        path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MusicLocation)
        return path if path and os.path.isdir(path) else ""

    def _on_language_changed(self):
        self._reload_smart()
        self._update_stats()
        self.titleChanged.emit()
        self.foldersChanged.emit()

    # ----------------------------------------------------------- navegación
    def _reset_view(self, section: str, smart_id: int = 0):
        self._section = section
        self._smart_id = smart_id
        self._detail = {}
        self._sort_field = ""
        self._sort_asc = True
        self.sectionChanged.emit()
        self.titleChanged.emit()
        self.detailChanged.emit()
        self.sortChanged.emit()
        self.refresh()

    @Slot(str)
    def setSection(self, name: str):
        self._reset_view(name)

    @Slot(int)
    def openSmart(self, smart_id: int):
        self._reset_view("smart", smart_id)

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
            "kind": "artist", "title": artist, "art": info.get("art", ""), "year": 0,
            "artist": artist, "albums": info.get("albums", 0), "n": info.get("n", 0),
        })

    @Slot(str)
    def openGenre(self, genre: str):
        info = next((g for g in self._genres.rows() if g["genre"] == genre), {})
        self._open_detail({
            "kind": "genre", "title": genre, "art": info.get("art", ""), "year": 0,
            "genre": genre, "n": info.get("n", 0),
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
            like = "%" + _like(word) + "%"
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
        elif self._section == "playlists" and not self._detail:
            words = self._search.lower().split()
            rows = _prep_art(self._db.playlists())
            self._playlists.setRows([r for r in rows if all(w in r["name"].lower() for w in words)])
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
        elif kind == "playlist":
            where += " AND " + PLAYLIST_MEMBERS
            params.append(self._detail["id"])
            if not self._sort_field:
                order = playlist_order(self._detail["id"])
        elif not self._sort_field:
            order = build_order("title", True)
        return self._db.tracks(where, params, order, limit)

    # ----------------------------------------------------------- textos
    def _fmt_duration(self, seconds: float) -> str:
        if seconds < 3600:
            return self._i18n.plural("dur.minutes", max(1, round(seconds / 60)))
        if seconds < 2 * 86400:
            return self._i18n.t("dur.hours", f"{seconds / 3600:.1f}")
        return self._i18n.t("dur.days", f"{seconds / 86400:.1f}")

    @staticmethod
    def _fmt_size(size: float) -> str:
        gb = size / 1024 ** 3
        if gb >= 1:
            return f"{gb:.1f} GB"
        return f"{size / 1024 ** 2:.0f} MB"

    def _update_stats(self):
        plural = self._i18n.plural
        if self._section == "albums" and not self._detail:
            self._stats = plural("count.albums", self._albums.count)
        elif self._section == "artists" and not self._detail:
            self._stats = plural("count.artists", self._artists.count)
        elif self._section == "genres" and not self._detail:
            self._stats = plural("count.genres", self._genres.count)
        elif self._section == "playlists" and not self._detail:
            self._stats = plural("count.playlists", self._playlists.count)
        else:
            rows = self._tracks.rows()
            if not rows:
                self._stats = self._i18n.t("stats.none")
            else:
                duration = sum(r["duration"] for r in rows)
                size = sum(r["size"] for r in rows)
                self._stats = (
                    f"{plural('count.songs', len(rows))}, {self._fmt_duration(duration)}, "
                    f"{self._fmt_size(size)}"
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

    @Slot(int, result=int)
    def trackIdAt(self, index: int):
        """Id de la canción de la fila `index` (0 si no existe)."""
        rows = self._tracks.rows()
        return rows[index]["id"] if 0 <= index < len(rows) else 0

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


    # ----------------------------------------------------------- editar etiquetas
    @Slot(int, result="QVariantMap")
    def trackInfo(self, index: int):
        """Datos editables de la fila `index` de la tabla de canciones, para llenar el formulario."""
        rows = self._tracks.rows()
        if not 0 <= index < len(rows):
            return {}
        row = rows[index]
        return {key: row.get(key, "") for key in EDITABLE} | {"id": row["id"], "path": row["path"]}

    @Slot(int, "QVariantMap", result=str)
    def saveTrackInfo(self, index: int, fields):
        """Escribe las etiquetas en el archivo y en la biblioteca. Devuelve "" si salió bien o el error."""
        rows = self._tracks.rows()
        if not 0 <= index < len(rows):
            return self._i18n.t("info.err_gone")
        row = rows[index]
        path = row["path"]
        if not os.path.exists(path):
            return self._i18n.t("player.file_missing")

        changes = {}
        for key in EDITABLE:
            value = fields.get(key, row.get(key, ""))
            if key in ("year", "track_no"):
                text = str(value).strip()
                changes[key] = int(text) if text.isdigit() else 0
            else:
                changes[key] = str(value).strip()
        # mismas reglas que al escanear
        if not changes["title"]:
            changes["title"] = os.path.splitext(os.path.basename(path))[0]
        if not changes["albumartist"]:
            changes["albumartist"] = changes["artist"]

        try:
            write_tags(path, {**changes, "albumartist": fields.get("albumartist", "").strip()})
        except TagError as err:
            return self._i18n.t(err.code)

        st = os.stat(path)
        self._db.update_tags(row["id"], changes, st.st_mtime, st.st_size)
        self._player.update_track(row["id"], **changes)
        self.refresh()
        self.toast.emit(self._i18n.t("info.saved"))
        return ""


        # ----------------------------------------------------------- borrar canciones
    @Slot(int, result=str)
    def trackPath(self, index: int):
        """Ruta del archivo de la fila `index` (para mostrarla en la confirmación)."""
        rows = self._tracks.rows()
        return rows[index]["path"] if 0 <= index < len(rows) else ""

    @Slot(int, result=str)
    def deleteTrack(self, index: int):
        """BORRA el archivo del disco y la canción de la biblioteca. Devuelve "" o el error."""
        rows = self._tracks.rows()
        if not 0 <= index < len(rows):
            return self._fail("info.err_gone")
        row = rows[index]
        try:
            os.remove(row["path"])
        except FileNotFoundError:
            pass                                  # ya no estaba: solo falta limpiar la biblioteca
        except PermissionError:
            return self._fail("del.err_perm")
        except OSError:
            return self._fail("del.err_failed")
        self._db.delete_track(row["id"])
        self._player.remove_track(row["id"])
        self.refresh()
        self.toast.emit(self._i18n.t("del.done"))
        return ""

    def _fail(self, key: str) -> str:
        text = self._i18n.t(key)
        self.toast.emit(text)
        return text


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
            self.toast.emit(self._i18n.t("folder.missing"))
            return
        path = os.path.normpath(path)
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
            self._rescan_pending = True  # se repite al terminar, con las carpetas ya actualizadas
            return
        configured = list(self._settings.get("folders"))
        available = [f for f in configured if os.path.isdir(f)]
        missing = [f for f in configured if not os.path.isdir(f)]
        self._scan_thread = ScanThread(self._db.path, available, missing, self)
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
        self.foldersChanged.emit()
        if self._rescan_pending:
            self._rescan_pending = False
            self.rescan()
            return
        parts = []
        if added:
            parts.append(self._i18n.plural("scan.new", added))
        if updated:
            parts.append(self._i18n.plural("scan.updated", updated))
        if removed:
            parts.append(self._i18n.plural("scan.removed", removed))
        self.toast.emit(
            self._i18n.t("scan.done", ", ".join(parts)) if parts else self._i18n.t("scan.uptodate")
        )

    def wait_for_scan(self):
        if self._scan_thread is not None:
            self._scan_thread.wait()

    # ----------------------------------------------------------- playlists inteligentes
    def _smart_name(self, playlist: dict) -> str:
        if playlist["builtin"]:
            return self._i18n.t(f"smart.builtin.{playlist['position']}")
        return playlist["name"]

    def _reload_smart(self):
        rows = [
            {"id": p["id"], "name": self._smart_name(p), "icon": p["icon"], "builtin": p["builtin"]}
            for p in self._db.smart_playlists()
        ]
        self._smart.setRows(rows)
        self.smartChanged.emit()
        self.titleChanged.emit()

    @Slot(str, str, str, str, str, int, result=bool)
    def createSmartPlaylist(self, name, field, op, value, order, limit):
        t = self._i18n.t
        name = name.strip()
        if not name or field not in SMART_FIELD_COLUMNS:
            self.toast.emit(t("smart.err_name"))
            return False
        value = value.strip()
        if field != "favorite" and value == "":
            self.toast.emit(t("smart.err_value"))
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
            if field in NUMERIC_FIELDS:
                float(value)
        except (ValueError, TypeError):
            self.toast.emit(t("smart.err_invalid"))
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

                # ----------------------------------------------------------- playlists manuales
    def _playlist_name_taken(self, name: str, ignore_id: int = 0) -> bool:
        wanted = name.casefold()
        return any(
            p["name"].casefold() == wanted and p["id"] != ignore_id for p in self._db.playlists()
        )

    @Slot(int)
    def openPlaylist(self, playlist_id: int):
        info = next((p for p in self._db.playlists() if p["id"] == playlist_id), None)
        if info is None:
            return
        if self._section != "playlists":
            self._reset_view("playlists")
        self._open_detail({
            "kind": "playlist", "id": playlist_id, "title": info["name"],
            "art": _art_url(info["art"]), "year": 0, "n": info["n"],
        })

    @Slot(str, result=bool)
    def createPlaylist(self, name):
        name = name.strip()
        if not name:
            self.toast.emit(self._i18n.t("pl.err_name"))
            return False
        if self._playlist_name_taken(name):
            self.toast.emit(self._i18n.t("pl.err_exists"))
            return False
        self.openPlaylist(self._db.add_playlist(name))
        return True

    @Slot(int, str, result=bool)
    def renamePlaylist(self, playlist_id, name):
        name = name.strip()
        if not name:
            self.toast.emit(self._i18n.t("pl.err_name"))
            return False
        if self._playlist_name_taken(name, playlist_id):
            self.toast.emit(self._i18n.t("pl.err_exists"))
            return False
        self._db.rename_playlist(playlist_id, name)
        if self._detail.get("kind") == "playlist" and self._detail.get("id") == playlist_id:
            self._detail = {**self._detail, "title": name}
            self.detailChanged.emit()
        self.refresh()
        return True

    @Slot(int)
    def deletePlaylist(self, playlist_id: int):
        self._db.delete_playlist(playlist_id)
        if self._detail.get("kind") == "playlist" and self._detail.get("id") == playlist_id:
            self.back()
        else:
            self.refresh()

    @Slot(result="QVariantList")
    def playlistChoices(self):
        """Todas las playlists manuales, para el selector de 'Agregar a playlist'."""
        return [{"id": p["id"], "name": p["name"], "n": p["n"]} for p in self._db.playlists()]

    @Slot(int, int)
    def addToPlaylist(self, playlist_id: int, track_id: int):
        info = next((p for p in self._db.playlists() if p["id"] == playlist_id), None)
        if info is None or track_id <= 0:
            return
        added = self._db.add_to_playlist(playlist_id, [track_id])
        self.toast.emit(self._i18n.t("pl.added" if added else "pl.already", info["name"]))
        if self._section == "playlists":
            self.refresh()


    @Slot(int)
    def removeFromPlaylistRow(self, index: int):
        """Quita la canción de esa fila de la playlist que está abierta."""
        if self._detail.get("kind") != "playlist":
            return
        track_id = self.trackIdAt(index)
        if track_id <= 0:
            return
        self._db.remove_from_playlist(self._detail["id"], track_id)
        self.refresh()

    @Slot(str, int, result=bool)
    def createPlaylistWith(self, name, track_id):
        """Crea una playlist y le agrega una canción, sin cambiar de pantalla."""
        name = name.strip()
        if not name:
            self.toast.emit(self._i18n.t("pl.err_name"))
            return False
        if self._playlist_name_taken(name):
            self.toast.emit(self._i18n.t("pl.err_exists"))
            return False
        self.addToPlaylist(self._db.add_playlist(name), track_id)
        return True
