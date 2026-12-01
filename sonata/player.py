"""Reproductor: cola, aleatorio, repetición, ecualizador y control del motor de audio."""
from __future__ import annotations

import os
import random
import time

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QColor

from .colors import accent_from_image
from .engine import build_filters, create_engine
from .models import DictListModel
from .prefs import Preferences
from .settings import Settings
from .translator import I18n

EQ_PRESETS: dict[str, list[float]] = {
    "flat": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    "bass": [6, 5, 4, 2, 0, 0, 0, 0, 0, 0],
    "treble": [0, 0, 0, 0, 0, 1, 2, 4, 5, 6],
    "rock": [4, 3, 2, 0, -1, -1, 1, 3, 4, 4],
    "pop": [-1, 1, 3, 4, 3, 0, -1, -1, 1, 2],
    "jazz": [3, 2, 1, 2, -2, -2, 0, 1, 2, 3],
    "classical": [4, 3, 2, 2, -1, -1, 0, 2, 3, 3],
    "electronic": [5, 4, 1, 0, -2, 2, 1, 1, 4, 5],
    "vocal": [-2, -3, -2, 1, 3, 3, 3, 1, 0, -1],
    "loudness": [5, 3, 0, 0, -1, 0, -1, 0, 3, 5],
}
CUSTOM = "custom"
# nombres que versiones anteriores guardaban en los ajustes
LEGACY_PRESETS = {
    "Plano": "flat", "Bajos potentes": "bass", "Agudos brillantes": "treble", "Rock": "rock", "Pop": "pop",
    "Jazz": "jazz", "Clásica": "classical", "Electrónica": "electronic", "Vocal": "vocal",
    "Loudness": "loudness", "Personalizado": CUSTOM,
}

TRACK_FIELDS = [
    "id", "path", "title", "artist", "album", "albumartist", "genre", "year",
    "track_no", "disc_no", "duration", "bitrate", "size", "play_count",
    "last_played", "favorite", "art", "added_at",
]


