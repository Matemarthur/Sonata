import QtQuick

// Interruptor. Uso: Toggle { checked: algo; onToggled: function (v) { algo = v } }
Rectangle {
    id: root
    property bool checked: false
    property color tint: Theme.accent

    signal toggled(bool value)

    implicitWidth: 42
    implicitHeight: 24
    radius: 12
    color: checked ? tint : Theme.switchOff
    Behavior on color { ColorAnimation { duration: 120 } }

    Rectangle {
        x: root.checked ? parent.width - width - 3 : 3
        anchors.verticalCenter: parent.verticalCenter
        width: 18
        height: 18
        radius: 9
        color: "#ffffff"
        Behavior on x { NumberAnimation { duration: 120 } }
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: root.toggled(!root.checked)
    }
}
