import QtQuick
import QtQuick.Controls

// Lista reutilizable para Artistas y Géneros.
Item {
    id: root
    property string title: ""
    property var listModel
    property string nameField: "artist"
    property string iconName: "artist"
    property string emptyText: ""
    property var describe: function (m) { return "" }
    property var displayName: function (v) { return v }
    property string actionText: ""
    signal opened(string name, var model)
    signal actionTriggered()

    readonly property int pad: 28

    ListView {
        id: list
        anchors.fill: parent
        clip: true
        model: root.listModel
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ThinScrollBar {}

        header: Item {
            width: list.width
            height: 96

            Column {
                anchors.left: parent.left
                anchors.leftMargin: root.pad
                anchors.verticalCenter: parent.verticalCenter
                spacing: 4
                Text {
                    text: root.title
                    color: Theme.text
                    font.pixelSize: 28
                    font.weight: Font.Bold
                }
                Text {
                    text: library.search !== "" ? Tr.t("songs.results_for", library.search) : library.statsText
                    color: Theme.textDim
                    font.pixelSize: 13
                }
            }


            PillButton {
                visible: root.actionText !== "" && (list.count > 0 || library.search !== "")
                anchors.right: parent.right
                anchors.rightMargin: root.pad
                anchors.verticalCenter: parent.verticalCenter
                text: root.actionText
                icon: "add"
                accent: true
                onClicked: root.actionTriggered()
            }

        }

        delegate: Rectangle {
            id: row
            required property var model
            required property int index
            width: list.width
            height: 62
            color: rowMouse.containsMouse ? Theme.rowHover : (index % 2 === 1 ? Theme.rowAlt : "transparent")

            Cover {
                id: thumb
                x: root.pad
                anchors.verticalCenter: parent.verticalCenter
                width: 44
                height: 44
                source: row.model.art || ""
                iconSize: 18
            }

            Text {
                anchors.left: thumb.right
                anchors.leftMargin: 16
                anchors.right: meta.left
                anchors.rightMargin: 12
                anchors.verticalCenter: parent.verticalCenter
                text: root.displayName(row.model[root.nameField])
                color: Theme.text
                font.pixelSize: 14
                font.weight: Font.DemiBold
                elide: Text.ElideRight
            }

            Text {
                id: meta
                anchors.right: parent.right
                anchors.rightMargin: root.pad
                anchors.verticalCenter: parent.verticalCenter
                text: root.describe(row.model)
                color: Theme.textDim
                font.pixelSize: 13
            }

            MouseArea {
                id: rowMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: root.opened(row.model[root.nameField], row.model)
            }
        }
    }

    Column {
        anchors.centerIn: parent
        spacing: 12
        visible: list.count === 0 && !library.scanning

        Icon { anchors.horizontalCenter: parent.horizontalCenter; name: root.iconName; size: 52; color: Theme.textFaint }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: library.search !== "" ? Tr.t("songs.no_results", library.search) : root.emptyText
            color: Theme.text
            font.pixelSize: 17
            font.weight: Font.DemiBold
        }
        PillButton {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.actionText !== "" && library.search === ""
            text: root.actionText
            icon: "add"
            accent: true
            onClicked: root.actionTriggered()
        }
    }
}
