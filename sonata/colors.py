"""Color de acento a partir de la portada."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage

DEFAULT_ACCENT = "#ff8f3f"


def accent_from_image(path: str) -> str:
    img = QImage(path)
    if img.isNull():
        return DEFAULT_ACCENT
    img = img.scaled(
        24, 24, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation
    ).convertToFormat(QImage.Format.Format_RGB32)

    wr = wg = wb = total = 0.0
    ar = ag = ab = 0.0
    n = img.width() * img.height()
    for y in range(img.height()):
        for x in range(img.width()):
            c = QColor(img.pixel(x, y))
            r, g, b = c.red(), c.green(), c.blue()
            ar += r
            ag += g
            ab += b
            _h, s, l, _a = c.getHslF()
            weight = max(s, 0.0) * (1.0 - abs(2.0 * l - 1.0)) ** 1.5
            wr += r * weight
            wg += g * weight
            wb += b * weight
            total += weight

    if total < 0.5:  # imagen casi gris: usar el color por defecto
        return DEFAULT_ACCENT

    color = QColor(int(wr / total), int(wg / total), int(wb / total))
    h, s, l, _a = color.getHslF()
    if s < 0.12:
        return DEFAULT_ACCENT
    s = max(s, 0.55)
    l = min(max(l, 0.52), 0.64)
    return QColor.fromHslF(h, s, l).name()
