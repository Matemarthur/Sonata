import QtQuick

Rectangle {
    id: root
    property string text: ""
    property string icon: ""
    property bool accent: false
    property bool selected: false
    property color tint: Theme.accent

    signal clicked()

    implicitHeight: 34
    implicitWidth: row.implicitWidth + 28
    radius: height / 2
    color: accent
           ? (ma.containsMouse ? Qt.lighter(root.tint, 1.1) : root.tint)
           : (selected ? Qt.rgba(root.tint.r, root.tint.g, root.tint.b, 0.16) : (ma.containsMouse ? Theme.surfaceHi : Theme.surface))
    border.color: accent ? "transparent" : (selected ? root.tint : Theme.border)
    border.width: 1
    scale: ma.pressed ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: 70 } }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 7

        Icon {
            visible: root.icon !== ""
            anchors.verticalCenter: parent.verticalCenter
            name: root.icon
            size: 16
            color: root.accent ? Theme.readableOn(root.tint) : (root.selected ? root.tint : Theme.text)
        }

        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: root.text
            font.pixelSize: 13
            font.weight: Font.DemiBold
            color: root.accent ? Theme.readableOn(root.tint) : (root.selected ? root.tint : Theme.text)
        }
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