class Player(QObject):
    positionChanged = Signal()
    durationChanged = Signal()
    playingChanged = Signal()
    volumeChanged = Signal()
    mutedChanged = Signal()
    trackChanged = Signal()
    queueChanged = Signal()
    shuffleChanged = Signal()
    repeatChanged = Signal()
    eqChanged = Signal()
    replayGainChanged = Signal()
    accentChanged = Signal()
    playCounted = Signal(int)
    message = Signal(str)

    def __init__(self, settings: Settings, i18n: I18n, prefs: Preferences, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._i18n = i18n
        self._prefs = prefs
        self._engine, self._engine_error = create_engine()
        self._engine.position.connect(self._on_engine_position)
        self._engine.duration.connect(self._on_engine_duration)
        self._engine.ended.connect(self._on_engine_ended)
        self._engine.error.connect(self._on_engine_error)

        self._original: list[dict] = []
        self._items: list[dict] = []
        self._cursor = -1
        self._queue_model = DictListModel(TRACK_FIELDS, self)

        self._playing = False
        self._position = 0.0
        self._duration = 0.0
        self._mpv_pos = 0.0
        self._mpv_stamp = time.monotonic()
        self._load_time = 0.0
        self._counted = False

        self._volume = int(settings.get("volume"))
        self._muted = False
        self._shuffle = bool(settings.get("shuffle"))
        self._repeat = int(settings.get("repeat"))
        self._eq_enabled = bool(settings.get("eq_enabled"))
        self._eq_bands = [float(x) for x in settings.get("eq_bands")][:10]
        self._eq_bands += [0.0] * (10 - len(self._eq_bands))
        self._eq_preamp = float(settings.get("eq_preamp"))
        saved = settings.get("eq_preset")
        saved = LEGACY_PRESETS.get(saved, saved)
        self._eq_preset = saved if saved in EQ_PRESETS or saved == CUSTOM else "flat"
        self._replaygain = settings.get("replaygain")
        self._accent = QColor("#888888")
        self._has_cover_accent = False
        self._accent_cache: dict[tuple[str, bool], str | None] = {}
        prefs.changed.connect(self._update_accent)

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(33)
        self._tick_timer.timeout.connect(self._tick)
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(600)
        self._save_timer.timeout.connect(self._settings.flush)

        self._engine.set_volume(self._volume)
        self._engine.set_replaygain(self._replaygain)
        self._apply_filters()

    # ------------------------------------------------------------ helpers
    def _save_later(self):
        self._save_timer.start()

    def _current(self) -> dict | None:
        if 0 <= self._cursor < len(self._items):
            return self._items[self._cursor]
        return None

    def _refresh_queue_model(self):
        self._queue_model.setRows(self._items)
        self.queueChanged.emit()

    def _set_playing(self, value: bool):
        if self._playing == value:
            return
        self._playing = value
        if value:
            self._mpv_pos = self._position
            self._mpv_stamp = time.monotonic()
            self._tick_timer.start()
        else:
            self._tick_timer.stop()
        self.playingChanged.emit()

    def _load_current(self, autoplay: bool = True):
        track = self._current()
        if track is None:
            return
        self._position = 0.0
        self._mpv_pos = 0.0
        self._mpv_stamp = time.monotonic()
        self._load_time = time.monotonic()
        self._counted = False
        self._duration = float(track.get("duration") or 0)
        self.durationChanged.emit()
        self.positionChanged.emit()

        self._update_accent()
        self.trackChanged.emit()

        if not os.path.exists(track["path"]):
            self.message.emit(self._i18n.t("player.file_missing", os.path.basename(track["path"])))
        self._engine.load(track["path"], self._duration)
        self._playing = False  # forzar emisión consistente
        self._set_playing(True)
        if not autoplay:
            self.pause()

    # ------------------------------------------------------------ eventos del motor
    @Slot(float)
    def _on_engine_position(self, seconds: float):
        self._mpv_pos = seconds
        self._mpv_stamp = time.monotonic()
        track = self._current()
        if track is not None and not self._counted:
            limit = min(30.0, self._duration * 0.5) if self._duration > 0 else 30.0
            if seconds >= limit:
                self._counted = True
                self.playCounted.emit(int(track["id"]))

    @Slot(float)
    def _on_engine_duration(self, seconds: float):
        if seconds > 0 and abs(seconds - self._duration) > 0.5:
            self._duration = seconds
            self.durationChanged.emit()

    @Slot()
    def _on_engine_ended(self):
        if time.monotonic() - self._load_time < 0.3:
            return
        if self._repeat == 2:
            self._load_current(True)
        else:
            self.next(auto=True)

    @Slot(str)
    def _on_engine_error(self, text: str):
        self.message.emit(text)

    def _update_accent(self):
        """Color de la portada actual (más oscuro en el tema claro). Sin portada o si es gris: sin color propio."""
        track = self._current()
        art_url = (track.get("art") or "") if track else ""
        color = None
        if art_url:
            light = bool(self._prefs.isLight)
            key = (art_url, light)
            if key not in self._accent_cache:
                self._accent_cache[key] = accent_from_image(QUrl(art_url).toLocalFile(), light)
            color = self._accent_cache[key]
        self._has_cover_accent = color is not None
        self._accent = QColor(color) if color else QColor("#888888")
        self.accentChanged.emit()

    def _tick(self):
        if not self._playing:
            return
        pos = self._mpv_pos + (time.monotonic() - self._mpv_stamp)
        if self._duration > 0:
            pos = min(pos, self._duration)
        self._position = pos
        self.positionChanged.emit()

    # ------------------------------------------------------------ cola
    def set_queue(self, rows: list[dict], index: int):
        if not rows or not (0 <= index < len(rows)):
            return
        self._original = list(rows)
        self._items = list(rows)
        self._cursor = index
        if self._shuffle:
            self._reshuffle_keep_current()
        self._refresh_queue_model()
        self._load_current(True)

    def _reshuffle_keep_current(self):
        current = self._current()
        if current is None:
            return
        rest = [t for t in self._original if t is not current]
        random.shuffle(rest)
        self._items = [current] + rest
        self._cursor = 0

    def enqueue(self, rows: list[dict]):
        copies = [dict(r) for r in rows]
        if not copies:
            return
        if self._current() is None:
            self.set_queue(copies, 0)
            return
        self._original.extend(copies)
        self._items.extend(copies)
        self._refresh_queue_model()
        self.message.emit(self._i18n.t("player.queued", len(copies)))

    def play_next(self, rows: list[dict]):
        copies = [dict(r) for r in rows]
        if not copies:
            return
        current = self._current()
        if current is None:
            self.set_queue(copies, 0)
            return
        at = self._cursor + 1
        self._items[at:at] = copies
        try:
            oi = next(i for i, t in enumerate(self._original) if t is current)
        except StopIteration:
            oi = len(self._original) - 1
        self._original[oi + 1:oi + 1] = copies
        self._refresh_queue_model()
        self.message.emit(self._i18n.t("player.play_next"))

    def update_track(self, track_id: int, **changes):
        """Sincroniza cambios (favorito, reproducciones) en la cola."""
        for t in self._items:
            if t.get("id") == track_id:
                t.update(changes)
        self._queue_model.updateWhere("id", track_id, **changes)
        current = self._current()
        if current is not None and current.get("id") == track_id:
            self.trackChanged.emit()

    def remove_track(self, track_id: int):
        """Saca de la cola todas las copias de una canción (porque se borró de la biblioteca)."""
        current = self._current()
        was_current = current is not None and current.get("id") == track_id
        was_playing = self._playing
        # las copias anteriores a la actual desplazan el cursor
        cursor = self._cursor - sum(
            1 for i, t in enumerate(self._items) if i < self._cursor and t.get("id") == track_id
        )
        self._items = [t for t in self._items if t.get("id") != track_id]
        self._original = [t for t in self._original if t.get("id") != track_id]
        self._cursor = cursor
        self._refresh_queue_model()
        if not was_current:
            return
        if self._cursor < len(self._items):
            self._load_current(was_playing)      # el cursor ya apunta a la canción que seguía
        else:                                    # no queda nada después: detener
            self._cursor = len(self._items)
            self.pause()
            self._position = 0.0
            self._mpv_pos = 0.0
            self._duration = 0.0
            self.positionChanged.emit()
            self.durationChanged.emit()
            self._update_accent()
            self.trackChanged.emit()


    @Slot(int)
    def playQueueIndex(self, index: int):
        if 0 <= index < len(self._items):
            self._cursor = index
            self._load_current(True)
            self.queueChanged.emit()

    @Slot()
    def clearQueue(self):
        current = self._current()
        if current is None:
            return
        self._original = [current]
        self._items = [current]
        self._cursor = 0
        self._refresh_queue_model()

    # ------------------------------------------------------------ controles
    @Slot()
    def play(self):
        if self._current() is None:
            return
        self._engine.set_pause(False)
        self._set_playing(True)

    @Slot()
    def pause(self):
        self._engine.set_pause(True)
        self._set_playing(False)

    @Slot()
    def togglePlay(self):
        if self._playing:
            self.pause()
        else:
            if self._current() is not None and self._duration > 0 and self._position >= self._duration - 0.05:
                self._load_current(True)
            else:
                self.play()

    @Slot()
    def next(self, auto: bool = False):
        if not self._items:
            return
        if self._cursor + 1 < len(self._items):
            self._cursor += 1
            self._load_current(True)
            self.queueChanged.emit()
        elif self._repeat == 1:
            if self._shuffle:
                self._cursor = len(self._items) - 1
                self._reshuffle_keep_current()
                self._refresh_queue_model()
                # evitar repetir justo la misma canción: pasar a la siguiente
                if len(self._items) > 1:
                    self._cursor = 1
            else:
                self._cursor = 0
            self._load_current(True)
            self.queueChanged.emit()
        elif auto:
            # fin de la cola: detener y dejar la última pista lista
            self.pause()
            self._engine.seek(0)
            self._position = 0.0
            self._mpv_pos = 0.0
            self.positionChanged.emit()

    @Slot()
    def previous(self):
        if not self._items:
            return
        if self._position > 3 or self._cursor <= 0:
            if self._cursor <= 0 and self._position <= 3 and self._repeat == 1 and len(self._items) > 1:
                self._cursor = len(self._items) - 1
                self._load_current(True)
                self.queueChanged.emit()
            else:
                self.seek(0)
            return
        self._cursor -= 1
        self._load_current(True)
        self.queueChanged.emit()

    @Slot(float)
    def seek(self, seconds: float):
        if self._current() is None:
            return
        seconds = max(0.0, seconds)
        if self._duration > 0:
            seconds = min(seconds, max(0.0, self._duration - 0.1))
        self._engine.seek(seconds)
        self._position = seconds
        self._mpv_pos = seconds
        self._mpv_stamp = time.monotonic()
        self.positionChanged.emit()

    # ------------------------------------------------------------ propiedades
    def _get_position(self):
        return self._position

    position = Property(float, _get_position, notify=positionChanged)

    def _get_duration(self):
        return self._duration

    duration = Property(float, _get_duration, notify=durationChanged)

    def _get_playing(self):
        return self._playing

    playing = Property(bool, _get_playing, notify=playingChanged)

    def _get_volume(self):
        return self._volume

    def _set_volume(self, value):
        value = max(0, min(100, int(value)))
        if value == self._volume:
            return
        self._volume = value
        self._engine.set_volume(value)
        if self._muted and value > 0:
            self.muted = False
        self._settings.set("volume", value, defer=True)
        self._save_later()
        self.volumeChanged.emit()

    volume = Property(int, _get_volume, _set_volume, notify=volumeChanged)

    def _get_muted(self):
        return self._muted

    def _set_muted(self, value):
        value = bool(value)
        if value == self._muted:
            return
        self._muted = value
        self._engine.set_mute(value)
        self.mutedChanged.emit()

    muted = Property(bool, _get_muted, _set_muted, notify=mutedChanged)

    @Slot()
    def toggleMute(self):
        self.muted = not self._muted

    def _get_shuffle(self):
        return self._shuffle

    def _set_shuffle(self, value):
        value = bool(value)
        if value == self._shuffle:
            return
        self._shuffle = value
        current = self._current()
        if current is not None:
            if value:
                self._reshuffle_keep_current()
            else:
                self._items = list(self._original)
                self._cursor = next(
                    (i for i, t in enumerate(self._items) if t is current), 0
                )
            self._refresh_queue_model()
        self._settings.set("shuffle", value)
        self.shuffleChanged.emit()

    shuffle = Property(bool, _get_shuffle, _set_shuffle, notify=shuffleChanged)

    def _get_repeat(self):
        return self._repeat

    def _set_repeat(self, value):
        value = int(value) % 3
        if value == self._repeat:
            return
        self._repeat = value
        self._settings.set("repeat", value)
        self.repeatChanged.emit()

    repeat = Property(int, _get_repeat, _set_repeat, notify=repeatChanged)

    @Slot()
    def cycleRepeat(self):
        self.repeat = (self._repeat + 1) % 3

    def _get_current_track(self):
        track = self._current()
        return dict(track) if track else {}

    currentTrack = Property("QVariantMap", _get_current_track, notify=trackChanged)

    def _get_info(self):
        track = self._current()
        if not track:
            return ""
        ext = os.path.splitext(track["path"])[1].lstrip(".").upper()
        kbps = int(track.get("bitrate") or 0) // 1000
        return f"{ext} · {kbps} kbps" if kbps else ext

    currentInfo = Property(str, _get_info, notify=trackChanged)

    def _get_path(self):
        track = self._current()
        return track["path"] if track else ""

    currentPath = Property(str, _get_path, notify=trackChanged)

    def _get_queue_model(self):
        return self._queue_model

    queueModel = Property(QObject, _get_queue_model, constant=True)

    def _get_queue_index(self):
        return self._cursor

    queueIndex = Property(int, _get_queue_index, notify=queueChanged)

    def _get_accent(self):
        return self._accent

    accent = Property(QColor, _get_accent, notify=accentChanged)

    hasCoverAccent = Property(bool, lambda self: self._has_cover_accent, notify=accentChanged)

    def _get_engine_name(self):
        return self._engine.name

    engineName = Property(str, _get_engine_name, constant=True)

    def _get_engine_error(self):
        return self._engine_error

    engineError = Property(str, _get_engine_error, constant=True)

    # ------------------------------------------------------------ ecualizador
    def _apply_filters(self):
        self._engine.set_filters(build_filters(self._eq_enabled, self._eq_bands, self._eq_preamp))

    def _match_preset(self):
        if abs(self._eq_preamp) < 0.05:
            for name, gains in EQ_PRESETS.items():
                if all(abs(a - b) < 0.05 for a, b in zip(gains, self._eq_bands)):
                    return name
        return CUSTOM

    def _eq_changed(self):
        self._eq_preset = self._match_preset()
        self._settings.set("eq_enabled", self._eq_enabled, defer=True)
        self._settings.set("eq_bands", list(self._eq_bands), defer=True)
        self._settings.set("eq_preamp", self._eq_preamp, defer=True)
        self._settings.set("eq_preset", self._eq_preset, defer=True)
        self._save_later()
        self._apply_filters()
        self.eqChanged.emit()

    def _get_eq_enabled(self):
        return self._eq_enabled

    def _set_eq_enabled(self, value):
        value = bool(value)
        if value != self._eq_enabled:
            self._eq_enabled = value
            self._eq_changed()

    eqEnabled = Property(bool, _get_eq_enabled, _set_eq_enabled, notify=eqChanged)

    def _get_eq_bands(self):
        return list(self._eq_bands)

    eqBands = Property("QVariantList", _get_eq_bands, notify=eqChanged)

    def _get_eq_preamp(self):
        return self._eq_preamp

    eqPreamp = Property(float, _get_eq_preamp, notify=eqChanged)

    def _get_eq_preset(self):
        return self._eq_preset

    eqPreset = Property(str, _get_eq_preset, notify=eqChanged)

    def _get_presets(self):
        return list(EQ_PRESETS.keys())

    eqPresets = Property("QVariantList", _get_presets, constant=True)

    @Slot(int, float)
    def setEqBand(self, index: int, gain: float):
        if 0 <= index < 10:
            self._eq_bands[index] = round(max(-12.0, min(12.0, gain)) * 2) / 2
            if not self._eq_enabled:
                self._eq_enabled = True
            self._eq_changed()

    @Slot(float)
    def setEqPreamp(self, gain: float):
        self._eq_preamp = round(max(-12.0, min(12.0, gain)) * 2) / 2
        if not self._eq_enabled:
            self._eq_enabled = True
        self._eq_changed()

    @Slot(str)
    def applyPreset(self, name: str):
        gains = EQ_PRESETS.get(name)
        if gains is None:
            return
        self._eq_bands = [float(g) for g in gains]
        self._eq_preamp = 0.0
        self._eq_enabled = True
        self._eq_changed()

    @Slot()
    def resetEq(self):
        self.applyPreset("flat")

    def _get_replaygain(self):
        return self._replaygain

    def _set_replaygain(self, mode):
        if mode not in ("no", "track", "album") or mode == self._replaygain:
            return
        self._replaygain = mode
        self._engine.set_replaygain(mode)
        self._settings.set("replaygain", mode)
        self.replayGainChanged.emit()

    replayGain = Property(str, _get_replaygain, _set_replaygain, notify=replayGainChanged)

    # ------------------------------------------------------------ cierre
    def shutdown(self):
        self._settings.flush()
        self._engine.shutdown()
