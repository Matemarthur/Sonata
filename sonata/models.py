"""Modelo de lista genérico basado en diccionarios, para usar directo desde QML."""
from __future__ import annotations

from PySide6.QtCore import (
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    Property,
    Qt,
    Signal,
    Slot,
)


class DictListModel(QAbstractListModel):
    countChanged = Signal()

    def __init__(self, fields, parent=None):
        super().__init__(parent)
        self._fields = list(fields)
        self._role_field: dict[int, str] = {}
        self._roles: dict[int, QByteArray] = {}
        for i, name in enumerate(self._fields):
            role = int(Qt.ItemDataRole.UserRole) + 1 + i
            self._role_field[role] = name
            self._roles[role] = QByteArray(name.encode("utf-8"))
        self._rows: list[dict] = []

    # --- API de Qt -------------------------------------------------------
    def roleNames(self):
        return self._roles

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index, role=int(Qt.ItemDataRole.DisplayRole)):
        if not index.isValid() or not (0 <= index.row() < len(self._rows)):
            return None
        field = self._role_field.get(role)
        if field is None:
            return None
        return self._rows[index.row()].get(field)

    # --- utilidades ------------------------------------------------------
    def setRows(self, rows):
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()
        self.countChanged.emit()

    def rows(self) -> list[dict]:
        return self._rows

    @Property(int, notify=countChanged)
    def count(self):
        return len(self._rows)

    @Slot(int, result="QVariantMap")
    def get(self, i):
        if 0 <= i < len(self._rows):
            return dict(self._rows[i])
        return {}

    def updateWhere(self, key: str, value, **changes):
        """Actualiza los campos de todas las filas con row[key] == value."""
        for i, row in enumerate(self._rows):
            if row.get(key) == value:
                row.update(changes)
                idx = self.index(i, 0)
                self.dataChanged.emit(idx, idx)
