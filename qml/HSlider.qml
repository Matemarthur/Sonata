import QtQuick

Item {
    id: root
    property real value: 0
    property real from: 0
    property real to: 1
    property color color: Theme.accent
    property color trackColor: Theme.track
    property real trackHeight: 4
    property real wheelStep: 0
    property alias pressed: ma.pressed
    property alias hovered: ma.containsMouse
    property real dragValue: 0

    signal moved(real value)
    signal committed(real value)

    readonly property real shown: ma.pressed ? dragValue : value
    readonly property real frac: to > from ? Math.max(0, Math.min(1, (shown - from) / (to - from))) : 0

    implicitWidth: 120
    implicitHeight: 20

    function valueAt(px) {
        var f = Math.max(0, Math.min(1, px / width))
        return from + f * (to - from)
    }

    Rectangle {
        id: track
        anchors.verticalCenter: parent.verticalCenter
        width: parent.width
        height: root.trackHeight + (ma.containsMouse || ma.pressed ? 2 : 0)
        radius: height / 2
        color: root.trackColor
        Behavior on height { NumberAnimation { duration: 90 } }

        Rectangle {
            width: parent.width * root.frac
            height: parent.height
            radius: height / 2
            color: root.color
        }
    }

    Rectangle {
        x: root.frac * root.width - width / 2
        anchors.verticalCenter: parent.verticalCenter
        width: 13
        height: 13
        radius: 7
        color: Theme.handle
        border.color: Theme.handleBorder
        border.width: 1
        opacity: (ma.containsMouse || ma.pressed) ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 90 } }
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onPressed: function (m) {
            root.dragValue = root.valueAt(m.x)
            root.moved(root.dragValue)
        }
        onPositionChanged: function (m) {
            if (pressed) {
                root.dragValue = root.valueAt(m.x)
                root.moved(root.dragValue)
            }
        }
        onReleased: function (m) {
            root.dragValue = root.valueAt(m.x)
            root.committed(root.dragValue)
        }
        onWheel: function (w) {
            if (root.wheelStep > 0) {
                var v = root.value + (w.angleDelta.y > 0 ? 1 : -1) * root.wheelStep
                root.moved(Math.max(root.from, Math.min(root.to, v)))
            }
        }
    }
}
