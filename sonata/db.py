"""Base de datos SQLite de la biblioteca y motor de reglas de playlists inteligentes."""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

from .paths import data_dir

TRACK_COLUMNS = [
    "id", "path", "title", "artist", "album", "albumartist", "genre", "year",
    "track_no", "disc_no", "duration", "bitrate", "size", "play_count",
    "last_played", "favorite", "art", "added_at",
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS tracks(
    id INTEGER PRIMARY KEY,
    path TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    artist TEXT NOT NULL DEFAULT '',
    album TEXT NOT NULL DEFAULT '',
    albumartist TEXT NOT NULL DEFAULT '',
    genre TEXT NOT NULL DEFAULT '',
    year INTEGER NOT NULL DEFAULT 0,
    track_no INTEGER NOT NULL DEFAULT 0,
    disc_no INTEGER NOT NULL DEFAULT 1,
    duration REAL NOT NULL DEFAULT 0,
    bitrate INTEGER NOT NULL DEFAULT 0,
    size INTEGER NOT NULL DEFAULT 0,
    mtime REAL NOT NULL DEFAULT 0,
    added_at REAL NOT NULL DEFAULT 0,
    play_count INTEGER NOT NULL DEFAULT 0,
    last_played REAL NOT NULL DEFAULT 0,
    favorite INTEGER NOT NULL DEFAULT 0,
    art TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_tracks_album ON tracks(albumartist, album);
CREATE INDEX IF NOT EXISTS idx_tracks_genre ON tracks(genre);
CREATE INDEX IF NOT EXISTS idx_tracks_added ON tracks(added_at);

CREATE TABLE IF NOT EXISTS smart_playlists(
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    icon TEXT NOT NULL DEFAULT 'smart',
    spec TEXT NOT NULL,
    builtin INTEGER NOT NULL DEFAULT 0,
    position INTEGER NOT NULL DEFAULT 0
);
"""

BUILTIN_SMART = [
    ("Más escuchadas", "star",
     {"match": "all", "rules": [{"field": "play_count", "op": "gt", "value": 0}],
      "order": "play_count", "dir": "desc", "limit": 50}),
    ("Agregadas recientemente", "add",
     {"match": "all", "rules": [{"field": "added_days", "op": "within", "value": 30}],
      "order": "added_at", "dir": "desc", "limit": 100}),
    ("Reproducidas recientemente", "history",
     {"match": "all", "rules": [{"field": "played_days", "op": "within", "value": 14}],
      "order": "last_played", "dir": "desc", "limit": 50}),
    ("Nunca reproducidas", "note",
     {"match": "all", "rules": [{"field": "play_count", "op": "eq", "value": 0}],
      "order": "added_at", "dir": "desc", "limit": 0}),
    ("Favoritas", "favorite",
     {"match": "all", "rules": [{"field": "favorite", "op": "eq", "value": 1}],
      "order": "title", "dir": "asc", "limit": 0}),
]

TEXT_FIELDS = {"title", "artist", "album", "genre"}
NUM_FIELDS = {"year", "play_count", "duration", "favorite"}
DAY_FIELDS = {"added_days": "added_at", "played_days": "last_played"}
ORDERABLE = {
    "title", "artist", "album", "genre", "year", "duration", "play_count",
    "added_at", "last_played", "track_no",
}
NATURAL_ORDER = (
    "albumartist COLLATE NOCASE, year, album COLLATE NOCASE, disc_no, track_no, "
    "title COLLATE NOCASE"
)


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def rule_sql(rule: dict) -> tuple[str, list]:
    field, op, value = rule["field"], rule["op"], rule["value"]
    if field in TEXT_FIELDS:
        text = str(value)
        if op == "is":
            return f"{field} = ? COLLATE NOCASE", [text]
        if op == "starts":
            return f"{field} LIKE ? ESCAPE '\\'", [_escape_like(text) + "%"]
        return f"{field} LIKE ? ESCAPE '\\'", ["%" + _escape_like(text) + "%"]
    if field in NUM_FIELDS:
        symbol = {"gt": ">", "lt": "<", "eq": "="}.get(op)
        if symbol is None:
            raise ValueError(f"operador inválido: {op}")
        return f"{field} {symbol} ?", [float(value)]
    if field in DAY_FIELDS:
        column = DAY_FIELDS[field]
        since = time.time() - float(value) * 86400
        return f"({column} > 0 AND {column} >= ?)", [since]
    raise ValueError(f"campo inválido: {field}")


def build_order(field: str | None, ascending: bool = True) -> str:
    if not field or field not in ORDERABLE:
        return NATURAL_ORDER
    direction = "ASC" if ascending else "DESC"
    return f"{field} COLLATE NOCASE {direction}, {NATURAL_ORDER}"


def build_smart(spec: dict) -> tuple[str, list, str, int]:
    clauses: list[str] = []
    params: list = []
    for rule in spec.get("rules", []):
        try:
            sql, p = rule_sql(rule)
        except (KeyError, ValueError, TypeError):
            continue
        clauses.append(f"({sql})")
        params.extend(p)
    joiner = " OR " if spec.get("match") == "any" else " AND "
    where = joiner.join(clauses) if clauses else "1=1"
    order_field = spec.get("order")
    order = build_order(order_field, spec.get("dir", "asc") == "asc")
    return where, params, order, int(spec.get("limit") or 0)


class Database:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else data_dir() / "library.db"
        self.conn = self.connect()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def init(self):
        with self.conn:
            self.conn.executescript(SCHEMA)
            # el artista desconocido ahora se guarda vacío y se traduce al mostrarlo
            for column in ("artist", "albumartist"):
                self.conn.execute(
                    f"UPDATE tracks SET {column} = '' WHERE {column} = 'Artista desconocido'"
                )
            have = self.conn.execute(
                "SELECT COUNT(*) FROM smart_playlists WHERE builtin = 1"
            ).fetchone()[0]
            if not have:
                for pos, (name, icon, spec) in enumerate(BUILTIN_SMART):
                    self.conn.execute(
                        "INSERT INTO smart_playlists(name, icon, spec, builtin, position) "
                        "VALUES (?, ?, ?, 1, ?)",
                        (name, icon, json.dumps(spec), pos),
                    )

    # --- consultas ----------------------------------------------------
    def tracks(self, where="1=1", params=(), order=NATURAL_ORDER, limit=0) -> list[dict]:
        cols = ", ".join(TRACK_COLUMNS)
        sql = f"SELECT {cols} FROM tracks WHERE {where} ORDER BY {order}"
        if limit:
            sql += f" LIMIT {int(limit)}"
        return [dict(r) for r in self.conn.execute(sql, params)]

    def albums(self, where="1=1", params=()) -> list[dict]:
        sql = (
            "SELECT album, albumartist AS artist, MAX(art) AS art, COUNT(*) AS n, "
            "MAX(year) AS year, SUM(duration) AS duration FROM tracks "
            f"WHERE album != '' AND ({where}) GROUP BY album, albumartist "
            "ORDER BY (albumartist = ''), albumartist COLLATE NOCASE, MAX(year), album COLLATE NOCASE"
        )
        return [dict(r) for r in self.conn.execute(sql, params)]

    def artists(self, where="1=1", params=()) -> list[dict]:
        sql = (
            "SELECT albumartist AS artist, MAX(art) AS art, COUNT(*) AS n, "
            "COUNT(DISTINCT album) AS albums FROM tracks "
            f"WHERE ({where}) GROUP BY albumartist ORDER BY (albumartist = ''), albumartist COLLATE NOCASE"
        )
        return [dict(r) for r in self.conn.execute(sql, params)]

    def genres(self, where="1=1", params=()) -> list[dict]:
        sql = (
            "SELECT genre, MAX(art) AS art, COUNT(*) AS n, COUNT(DISTINCT albumartist) AS artists "
            f"FROM tracks WHERE genre != '' AND ({where}) GROUP BY genre "
            "ORDER BY genre COLLATE NOCASE"
        )
        return [dict(r) for r in self.conn.execute(sql, params)]

    def track_count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM tracks").fetchone()[0]

    # --- playlists inteligentes -------------------------------------------
    def smart_playlists(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, name, icon, spec, builtin, position FROM smart_playlists "
            "ORDER BY builtin DESC, position, id"
        )
        out = []
        for r in rows:
            d = dict(r)
            d["spec"] = json.loads(d["spec"])
            d["builtin"] = bool(d["builtin"])
            out.append(d)
        return out

    def smart_playlist(self, smart_id: int) -> dict | None:
        for p in self.smart_playlists():
            if p["id"] == smart_id:
                return p
        return None

    def add_smart_playlist(self, name: str, spec: dict, icon: str = "smart") -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO smart_playlists(name, icon, spec, builtin, position) "
                "VALUES (?, ?, ?, 0, 100)",
                (name, icon, json.dumps(spec)),
            )
        return int(cur.lastrowid)

    def delete_smart_playlist(self, smart_id: int):
        with self.conn:
            self.conn.execute(
                "DELETE FROM smart_playlists WHERE id = ? AND builtin = 0", (smart_id,)
            )

    # --- escrituras puntuales -----------------------------------------
    def register_play(self, track_id: int) -> int:
        with self.conn:
            self.conn.execute(
                "UPDATE tracks SET play_count = play_count + 1, last_played = ? WHERE id = ?",
                (time.time(), track_id),
            )
        row = self.conn.execute(
            "SELECT play_count, last_played FROM tracks WHERE id = ?", (track_id,)
        ).fetchone()
        return int(row["play_count"]) if row else 0

    def update_tags(self, track_id: int, changes: dict, mtime: float, size: int):
        """Guarda en la biblioteca las etiquetas editadas (y la nueva fecha/tamaño del archivo)."""
        allowed = ("title", "artist", "albumartist", "album", "genre", "year", "track_no")
        cols = [c for c in changes if c in allowed]
        sets = ", ".join(f"{c} = ?" for c in cols)
        values = [changes[c] for c in cols]
        with self.conn:
            self.conn.execute(
                f"UPDATE tracks SET {sets}, mtime = ?, size = ? WHERE id = ?",
                (*values, mtime, size, track_id),
            )

    def delete_track(self, track_id: int):
        """Quita una canción de la biblioteca (no toca el archivo)."""
        with self.conn:
            self.conn.execute("DELETE FROM tracks WHERE id = ?", (track_id,))

    def set_favorite(self, track_id: int, value: bool):
        with self.conn:
            self.conn.execute(
                "UPDATE tracks SET favorite = ? WHERE id = ?", (1 if value else 0, track_id)
            )
