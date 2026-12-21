import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Elige a qué playlist agregar una canción (o pide crear una nueva).
Popup {
    id: root
    property int trackId: 0
    property var choices: []

    signal newRequested(int trackId)

    function openFor(id) {
        trackId = id
        choices = library.playlistChoices()
        open()
    }

    modal: true
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: 420
    padding: 24
    closePolicy: Popup.CloseOnEscape

    background: Rectangle { radius: 14; color: Theme.dialog; border.color: Theme.border }
    Overlay.modal: Rectangle { color: Theme.scrim }

    contentItem: ColumnLayout {
        spacing: 14

        Text {
            Layout.fillWidth: true
            text: Tr.t("pl.add_title")
            color: Theme.text
            font.pixelSize: 19
            font.weight: Font.Bold
        }

        ListView {
            id: list
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(contentHeight, 288)
            clip: true
            model: root.choices
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ThinScrollBar {}

            header: Rectangle {
                width: list.width
                height: 40
                radius: 8
                color: newMouse.containsMouse ? Theme.rowHover : "transparent"

                Icon {
                    anchors.left: parent.left
                    anchors.leftMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    name: "add"
                    size: 18
                    color: Theme.accent
                }
                Text {
                    anchors.left: parent.left
                    anchors.leftMargin: 40
                    anchors.verticalCenter: parent.verticalCenter
                    text: Tr.t("pl.new_item")
                    color: Theme.accent
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                }
                MouseArea {
                    id: newMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { root.close(); root.newRequested(root.trackId) }
                }
            }

            delegate: Rectangle {
                id: item
                required property var modelData
                width: list.width
                height: 40
                radius: 8
                color: itemMouse.containsMouse ? Theme.rowHover : "transparent"

                Icon {
                    anchors.left: parent.left
                    anchors.leftMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    name: "queue"
                    size: 18
                    color: Theme.textDim
                }
                Text {
                    anchors.left: parent.left
                    anchors.leftMargin: 40
                    anchors.right: count.left
                    anchors.rightMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    text: item.modelData.name
                    color: Theme.text
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
                Text {
                    id: count
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    anchors.verticalCenter: parent.verticalCenter
                    text: Tr.p("count.songs", item.modelData.n)
                    color: Theme.textDim
                    font.pixelSize: 12
                }
                MouseArea {
                    id: itemMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { root.close(); library.addToPlaylist(item.modelData.id, root.trackId) }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 4
            Item { Layout.fillWidth: true }
            PillButton { text: Tr.t("common.cancel"); onClicked: root.close() }
        }
    }
}
