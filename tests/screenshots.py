"""Corre la app completa en modo offscreen y guarda capturas de cada pantalla."""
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
    img = win.grabWindow()
    path = OUT / f"{name}.png"
    img.save(str(path))
    print("captura:", path)


shot("01-vacio")
ctx.library.addFolder(MUSIC)
t0 = time.time()
while ctx.library.scanning and time.time() - t0 < 60:
    pump(100)
shot("02-canciones", 900)

ctx.library.setSection("albums")
shot("03-albumes", 900)
ctx.library.openAlbum("Marea Alta", "Luna Roja")
shot("04-detalle-album")

ctx.library.setSection("songs")
ctx.library.playRow(5)
pump(300)
ctx.player.seek(12)
shot("05-reproduciendo")

win.setProperty("nowPlaying", True)
pump(900)
shot("06-now-playing-espectro", 1200)

now = win.findChild(QObject, "nowView")
now.setProperty("tab", 1)
shot("07-now-playing-ecualizador", 700)
ctx.player.applyPreset("Rock")
shot("08-ecualizador-rock", 500)
now.setProperty("tab", 2)
ctx.library.playRow(0)
shot("09-now-playing-cola", 700)
win.setProperty("nowPlaying", False)
ctx.library.openSmart(ctx.db.smart_playlists()[0]["id"])
pump(500)
dlg = win.findChild(QObject, "smartDialog")
dlg.open()
shot("10-dialogo-playlist", 700)
dlg.close()
ctx.library.setSection("artists")
shot("11-artistas", 600)
ctx.shutdown()
