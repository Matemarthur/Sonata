import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Popup {
    id: root
    property string title: ""
    property string text: ""
    property string confirmText: ""
    property bool danger: false

    signal confirmed()

    modal: true
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: 440
    padding: 24
    closePolicy: Popup.CloseOnEscape

    background: Rectangle { radius: 14; color: Theme.dialog; border.color: Theme.border }
    Overlay.modal: Rectangle { color: Theme.scrim }

    contentItem: ColumnLayout {
        spacing: 12

        Text {
            Layout.fillWidth: true
            text: root.title
            color: Theme.text
            font.pixelSize: 18
            font.weight: Font.Bold
            wrapMode: Text.WordWrap
        }
        Text {
            Layout.fillWidth: true
            text: root.text
            color: Theme.textDim
            font.pixelSize: 13
            wrapMode: Text.WordWrap
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 8
            spacing: 10
            Item { Layout.fillWidth: true }
            PillButton { text: Tr.t("common.cancel"); onClicked: root.close() }
            PillButton {
                text: root.confirmText
                accent: true
                tint: root.danger ? Theme.danger : Theme.accent
                onClicked: { root.close(); root.confirmed() }
            }
        }
    }
}
