import QtQuick
import QtQuick.Controls

Item {
    id: root
    property string icon: ""
    property real iconSize: 20
    property color color: Theme.textDim
    property color hoverColor: Theme.text
    property color activeColor: Theme.accent
    property bool active: false
    property bool circle: false
    property color background: "transparent"
    property color backgroundHover: Qt.rgba(1, 1, 1, 0.07)
    property string tip: ""
    property alias hovered: ma.containsMouse

    signal clicked()

    implicitWidth: iconSize + 18
    implicitHeight: iconSize + 18
    scale: ma.pressed ? 0.92 : 1
    Behavior on scale { NumberAnimation { duration: 70 } }

    Rectangle {
        anchors.fill: parent
        radius: root.circle ? width / 2 : 8
        color: ma.containsMouse ? root.backgroundHover : root.background
    }

    Icon {
        anchors.centerIn: parent
        name: root.icon
        size: root.iconSize
        color: root.active ? root.activeColor : (ma.containsMouse ? root.hoverColor : root.color)
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }

    ToolTip.visible: ma.containsMouse && root.tip !== ""
    ToolTip.text: root.tip
    ToolTip.delay: 600
}
