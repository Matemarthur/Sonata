import QtQuick

Rectangle {
    id: root
    property string message: ""

    function show(text) {
        message = text
        hideTimer.restart()
        opacity = 1
    }

    anchors.horizontalCenter: parent.horizontalCenter
    width: Math.min(parent.width - 60, label.implicitWidth + 40)
    height: 40
    radius: 20
    color: Theme.toast
    border.color: Theme.border
    opacity: 0
    visible: opacity > 0
    z: 100
    Behavior on opacity { NumberAnimation { duration: 180 } }

    Text {
        id: label
        anchors.centerIn: parent
        width: parent.width - 32
        horizontalAlignment: Text.AlignHCenter
        text: root.message
        color: Theme.text
        font.pixelSize: 13
        elide: Text.ElideRight
    }

    Timer {
        id: hideTimer
        interval: 3200
        onTriggered: root.opacity = 0
    }
}
