import QtQuick

// Tarjeta de tema con una vista previa en miniatura.
Item {
    id: root
    property string themeId: "dark"
    property string label: ""
    property bool selected: false

    signal clicked()

    implicitWidth: 132
    implicitHeight: 112

    component Mini: Item {
        id: mini
        property var pal
        property color accent

        Rectangle { anchors.fill: parent; color: mini.pal.bg }
        Rectangle { width: parent.width; height: 14; color: mini.pal.panel }
        Rectangle { x: 6; y: 4; width: 6; height: 6; radius: 3; color: mini.accent }
        Rectangle { x: 16; y: 5; width: 36; height: 4; radius: 2; color: mini.pal.textFaint }
        Rectangle { y: 14; width: 30; height: parent.height - 14; color: mini.pal.sidebar }
        Rectangle { x: 5; y: 22; width: 20; height: 5; radius: 2; color: mini.accent; opacity: 0.85 }
        Rectangle { x: 5; y: 32; width: 16; height: 4; radius: 2; color: mini.pal.textFaint }
        Rectangle { x: 5; y: 41; width: 18; height: 4; radius: 2; color: mini.pal.textFaint }
        Column {
            x: 38
            y: 22
            spacing: 6
            Repeater {
                model: 5
                delegate: Rectangle {
                    required property int index
                    width: 52 + (index % 2) * 10
                    height: 4
                    radius: 2
                    color: index === 1 ? mini.accent : mini.pal.textDim
                    opacity: index === 1 ? 0.9 : 0.55
                }
            }
        }
    }

    Rectangle {
        id: frame
        width: parent.width
        height: 84
        radius: 8
        color: "transparent"
        border.width: root.selected ? 2 : 1
        border.color: root.selected ? Theme.accent : Theme.border
        z: 2
    }

    Item {
        x: 3
        y: 3
        width: frame.width - 6
        height: frame.height - 6

        // tema único
        Mini {
            anchors.fill: parent
            visible: root.themeId !== "system"
            pal: Theme.palettes[root.themeId === "system" ? "dark" : root.themeId]
            accent: Theme.accentFor(prefs.accent, root.themeId === "light")
        }

        // "Sistema": mitad oscuro, mitad claro
        Item {
            anchors.fill: parent
            visible: root.themeId === "system"

            Item {
                width: parent.width / 2
                height: parent.height
                clip: true
                Mini {
                    width: root.width - 6
                    height: parent.height
                    pal: Theme.palettes.dark
                    accent: Theme.accentFor(prefs.accent, false)
                }
            }
            Item {
                x: parent.width / 2
                width: parent.width / 2
                height: parent.height
                clip: true
                Mini {
                    x: -width / 2
                    width: root.width - 6
                    height: parent.height
                    pal: Theme.palettes.light
                    accent: Theme.accentFor(prefs.accent, true)
                }
            }
        }
    }

    Text {
        anchors.top: frame.bottom
        anchors.topMargin: 8
        anchors.horizontalCenter: parent.horizontalCenter
        text: root.label
        color: root.selected ? Theme.text : Theme.textDim
        font.pixelSize: 13
        font.weight: root.selected ? Font.DemiBold : Font.Normal
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
