"""Prueba del backend sin interfaz: escaneo, consultas, playlists, espectro, filtros, idiomas y preferencias."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HOME = tempfile.mkdtemp(prefix="sonata-home-")
os.environ["SONATA_HOME"] = HOME

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtGui import QGuiApplication

from sonata.db import Database
from sonata.engine import build_filters
from sonata.library import Library
from sonata.player import EQ_PRESETS, Player
from sonata.prefs import ACCENTS, THEMES, Preferences
from sonata.settings import Settings
from sonata.translator import I18n
from sonata.visualizer import Visualizer, analyze

MUSIC = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sonata-test/music"

app = QGuiApplication([])
settings = Settings()
settings.set("language", "es")
db = Database()
db.init()
i18n = I18n(settings)
prefs = Preferences(settings)
player = Player(settings, i18n, prefs)
viz = Visualizer(player)
lib = Library(db, settings, player, i18n)
print("motor:", player.engineName, "|", "ok" if not player.engineError else "sin libmpv (esperado en el sandbox)")


def pump(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def wait_scan():
    t0 = time.time()
    while lib.scanning and time.time() - t0 < 120:
        pump(50)


# ------------------------------------------------------------------ traducciones
print("\n== traducciones")
missing = i18n.missing_keys()
assert not missing["falta_en_en"] and not missing["falta_en_es"], missing
catalog = json.loads((ROOT / "sonata/locales/es.json").read_text("utf-8"))
used = set()
for path in list((ROOT / "qml").glob("*.qml")) + list((ROOT / "sonata").glob("*.py")):
    text = path.read_text("utf-8")
    for m in re.finditer(r'(?:Tr\.t|i18n\.t|_i18n\.t|\bt|translate)\(\s*"([a-z_.0-9]+)"', text):
        used.add(m.group(1))
    for m in re.finditer(r'(?:Tr\.p|plural)\(\s*"([a-z_.0-9]+)"', text):
        used.add(m.group(1) + ".one")
        used.add(m.group(1) + ".other")
dynamic = (
    [f"eq.preset.{k}" for k in list(EQ_PRESETS) + ["custom"]]
    + [f"theme.{k}" for k in THEMES if k != "system"] + ["theme.system"]
    + [f"accent.{k}" for k in ACCENTS]
    + [f"smart.builtin.{i}" for i in range(5)]
)
used = {k for k in used if not k.endswith(".")}  # prefijos de claves dinámicas: se comprueban abajo
unknown = sorted(k for k in used | set(dynamic) if k not in catalog)
print("claves en uso:", len(used | set(dynamic)), "| sin traducción:", unknown)
assert not unknown, unknown
i18n.language = "es"
assert i18n.plural("count.songs", 1) == "1 canción" and i18n.plural("count.songs", 3) == "3 canciones"
assert i18n.t("nav.scanning", 42) == "Escaneando… 42%"
i18n.language = "en"
assert i18n.plural("count.songs", 1) == "1 song" and i18n.plural("count.songs", 3) == "3 songs"
assert i18n.resolvedLanguage == "en"
i18n.language = "xx"  # inválido: se ignora
assert i18n.language == "en"
assert i18n.t("clave.que.no.existe") == "clave.que.no.existe"
i18n.language = "es"
print("plurales, parámetros, idioma inválido y clave inexistente: ok")

# ------------------------------------------------------------------ preferencias
print("\n== preferencias")
prefs.theme = "light"
assert prefs.theme == "light" and prefs.resolvedTheme == "light" and prefs.isLight
prefs.theme = "no-existe"
assert prefs.theme == "light"
prefs.theme = "system"
assert prefs.resolvedTheme in ("dark", "light")
prefs.theme = "midnight"
assert prefs.resolvedTheme == "midnight" and not prefs.isLight
prefs.accent = "teal"
prefs.accent = "rosa-inexistente"
assert prefs.accent == "teal"
prefs.coverAccent = False
prefs.showSpectrum = False
prefs.scanOnStart = False
settings.flush()
saved = json.loads(Path(settings.path).read_text("utf-8"))
print("guardado en disco:", {k: saved[k] for k in ("theme", "accent", "cover_accent", "show_spectrum", "scan_on_start", "language")})
assert saved["theme"] == "midnight" and saved["accent"] == "teal" and saved["cover_accent"] is False
prefs.theme = "dark"; prefs.coverAccent = True; prefs.showSpectrum = True; prefs.scanOnStart = True; prefs.accent = "orange"

# ------------------------------------------------------------------ escaneo
print("\n== escaneo y biblioteca")
lib.addFolder(MUSIC)
t0 = time.time()
wait_scan()
print("escaneo: %.1fs, canciones=%d" % (time.time() - t0, db.track_count()))
assert db.track_count() == 29, db.track_count()

rows = lib.trackModel.rows()
print("stats (es):", lib.statsText)
assert lib.statsText.startswith("29 canciones")
i18n.language = "en"
print("stats (en):", lib.statsText)
assert lib.statsText.startswith("29 songs")
i18n.language = "es"
unknown_rows = [r for r in rows if r["title"] == "grabacion sin etiquetas"]
assert unknown_rows and unknown_rows[0]["artist"] == "", "el artista desconocido debe guardarse vacío"

lib.setSection("albums")
albums = lib.albumModel.rows()
assert len(albums) == 6 and all(a["art"] for a in albums)
lib.setSection("artists")
artists = lib.artistModel.rows()
print("artistas:", [(a["artist"] or "(vacío)", a["albums"], a["n"]) for a in artists])
assert artists[-1]["artist"] == "", "el artista desconocido va al final"
lib.setSection("genres")
assert len(lib.genreModel.rows()) == 5

lib.setSection("songs")
lib.search = "luna fuego"
assert len(lib.trackModel.rows()) == 4
lib.search = ""
lib.sortBy("year")
assert lib.trackModel.rows()[1]["year"] == 2015

# detalle de artista: los números los calcula el controlador y el texto lo arma QML con plurales
lib.setSection("artists")
lib.openArtist("Luna Roja")
d = lib.detail
assert d["kind"] == "artist" and d["albums"] == 2 and d["n"] == 9, d
lib.openArtist("")
assert len(lib.trackModel.rows()) == 1
lib.setSection("songs")

# playlists integradas y traducidas
smart = db.smart_playlists()
lib.openSmart(smart[3]["id"])
assert len(lib.trackModel.rows()) == 29
assert lib.viewTitle == "Nunca reproducidas"
i18n.language = "en"
assert lib.viewTitle == "Never played", lib.viewTitle
assert [r["name"] for r in lib.smartModel.rows()][:2] == ["Most played", "Recently added"]
i18n.language = "es"
assert lib.smartModel.rows()[0]["name"] == "Más escuchadas"
ok = lib.createSmartPlaylist("Indie 2023", "genre", "is", "Indie", "title", 0)
assert ok and len(lib.trackModel.rows()) == 9 and lib.viewTitle == "Indie 2023"
print("playlists: integradas traducidas y personalizada creada: ok")

# ------------------------------------------------------------------ carpetas
print("\n== carpetas")
info = lib.foldersInfo
print("foldersInfo:", info)
assert len(info) == 1 and info[0]["count"] == 29 and info[0]["available"]

# carpeta anidada dentro de otra: no debe duplicar canciones
nested = str(Path(MUSIC) / "Luna Roja")
lib.addFolder(nested)
wait_scan()
assert db.track_count() == 29, db.track_count()
assert len(lib.foldersInfo) == 2
lib.removeFolder(nested)
wait_scan()
assert db.track_count() == 29 and len(lib.foldersInfo) == 1

# carpeta no disponible (disco desconectado): las canciones se conservan
tmp_lib = Path(tempfile.mkdtemp(prefix="sonata-usb-"))
shutil.copytree(MUSIC + "/Delta Verde", tmp_lib / "usb" / "Delta Verde")
lib.addFolder(str(tmp_lib / "usb"))
wait_scan()
usb_count = [f for f in lib.foldersInfo if f["path"].endswith("usb")][0]["count"]
assert usb_count == 6, usb_count
total_before = db.track_count()
shutil.move(str(tmp_lib / "usb"), str(tmp_lib / "usb-fuera"))  # "desconectar"
lib.rescan()
wait_scan()
usb = [f for f in lib.foldersInfo if f["path"].endswith("usb")][0]
print("disco desconectado:", usb, "| canciones totales:", db.track_count())
assert not usb["available"] and usb["count"] == 6 and db.track_count() == total_before
# quitar esa carpeta sí elimina sus canciones (y solo las suyas)
lib.removeFolder(usb["path"])
wait_scan()
assert db.track_count() == 29, db.track_count()
print("quitar carpeta: elimina solo sus canciones: ok")

# quitar mientras se escanea: se repite el escaneo al terminar
lib.addFolder(str(tmp_lib / "usb-fuera"))
lib.removeFolder(str(tmp_lib / "usb-fuera"))
wait_scan(); pump(300); wait_scan()
assert db.track_count() == 29, db.track_count()
print("agregar y quitar seguidos: ok")

# ------------------------------------------------------------------ migraciones
print("\n== migraciones")
db.conn.execute("UPDATE tracks SET artist='Artista desconocido', albumartist='Artista desconocido' WHERE title='grabacion sin etiquetas'")
db.conn.commit()
db.init()
row = db.conn.execute("SELECT artist, albumartist FROM tracks WHERE title='grabacion sin etiquetas'").fetchone()
assert row["artist"] == "" and row["albumartist"] == "", dict(row)
settings.set("eq_preset", "Rock")
player2 = Player(settings, i18n, prefs)
assert player2._eq_preset == "rock", player2._eq_preset
player2.shutdown()
print("artista desconocido y nombre de preset antiguo migrados: ok")

# ------------------------------------------------------------------ reproducción
print("\n== reproducción")
lib.setSection("songs")
lib.playRow(3)
pump(200)
print("reproduciendo:", player.currentTrack["title"], "| playing:", player.playing, "| info:", player.currentInfo)
assert player.playing
player.next()
lib.toggleCurrentFavorite()
assert player.currentTrack["favorite"]
player.shuffle = True
player.shuffle = False
player.seek(10)
pump(150)
assert abs(player.position - 10) < 1.5
player.applyPreset("rock")
assert player.eqPreset == "rock" and player.eqEnabled
player.setEqBand(0, 3)
assert player.eqPreset == "custom"
player.resetEq()
assert player.eqPreset == "flat"

# el color de la portada depende del tema y es None con portadas grises
prefs.theme = "dark"; pump(50)
dark_accent = player.accent.name()
prefs.theme = "light"; pump(50)
light_accent = player.accent.name()
print("acento de portada oscuro/claro:", dark_accent, light_accent, "| hasCoverAccent:", player.hasCoverAccent)
assert player.hasCoverAccent and dark_accent != light_accent
assert player.accent.lightnessF() < 0.5
prefs.theme = "dark"

# mensajes traducidos
msgs = []
player.message.connect(msgs.append)
player.enqueue([dict(player.currentTrack)])
i18n.language = "en"
player.play_next([dict(player.currentTrack)])
i18n.language = "es"
print("mensajes:", msgs)
assert msgs == ["Agregada a la cola (1)", "Playing next"], msgs

# ------------------------------------------------------------------ espectro y filtros
path = next(r["path"] for r in lib.trackModel.rows() if r["title"] == "Faro")
frames = analyze(path)
assert frames is not None and frames.shape[1] == 32 and frames.max() > 0.5
spec = build_filters(True, [6, 5, 4, 2, 0, 0, 0, 1, 2, 3], -3.0)
graph = spec[len("lavfi=["):-1]
res = subprocess.run(
    ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-af", graph, "-f", "null", "-"],
    capture_output=True, text=True,
)
assert res.returncode == 0, res.stderr
print("espectro %s y filtro de ecualizador aceptado por ffmpeg: ok" % (frames.shape,))

lib.wait_for_scan()
player.shutdown()
print("\nTODO OK")
