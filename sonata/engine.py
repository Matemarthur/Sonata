"""Motores de audio: libmpv (real) y uno simulado para cuando mpv no está disponible."""
from __future__ import annotations

import time

from PySide6.QtCore import QObject, QTimer, Signal

EQ_FREQS = [31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]


def build_filters(enabled: bool, bands: list[float], preamp: float) -> str:
    """Cadena de filtros de audio de mpv (lavfi) para el ecualizador."""
    if not enabled:
        return ""
    parts: list[str] = []
    if abs(preamp) > 0.05:
        parts.append(f"volume={preamp:.1f}dB")
    boost = preamp
    for freq, gain in zip(EQ_FREQS, bands):
        if abs(gain) > 0.05:
            parts.append(f"equalizer=f={freq}:t=o:w=1:g={gain:.1f}")
            boost = max(boost, preamp + gain)
    if not parts:
        return ""
    if boost > 0:
        parts.append("alimiter=limit=0.95:level=disabled")
    return "lavfi=[" + ",".join(parts) + "]"


class _EngineBase(QObject):
    position = Signal(float)
    duration = Signal(float)
    ended = Signal()
    error = Signal(str)
    name = "base"


class MpvEngine(_EngineBase):
    name = "mpv"

    def __init__(self):
        super().__init__()
        import mpv  # puede lanzar ImportError u OSError (si falta libmpv)

        self._m = mpv.MPV(
            video=False,
            vo="null",
            input_default_bindings=False,
            input_vo_keyboard=False,
            osc=False,
            ytdl=False,
            idle="yes",
            keep_open="yes",
            audio_display="no",
            loglevel="warn",
            log_handler=self._on_log,
        )

        @self._m.property_observer("time-pos")
        def _time_pos(_name, value):
            if value is not None:
                self.position.emit(float(value))

        @self._m.property_observer("duration")
        def _duration(_name, value):
            if value is not None:
                self.duration.emit(float(value))

        @self._m.property_observer("eof-reached")
        def _eof(_name, value):
            if value:
                self.ended.emit()

        self._observers = (_time_pos, _duration, _eof)

    def _on_log(self, level, prefix, text):
        if level in ("error", "fatal") and prefix in ("af", "ffmpeg", "lavfi", "ao", "file"):
            self.error.emit(f"[{prefix}] {text.strip()}")

    def load(self, path: str, duration: float = 0.0):
        self._m.pause = False
        self._m.play(path)

    def set_pause(self, paused: bool):
        self._m.pause = bool(paused)

    def seek(self, seconds: float):
        self._m.command("seek", f"{seconds:.3f}", "absolute", "exact")

    def set_volume(self, volume: float):
        self._m.volume = float(volume)

    def set_mute(self, muted: bool):
        self._m.mute = bool(muted)

    def set_filters(self, spec: str):
        try:
            if spec:
                self._m.command("af", "set", spec)
            else:
                self._m.command("af", "clr", "")
        except Exception as exc:  # filtros inválidos no deben tumbar la app
            self.error.emit(f"Filtro de audio inválido: {exc}")

    def set_replaygain(self, mode: str):
        self._m.replaygain = mode if mode in ("track", "album") else "no"

    def shutdown(self):
        try:
            self._m.terminate()
        except Exception:
            pass


class NullEngine(_EngineBase):
    """Sin audio: solo avanza el tiempo. Permite probar la interfaz sin libmpv."""

    name = "simulado"

    def __init__(self):
        super().__init__()
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._tick)
        self._pos = 0.0
        self._dur = 0.0
        self._paused = True
        self._last = time.monotonic()

    def _tick(self):
        now = time.monotonic()
        if not self._paused:
            self._pos += now - self._last
            if self._dur and self._pos >= self._dur:
                self._pos = self._dur
                self._paused = True
                self.position.emit(self._pos)
                self.ended.emit()
                return
            self.position.emit(self._pos)
        self._last = now

    def load(self, path: str, duration: float = 0.0):
        self._pos = 0.0
        self._dur = duration
        self._paused = False
        self._last = time.monotonic()
        self._timer.start()
        self.duration.emit(duration)
        self.position.emit(0.0)

    def set_pause(self, paused: bool):
        self._paused = bool(paused)
        self._last = time.monotonic()

    def seek(self, seconds: float):
        self._pos = max(0.0, seconds)
        self.position.emit(self._pos)

    def set_volume(self, volume: float):
        pass

    def set_mute(self, muted: bool):
        pass

    def set_filters(self, spec: str):
        pass

    def set_replaygain(self, mode: str):
        pass

    def shutdown(self):
        self._timer.stop()


def create_engine() -> tuple[_EngineBase, str]:
    """Devuelve (motor, mensaje_de_error). Si mpv falla, cae al motor simulado."""
    try:
        return MpvEngine(), ""
    except Exception as exc:  # ImportError, OSError, etc.
        return NullEngine(), f"No se pudo iniciar libmpv ({exc}). Instala 'mpv' y 'python-mpv'."
