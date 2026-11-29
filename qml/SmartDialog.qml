import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Popup {
    id: root
    modal: true
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: 500
    padding: 24
    closePolicy: Popup.CloseOnEscape

    readonly property var fieldDefs: [
        { label: "Género", key: "genre", kind: "text" },
        { label: "Artista", key: "artist", kind: "text" },
        { label: "Álbum", key: "album", kind: "text" },
        { label: "Título", key: "title", kind: "text" },
        { label: "Año", key: "year", kind: "num" },
        { label: "Reproducciones", key: "play_count", kind: "num" },
        { label: "Es favorita", key: "favorite", kind: "bool" },
        { label: "Agregada en los últimos N días", key: "added_days", kind: "days" },
        { label: "Reproducida en los últimos N días", key: "played_days", kind: "days" }
    ]
    readonly property var textOps: [
        { label: "contiene", value: "contains" },
        { label: "es", value: "is" },
        { label: "empieza con", value: "starts" }
    ]
    readonly property var numOps: [
        { label: "mayor que", value: "gt" },
        { label: "menor que", value: "lt" },
        { label: "igual a", value: "eq" }
    ]
    readonly property var orderDefs: [
        { label: "Título", key: "title" },
        { label: "Artista", key: "artist" },
        { label: "Álbum", key: "album" },
        { label: "Año", key: "year" },
        { label: "Más reproducidas", key: "play_count" },
        { label: "Agregadas recientemente", key: "added_at" },
        { label: "Reproducidas recientemente", key: "last_played" }
    ]

    property int fieldIndex: 0
    property int opIndex: 0
    property int orderIndex: 0
    readonly property var fieldDef: fieldDefs[fieldIndex]
    readonly property var ops: fieldDef.kind === "text" ? textOps : numOps
    readonly property bool needsValue: fieldDef.kind !== "bool"
    readonly property bool needsOp: fieldDef.kind === "text" || fieldDef.kind === "num"

    function reset() {
        nameField.clear()
        valueField.clear()
        limitField.text = "50"
        fieldIndex = 0
        opIndex = 0
        orderIndex = 0
    }

    onAboutToShow: reset()
    onOpened: nameField.focusInput()

    background: Rectangle {
        radius: 14
        color: "#181b21"
        border.color: Theme.border
    }

    Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.55) }

    contentItem: ColumnLayout {
        spacing: 14

        Text {
            text: "Nueva playlist inteligente"
            color: Theme.text
            font.pixelSize: 19
            font.weight: Font.Bold
        }
        Text {
            Layout.fillWidth: true
            text: "Se actualiza sola: cualquier canción que cumpla la regla aparece en ella."
            color: Theme.textDim
            font.pixelSize: 13
            wrapMode: Text.WordWrap
        }

        Text { text: "Nombre"; color: Theme.textDim; font.pixelSize: 12; Layout.topMargin: 4 }
        Field {
            id: nameField
            Layout.fillWidth: true
            radius: 8
            placeholder: "Ej. Rock de los 90"
        }

        Text { text: "Canciones donde…"; color: Theme.textDim; font.pixelSize: 12; Layout.topMargin: 4 }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Dropdown {
                Layout.preferredWidth: 190
                options: root.fieldDefs
                currentIndex: root.fieldIndex
                onActivated: function (i) { root.fieldIndex = i; root.opIndex = 0; valueField.clear() }
            }
            Dropdown {
                Layout.preferredWidth: 118
                visible: root.needsOp
                options: root.ops
                currentIndex: root.opIndex
                onActivated: function (i) { root.opIndex = i }
            }
            Field {
                id: valueField
                Layout.fillWidth: true
                radius: 8
                visible: root.needsValue
                placeholder: root.fieldDef.kind === "text" ? "Texto" : "Número"
            }
        }

        Text { text: "Ordenar por"; color: Theme.textDim; font.pixelSize: 12; Layout.topMargin: 4 }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Dropdown {
                Layout.preferredWidth: 240
                options: root.orderDefs
                currentIndex: root.orderIndex
                onActivated: function (i) { root.orderIndex = i }
            }
            Text { text: "Límite"; color: Theme.textDim; font.pixelSize: 12 }
            Field {
                id: limitField
                Layout.preferredWidth: 80
                radius: 8
                text: "50"
                validator: IntValidator { bottom: 0; top: 100000 }
            }
            Text { text: "(0 = sin límite)"; color: Theme.textFaint; font.pixelSize: 11 }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 10
            spacing: 10

            Item { Layout.fillWidth: true }
            PillButton { text: "Cancelar"; onClicked: root.close() }
            PillButton {
                text: "Crear playlist"
                accent: true
                onClicked: {
                    var op = root.needsOp ? root.ops[root.opIndex].value : "eq"
                    var ok = library.createSmartPlaylist(
                        nameField.text, root.fieldDef.key, op, valueField.text,
                        root.orderDefs[root.orderIndex].key, parseInt(limitField.text || "0"))
                    if (ok)
                        root.close()
                }
            }
        }
    }
}
