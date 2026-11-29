import QtQuick
import QtQuick.Layouts

Rectangle {
    id: card
    default property alias content: inner.data

    Layout.fillWidth: true
    implicitHeight: inner.implicitHeight
    radius: 12
    color: Theme.panel
    border.color: Theme.border
    border.width: 1

    ColumnLayout {
        id: inner
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 20
        anchors.rightMargin: 20
        spacing: 0
    }
}
