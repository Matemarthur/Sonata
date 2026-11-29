import QtQuick
import QtQuick.Controls

Popup {
    id: root
    property var entries: []
    property int row: -1

    signal triggered(string id)

    parent: Overlay.overlay
    padding: 5
    width: 250
    height: col.implicitHeight + 10
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    function openAt(px, py) {
        x = Math.min(px, parent.width - width - 8)
        y = Math.min(py, parent.height - height - 8)
        open()
    }

    background: Rectangle {
        radius: 10
        color: Theme.popup
        border.color: Theme.border
    }

    contentItem: Column {
        id: col
        spacing: 1

        Repeater {
            model: root.entries

            delegate: Item {
                id: item
                required property var modelData
                width: col.width
                height: modelData.sep ? 9 : 32

                Rectangle {
                    visible: item.modelData.sep === true
                    anchors.verticalCenter: parent.verticalCenter
                    x: 8
                    width: parent.width - 16
                    height: 1
                    color: Theme.border
                }

                Rectangle {
                    visible: item.modelData.sep !== true
                    anchors.fill: parent
                    radius: 6
                    color: ma.containsMouse ? Theme.rowHover : "transparent"

                    Icon {
                        visible: (item.modelData.icon || "") !== ""
                        anchors.left: parent.left
                        anchors.leftMargin: 10
                        anchors.verticalCenter: parent.verticalCenter
                        name: item.modelData.icon || ""
                        size: 16
                        color: Theme.textDim
                    }

                    Text {
                        anchors.left: parent.left
                        anchors.leftMargin: 36
                        anchors.right: parent.right
                        anchors.rightMargin: 10
                        anchors.verticalCenter: parent.verticalCenter
                        text: item.modelData.label || ""
                        color: Theme.text
                        font.pixelSize: 13
                        elide: Text.ElideRight
                    }
                }

                MouseArea {
                    id: ma
                    visible: item.modelData.sep !== true
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        root.close()
                        root.triggered(item.modelData.id)
                    }
                }
            }
        }
    }
}
