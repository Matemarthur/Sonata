import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    property color accent: Theme.accent

    function jumpToCurrent() {
        if (player.queueIndex >= 0)
            list.positionViewAtIndex(Math.max(0, player.queueIndex - 1), ListView.Beginning)
    }

    onVisibleChanged: if (visible) Qt.callLater(jumpToCurrent)
    Component.onCompleted: Qt.callLater(jumpToCurrent)

    ColumnLayout {
        anchors.fill: parent
        spacing: 8

        RowLayout {
            Layout.fillWidth: true

            Text {
                text: "A continuación"
                color: Theme.text
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }
            Text {
                text: player.queueModel.count + (player.queueModel.count === 1 ? " canción" : " canciones")
                color: Theme.textDim
                font.pixelSize: 12
            }
            Item { Layout.fillWidth: true }
            PillButton {
                visible: player.queueModel.count > 1
                text: "Limpiar"
                onClicked: player.clearQueue()
            }
        }

        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: player.queueModel
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ThinScrollBar {}

            delegate: Rectangle {
                id: item
                required property var model
                required property int index
                readonly property bool isCurrent: index === player.queueIndex

                width: list.width
                height: 46
                radius: 8
                color: isCurrent ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.16)
                                 : (ma.containsMouse ? Qt.rgba(1, 1, 1, 0.06) : "transparent")

                Text {
                    id: num
                    anchors.left: parent.left
                    anchors.leftMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    width: 24
                    visible: !item.isCurrent
                    text: item.index + 1
                    color: Theme.textFaint
                    font.pixelSize: 12
                }
                Icon {
                    anchors.left: parent.left
                    anchors.leftMargin: 8
                    anchors.verticalCenter: parent.verticalCenter
                    visible: item.isCurrent
                    name: player.playing ? "volume" : "pause"
                    size: 16
                    color: root.accent
                }

                Cover {
                    id: thumb
                    anchors.left: parent.left
                    anchors.leftMargin: 38
                    anchors.verticalCenter: parent.verticalCenter
                    width: 32
                    height: 32
                    source: item.model.art || ""
                    iconSize: 14
                }

                Column {
                    anchors.left: thumb.right
                    anchors.leftMargin: 12
                    anchors.right: dur.left
                    anchors.rightMargin: 12
                    anchors.verticalCenter: parent.verticalCenter

                    Text {
                        width: parent.width
                        text: item.model.title
                        color: item.isCurrent ? root.accent : Theme.text
                        font.pixelSize: 13
                        font.weight: item.isCurrent ? Font.DemiBold : Font.Normal
                        elide: Text.ElideRight
                    }
                    Text {
                        width: parent.width
                        text: item.model.artist
                        color: Theme.textDim
                        font.pixelSize: 11
                        elide: Text.ElideRight
                    }
                }

                Text {
                    id: dur
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    anchors.verticalCenter: parent.verticalCenter
                    text: Theme.fmtTime(item.model.duration)
                    color: Theme.textDim
                    font.pixelSize: 12
                }

                MouseArea {
                    id: ma
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onDoubleClicked: player.playQueueIndex(item.index)
                }
            }
        }
    }
}
