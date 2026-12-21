import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Pide el nombre de una playlist. No se cierra solo: quien lo usa lo cierra si el nombre fue válido.
Popup {
    id: root
    property string title: ""
    property string confirmText: ""
    // id de la canción que se agregará a la playlist nueva (0 = solo crear la playlist)
    property int forTrack: 0

    signal submitted(string name)

    function openFor(trackId) {
        forTrack = trackId
            open()
    }

    modal: true
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: 420
    padding: 24
    closePolicy: Popup.CloseOnEscape

    onAboutToShow: nameField.clear()
    onOpened: nameField.focusInput()

    background: Rectangle { radius: 14; color: Theme.dialog; border.color: Theme.border }
    Overlay.modal: Rectangle { color: Theme.scrim }

    contentItem: ColumnLayout {
        spacing: 14

        Text {
            Layout.fillWidth: true
            text: root.title
            color: Theme.text
            font.pixelSize: 19
            font.weight: Font.Bold
            wrapMode: Text.WordWrap
        }
        Field {
            id: nameField
            Layout.fillWidth: true
            radius: 8
            placeholder: Tr.t("pl.name_ph")
            onAccepted: root.submitted(text)
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 8
            spacing: 10
            Item { Layout.fillWidth: true }
            PillButton { text: Tr.t("common.cancel"); onClicked: root.close() }
            PillButton { text: root.confirmText; accent: true; onClicked: root.submitted(nameField.text) }
        }
    }
}
