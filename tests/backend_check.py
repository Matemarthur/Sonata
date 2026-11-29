"""Prueba del backend sin interfaz: escaneo, consultas, playlists, espectro y filtros."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["SONATA_HOME"] = tempfile.mkdtemp(prefix="sonata-home-")

from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer
from PySide6.QtGui import QGuiApplication

from sonata.db import Database
from sonata.engine import build_filters
from sonata.library import Library
from sonata.player import Player
from sonata.settings import Settings
from sonata.visualizer import Visualizer, analyze

MUSIC = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sonata-test/music"

app = QGuiApplication([])
settings = Settings()
db = Database()
db.init()
player = Player(settings)
viz = Visualizer(player)
lib = Library(db, settings, player)
print("motor:", player.engineName, "|", player.engineError or "ok")


def pump(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


lib.addFolder(MUSIC)
t0 = time.time()
while lib.scanning and time.time() - t0 < 120:
    pump(100)
print("escaneo: %.1fs, canciones=%d" % (time.time() - t0, db.track_count()))
assert db.track_count() == 29, db.track_count()

rows = lib.trackModel.rows()
print("stats:", lib.statsText)
print("primera:", rows[0]["title"], "|", rows[0]["artist"], "|", rows[0]["album"], "| art:", bool(rows[0]["art"]))
lib.setSection("albums")
albums = lib.albumModel.rows()
print("álbumes:", [(a["album"], a["n"], bool(a["art"])) for a in albums])
assert len(albums) == 6 and all(a["art"] for a in albums)
lib.setSection("artists")
print("artistas:", [(a["artist"], a["albums"], a["n"]) for a in lib.artistModel.rows()])
lib.setSection("genres")
print("géneros:", [(g["genre"], g["n"]) for g in lib.genreModel.rows()])

lib.setSection("songs")
lib.search = "luna fuego"
print("búsqueda 'luna fuego':", [r["title"] for r in lib.trackModel.rows()])
assert len(lib.trackModel.rows()) == 4
lib.search = ""
lib.sortBy("year")
print("orden año asc, primeras:", [(r["year"], r["title"]) for r in lib.trackModel.rows()[:3]])

lib.openSmart(db.smart_playlists()[3]["id"])  # Nunca reproducidas
print("nunca reproducidas:", len(lib.trackModel.rows()))
assert len(lib.trackModel.rows()) == 29
ok = lib.createSmartPlaylist("Indie 2023", "genre", "is", "Indie", "title", 0)
print("playlist custom creada:", ok, "->", len(lib.trackModel.rows()), "pistas")
assert ok and len(lib.trackModel.rows()) == 9

# reproducción simulada: cola, siguiente, favoritos y conteo
lib.setSection("songs")
lib.playRow(3)
pump(200)
print("reproduciendo:", player.currentTrack["title"], "| playing:", player.playing, "| info:", player.currentInfo)
player.next()
print("siguiente:", player.currentTrack["title"])
lib.toggleCurrentFavorite()
print("favorita:", player.currentTrack["favorite"])
player.shuffle = True
print("shuffle cola:", [t["title"] for t in player.queueModel.rows()[:3]], "... idx", player.queueIndex)
player.shuffle = False
print("sin shuffle idx:", player.queueIndex)
player.seek(10)
pump(150)
print("posición tras seek:", round(player.position, 1))

# espectro
path = next(r["path"] for r in lib.trackModel.rows() if r["title"] == "Faro")
t0 = time.time()
frames = analyze(path)
print("espectro:", frames.shape, "%.2fs" % (time.time() - t0), "máx=%.2f media=%.2f" % (frames.max(), frames.mean()))
assert frames is not None and frames.shape[1] == 32 and frames.max() > 0.5

# filtros del ecualizador: ffmpeg debe aceptar la misma cadena que se le pasa a mpv
spec = build_filters(True, [6, 5, 4, 2, 0, 0, 0, 1, 2, 3], -3.0)
print("filtro:", spec)
graph = spec[len("lavfi=["):-1]
res = subprocess.run(
    ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-af", graph, "-f", "null", "-"],
    capture_output=True, text=True,
)
print("ffmpeg acepta el filtro:", res.returncode == 0, res.stderr.strip()[:200])
assert res.returncode == 0

player.shutdown()
print("TODO OK")
