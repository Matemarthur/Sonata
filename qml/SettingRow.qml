import QtQuick
import QtQuick.Layouts

// Fila de ajuste: título y descripción a la izquierda, control a la derecha.
// Con stacked: true, el control va debajo y ocupa todo el ancho.
Item {
    id: root
    property string title: ""
    property string description: ""
    property bool stacked: false
    property bool last: false
    default property alias content: slot.data

    Layout.fillWidth: true
    implicitHeight: (stacked
                     ? texts.implicitHeight + 14 + slot.height
                     : Math.max(texts.implicitHeight, slot.height)) + 30

    Column {
        id: texts
        x: 0
        y: 15
        width: root.stacked ? root.width : Math.max(140, root.width - slot.width - 28)
        spacing: 3

        Text {
            width: parent.width
            text: root.title
            color: Theme.text
            font.pixelSize: 14
            font.weight: Font.DemiBold
            wrapMode: Text.WordWrap
        }
        Text {
            width: parent.width
            visible: root.description !== ""
            text: root.description
            color: Theme.textDim
            font.pixelSize: 12
            wrapMode: Text.WordWrap
        }
    }

    Item {
        id: slot
        width: root.stacked ? root.width : childrenRect.width
        height: childrenRect.height
        x: root.stacked ? 0 : root.width - width
        y: root.stacked ? 15 + texts.implicitHeight + 14 : (root.height - height) / 2
    }

    Rectangle {
        visible: !root.last
        anchors.bottom: parent.bottom
        width: parent.width
        height: 1
        color: Theme.border
    }
}
