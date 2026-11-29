import QtQuick

Item {
    id: root
    property url source: ""
    property real iconSize: width * 0.38
    property bool framed: true

    readonly property bool ready: img.status === Image.Ready
    readonly property int decodeSize: Math.max(128, Math.ceil(Math.max(width, height) / 64) * 128)

    Rectangle {
        anchors.fill: parent
        visible: !root.ready
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#2c313c" }
            GradientStop { position: 1.0; color: "#171a20" }
        }
    }

    Icon {
        anchors.centerIn: parent
        visible: !root.ready
        name: "note"
        size: root.iconSize
        color: "#4b5260"
    }

    Image {
        id: img
        anchors.fill: parent
        source: root.source
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: true
        smooth: true
        mipmap: true
        sourceSize: Qt.size(root.decodeSize, root.decodeSize)
    }

    Rectangle {
        anchors.fill: parent
        visible: root.framed
        color: "transparent"
        border.color: Qt.rgba(1, 1, 1, 0.10)
        border.width: 1
    }
}
