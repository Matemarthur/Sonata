import QtQuick
import QtQuick.Controls

Item {
    id: root
    property var options: []
    property int currentIndex: 0
    property string placeholder: ""
    property string currentLabel: (currentIndex >= 0 && currentIndex < options.length)
                                  ? labelOf(options[currentIndex]) : placeholder

    signal activated(int index)

    implicitWidth: 180
    implicitHeight: 34

    function labelOf(o) { return typeof o === "string" ? o : o.label }

    Rectangle {
        anchors.fill: parent
        radius: 8
        color: ma.containsMouse || pop.visible ? Theme.surfaceHi : Theme.surface
        border.color: pop.visible ? Theme.accent : Theme.border
        border.width: 1

        Text {
            anchors.left: parent.left
            anchors.leftMargin: 12
            anchors.right: chev.left
            anchors.rightMargin: 6
            anchors.verticalCenter: parent.verticalCenter
            text: root.currentLabel
            color: Theme.text
            font.pixelSize: 13
            elide: Text.ElideRight
        }

        Icon {
            id: chev
            anchors.right: parent.right
            anchors.rightMargin: 8
            anchors.verticalCenter: parent.verticalCenter
            name: "chevron-down"
            size: 18
            color: Theme.textDim
        }
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: pop.visible ? pop.close() : pop.open()
    }

    Popup {
        id: pop
        y: root.height + 4
        width: Math.max(root.width, 180)
        padding: 4
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
        height: Math.min(col.implicitHeight + 8, 340)

        background: Rectangle {
            radius: 10
            color: Theme.popup
            border.color: Theme.border
        }

        contentItem: Flickable {
            clip: true
            contentHeight: col.implicitHeight
            boundsBehavior: Flickable.StopAtBounds

            Column {
                id: col
                width: parent.width

                Repeater {
                    model: root.options

                    delegate: Rectangle {
                        id: item
                        required property var modelData
                        required property int index
                        width: col.width
                        height: 32
                        radius: 6
                        color: im.containsMouse ? Theme.rowHover : "transparent"

                        Text {
                            anchors.left: parent.left
                            anchors.leftMargin: 10
                            anchors.right: parent.right
                            anchors.rightMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            text: root.labelOf(item.modelData)
                            color: item.index === root.currentIndex ? Theme.accent : Theme.text
                            font.pixelSize: 13
                            font.weight: item.index === root.currentIndex ? Font.DemiBold : Font.Normal
                            elide: Text.ElideRight
                        }

                        MouseArea {
                            id: im
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                // primero cerrar: activated() puede reconstruir la lista (p. ej. al cambiar el idioma)
                                var i = item.index
                                pop.close()
                                root.activated(i)
                            }
                        }
                    }
                }
            }
        }
    }
}
