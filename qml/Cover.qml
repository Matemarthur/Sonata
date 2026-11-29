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
            GradientStop { position: 0.0; color: Theme.ph1 }
            GradientStop { position: 1.0; color: Theme.ph2 }
        }
    }

    Icon {
        anchors.centerIn: parent
        visible: !root.ready
        name: "note"
        size: root.iconSize
        color: Theme.phIcon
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
        border.color: Theme.frame
        border.width: 1
    }
}
