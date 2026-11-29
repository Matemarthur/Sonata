"""Visualizador de espectro.

Al cargar una pista se decodifica con ffmpeg (en un hilo) y se precalculan las
bandas de frecuencia cuadro por cuadro. Durante la reproducción solo se consulta
el cuadro que corresponde a la posición actual, así que no depende del motor de audio.
"""
from __future__ import annotations

import shutil
import subprocess
import threading

import numpy as np
from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

BANDS = 32
RATE = 22050
FPS = 30
FFT_SIZE = 2048
HOP = RATE // FPS
F_MIN, F_MAX = 40.0, 12000.0
DB_FLOOR, DB_RANGE = -66.0, 60.0


def _band_edges() -> list[tuple[int, int]]:
    freqs = np.geomspace(F_MIN, F_MAX, BANDS + 1)
    bins = np.round(freqs / (RATE / FFT_SIZE)).astype(int)
    edges = []
    for b in range(BANDS):
        lo = int(bins[b])
        hi = max(int(bins[b + 1]), lo + 1)
        edges.append((lo, hi))
    return edges


_EDGES = _band_edges()
_WINDOW = np.hanning(FFT_SIZE).astype(np.float32)
_TILT = np.linspace(0.0, 14.0, BANDS, dtype=np.float32)  # compensa la caída de agudos


def analyze(path: str) -> np.ndarray | None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    cmd = [
        ffmpeg, "-v", "error", "-nostdin", "-i", path, "-vn",
        "-ac", "1", "-ar", str(RATE), "-f", "f32le", "pipe:1",
    ]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return None

    out: list[np.ndarray] = []
    tail = np.zeros(FFT_SIZE // 2, dtype=np.float32)  # centra el primer cuadro en t=0
    leftover = b""
    try:
        while True:
            chunk = proc.stdout.read(RATE * 4 * 5)
            if not chunk:
                break
            chunk = leftover + chunk
            usable = len(chunk) // 4 * 4
            leftover = chunk[usable:]
            x = np.concatenate([tail, np.frombuffer(chunk[:usable], dtype=np.float32)])
            if len(x) < FFT_SIZE:
                tail = x
                continue
            frames = (len(x) - FFT_SIZE) // HOP + 1
            idx = np.arange(FFT_SIZE)[None, :] + HOP * np.arange(frames)[:, None]
            mag = np.abs(np.fft.rfft(x[idx] * _WINDOW, axis=1)) / (FFT_SIZE / 4)
            bands = np.empty((frames, BANDS), dtype=np.float32)
            for b, (lo, hi) in enumerate(_EDGES):
                bands[:, b] = mag[:, lo:hi].max(axis=1)
            db = 20.0 * np.log10(bands + 1e-6) + _TILT
            out.append(np.clip((db - DB_FLOOR) / DB_RANGE, 0.0, 1.0).astype(np.float16))
            tail = x[HOP * frames:]
    finally:
        try:
            proc.stdout.close()
            proc.kill()
        except Exception:
            pass
        proc.wait()
    if not out:
        return None
    return np.concatenate(out)


class Visualizer(QObject):
    bandsChanged = Signal()
    activeChanged = Signal()
    readyChanged = Signal()
    _loaded = Signal(int, object)

    def __init__(self, player, parent=None):
        super().__init__(parent)
        self._player = player
        self._frames: np.ndarray | None = None
        self._generation = 0
        self._bands = [0.0] * BANDS
        self._active = False
        self._timer = QTimer(self)
        self._timer.setInterval(1000 // FPS)
        self._timer.timeout.connect(self._tick)
        self._loaded.connect(self._on_loaded)
        player.trackChanged.connect(self._on_track_changed)
        player.playingChanged.connect(self._update_timer)

    def _on_track_changed(self):
        path = self._player.currentPath
        self._generation += 1
        self._frames = None
        self.readyChanged.emit()
        if not path:
            return
        gen = self._generation
        threading.Thread(target=self._work, args=(gen, path), daemon=True).start()

    def _work(self, gen: int, path: str):
        try:
            frames = analyze(path)
        except Exception:
            frames = None
        self._loaded.emit(gen, frames)

    @Slot(int, object)
    def _on_loaded(self, gen: int, frames):
        if gen == self._generation:
            self._frames = frames
            self.readyChanged.emit()

    def _update_timer(self):
        if self._active and self._player.playing:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
            if any(v > 0 for v in self._bands):
                # al pausar, dejar caer las barras suavemente
                self._timer.start()

    def _tick(self):
        target = None
        if self._player.playing and self._frames is not None:
            i = int(self._player.position * FPS)
            if 0 <= i < len(self._frames):
                target = self._frames[i].astype(np.float32)
        if target is None:
            target = np.zeros(BANDS, dtype=np.float32)
        current = np.asarray(self._bands, dtype=np.float32)
        attack = np.maximum(target, current - 0.045)  # subida inmediata, caída suave
        self._bands = [float(v) for v in attack]
        self.bandsChanged.emit()
        if not self._player.playing and not any(v > 0.005 for v in self._bands):
            self._bands = [0.0] * BANDS
            self._timer.stop()

    def _get_bands(self):
        return self._bands

    bands = Property("QVariantList", _get_bands, notify=bandsChanged)

    def _get_active(self):
        return self._active

    def _set_active(self, value):
        value = bool(value)
        if value != self._active:
            self._active = value
            self.activeChanged.emit()
            self._update_timer()

    active = Property(bool, _get_active, _set_active, notify=activeChanged)

    def _get_ready(self):
        return self._frames is not None

    ready = Property(bool, _get_ready, notify=readyChanged)
