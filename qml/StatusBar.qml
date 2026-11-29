import QtQuick

Rectangle {
    implicitHeight: 28
    color: Theme.panel

    Rectangle {
        anchors.top: parent.top
        width: parent.width
        height: 1
        color: Theme.border
    }

    Text {
        anchors.centerIn: parent
        text: library.statsText
        color: Theme.textDim
        font.pixelSize: 12
    }

    Text {
        visible: player.engineName !== "mpv"
        anchors.left: parent.left
        anchors.leftMargin: 14
        anchors.verticalCenter: parent.verticalCenter
        text: "Sin audio: falta libmpv (modo simulado)"
        color: Theme.accent
        font.pixelSize: 11
    }
}
