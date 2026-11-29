import QtQuick
import QtQuick.Controls

ScrollBar {
    id: bar
    policy: ScrollBar.AsNeeded
    implicitWidth: 12
    minimumSize: 0.08

    contentItem: Rectangle {
        implicitWidth: 6
        radius: 3
        color: bar.pressed ? Theme.scrollHi : Theme.scroll
        opacity: bar.active || bar.hovered ? 1.0 : 0.0
        Behavior on opacity { NumberAnimation { duration: 150 } }
    }

    background: Item {}
}
