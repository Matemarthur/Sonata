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

    // las etiquetas se calculan con Tr.t, así que cambian solas al cambiar de idioma
    readonly property var fieldDefs: [
        { label: Tr.t("field.genre"), key: "genre", kind: "text" },
        { label: Tr.t("field.artist"), key: "artist", kind: "text" },
        { label: Tr.t("field.album"), key: "album", kind: "text" },
        { label: Tr.t("field.title"), key: "title", kind: "text" },
        { label: Tr.t("field.year"), key: "year", kind: "num" },
        { label: Tr.t("field.plays"), key: "play_count", kind: "num" },
        { label: Tr.t("field.favorite"), key: "favorite", kind: "bool" },
        { label: Tr.t("field.added_days"), key: "added_days", kind: "days" },
        { label: Tr.t("field.played_days"), key: "played_days", kind: "days" }
    ]
    readonly property var textOps: [
        { label: Tr.t("op.contains"), value: "contains" },
        { label: Tr.t("op.is"), value: "is" },
        { label: Tr.t("op.starts"), value: "starts" }
    ]
    readonly property var numOps: [
        { label: Tr.t("op.gt"), value: "gt" },
        { label: Tr.t("op.lt"), value: "lt" },
        { label: Tr.t("op.eq"), value: "eq" }
    ]
    readonly property var orderDefs: [
        { label: Tr.t("field.title"), key: "title" },
        { label: Tr.t("field.artist"), key: "artist" },
        { label: Tr.t("field.album"), key: "album" },
        { label: Tr.t("field.year"), key: "year" },
        { label: Tr.t("order.plays"), key: "play_count" },
        { label: Tr.t("order.added"), key: "added_at" },
        { label: Tr.t("order.played"), key: "last_played" }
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
        color: Theme.dialog
        border.color: Theme.border
    }

    Overlay.modal: Rectangle { color: Theme.scrim }

    contentItem: ColumnLayout {
        spacing: 14

        Text {
            text: Tr.t("smart.title")
            color: Theme.text
            font.pixelSize: 19
            font.weight: Font.Bold
        }
        Text {
            Layout.fillWidth: true
            text: Tr.t("smart.desc")
            color: Theme.textDim
            font.pixelSize: 13
            wrapMode: Text.WordWrap
        }

        Text { text: Tr.t("smart.name"); color: Theme.textDim; font.pixelSize: 12; Layout.topMargin: 4 }
        Field {
            id: nameField
            Layout.fillWidth: true
            radius: 8
            placeholder: Tr.t("smart.name_ph")
        }

        Text { text: Tr.t("smart.where"); color: Theme.textDim; font.pixelSize: 12; Layout.topMargin: 4 }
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
                placeholder: root.fieldDef.kind === "text" ? Tr.t("smart.value_text") : Tr.t("smart.value_num")
            }
        }

        Text { text: Tr.t("smart.order"); color: Theme.textDim; font.pixelSize: 12; Layout.topMargin: 4 }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Dropdown {
                Layout.preferredWidth: 240
                options: root.orderDefs
                currentIndex: root.orderIndex
                onActivated: function (i) { root.orderIndex = i }
            }
            Text { text: Tr.t("smart.limit"); color: Theme.textDim; font.pixelSize: 12 }
            Field {
                id: limitField
                Layout.preferredWidth: 80
                radius: 8
                text: "50"
                validator: IntValidator { bottom: 0; top: 100000 }
            }
            Text { text: Tr.t("smart.limit_hint"); color: Theme.textFaint; font.pixelSize: 11 }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 10
            spacing: 10

            Item { Layout.fillWidth: true }
            PillButton { text: Tr.t("common.cancel"); onClicked: root.close() }
            PillButton {
                text: Tr.t("smart.create")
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
