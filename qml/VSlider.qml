import QtQuick

Item {
    id: root
    property real value: 0
    property real from: -12
    property real to: 12
    property real step: 0.5
    property bool bipolar: true
    property color color: Theme.accent
    property real dragValue: 0

    signal moved(real value)
    signal reset()

    implicitWidth: 36
    implicitHeight: 200

    readonly property real shown: ma.pressed ? dragValue : value
    readonly property real frac: Math.max(0, Math.min(1, (shown - from) / (to - from)))
    readonly property real handleY: height * (1 - frac)
    readonly property real zeroY: height * (1 - (0 - from) / (to - from))

    function valueAt(py) {
        var f = 1 - Math.max(0, Math.min(1, py / height))
        var v = from + f * (to - from)
        return Math.round(v / step) * step
    }

    Rectangle {
        id: track
        x: parent.width / 2 - 2
        width: 4
        height: parent.height
        radius: 2
        color: Theme.track
    }

    Rectangle {
        x: track.x
        width: 4
        radius: 2
        color: root.color
        y: root.bipolar ? Math.min(root.handleY, root.zeroY) : root.handleY
        height: root.bipolar ? Math.abs(root.handleY - root.zeroY) : root.height - root.handleY
    }

    Rectangle {
        visible: root.bipolar
        x: 4
        width: parent.width - 8
        height: 1
        y: root.zeroY
        color: Theme.trackZero
    }

    Rectangle {
        x: parent.width / 2 - width / 2
        y: root.handleY - height / 2
        width: ma.pressed ? 20 : 16
        height: width
        radius: width / 2
        color: Theme.handle
        border.color: root.color
        border.width: 3
        Behavior on width { NumberAnimation { duration: 80 } }
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onPressed: function (m) {
            root.dragValue = root.valueAt(m.y)
            root.moved(root.dragValue)
        }
        onPositionChanged: function (m) {
            if (pressed) {
                root.dragValue = root.valueAt(m.y)
                root.moved(root.dragValue)
            }
        }
        onDoubleClicked: root.reset()
    }
}
