"""Corre la app completa en modo offscreen y guarda capturas de cada pantalla, en varios temas e idiomas."""
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["SONATA_HOME"] = tempfile.mkdtemp(prefix="sonata-shots-")

from PySide6.QtCore import QEventLoop, QObject, QTimer

from sonata.app import Context

MUSIC = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sonata-test/music"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/sonata-test/shots")
OUT.mkdir(parents=True, exist_ok=True)

ctx = Context([])
win = ctx.root_window
assert win is not None, "La interfaz no cargó"
win.resize(1280, 800)


def pump(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def shot(name, wait=450):
    pump(wait)
    path = OUT / f"{name}.png"
    win.grabWindow().save(str(path))
    print("captura:", path)


def find(name):
    return win.findChild(QObject, name)


def look(theme, lang):
    ctx.prefs.theme = theme
    ctx.i18n.language = lang
    pump(250)


def close_overlays():
    win.setProperty("nowPlaying", False)
    win.setProperty("settingsOpen", False)
    pump(350)


ctx.library.addFolder(MUSIC)
t0 = time.time()
while ctx.library.scanning and time.time() - t0 < 60:
    pump(100)
pump(500)

# --- oscuro / español ---------------------------------------------------------------------------
look("dark", "es")
ctx.library.setSection("songs")
shot("01-es-oscuro-canciones", 700)
win.setProperty("settingsOpen", True)
shot("02-es-oscuro-configuracion", 700)
flick = find("settingsFlick")
flick.setProperty("contentY", 520)
shot("03-es-oscuro-configuracion-abajo", 500)
close_overlays()

# --- claro / inglés -----------------------------------------------------------------------------
look("light", "en")
ctx.library.setSection("songs")
ctx.library.playRow(5)
pump(300)
ctx.player.seek(12)
shot("04-en-claro-canciones", 700)
ctx.library.setSection("albums")
shot("05-en-claro-albumes", 600)
ctx.library.openAlbum("Marea Alta", "Luna Roja")
shot("06-en-claro-detalle-album", 500)
ctx.library.setSection("songs")
win.setProperty("nowPlaying", True)
shot("07-en-claro-reproduciendo", 1400)
find("nowView").setProperty("tab", 1)
ctx.player.applyPreset("rock")
shot("08-en-claro-ecualizador", 600)
close_overlays()
win.setProperty("settingsOpen", True)
shot("09-en-claro-configuracion", 700)
flick = find("settingsFlick")
flick.setProperty("contentY", 520)
shot("10-en-claro-configuracion-abajo", 500)
close_overlays()

# --- medianoche / español, color de acento distinto -----------------------------------------------
look("midnight", "es")
ctx.prefs.accent = "purple"
ctx.library.setSection("songs")
shot("11-es-medianoche-canciones", 600)
find("nowView").setProperty("tab", 0)
win.setProperty("nowPlaying", True)
shot("12-es-medianoche-reproduciendo", 1400)
close_overlays()
win.setProperty("settingsOpen", True)
shot("13-es-medianoche-configuracion", 700)
close_overlays()

# --- sistema, carpeta no disponible y confirmación ---------------------------------------------------
look("system", "es")
ctx.prefs.accent = "blue"
folders = list(ctx.settings.get("folders")) + ["/media/disco-externo/Musica"]
ctx.settings.set("folders", folders)
ctx.library.foldersChanged.emit()
win.setProperty("settingsOpen", True)
shot("14-es-sistema-configuracion", 700)
ctx.shutdown()
