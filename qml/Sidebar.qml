import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    color: Theme.sidebar

    signal addFolderRequested()
    signal newSmartRequested()

    function iconFor(name) {
        return ({ "star": "star", "add": "add", "history": "history", "note": "note",
                  "favorite": "heart", "smart": "smart" })[name] || "smart"
    }

    Rectangle {
        anchors.right: parent.right
        width: 1
        height: parent.height
        color: Theme.border
    }

    component SideItem: Rectangle {
        id: it
        property string icon: ""
        property string label: ""
        property bool selected: false
        property bool deletable: false
        signal clicked()
        signal deleteClicked()

        Layout.fillWidth: true
        implicitHeight: 34
        radius: 8
        color: selected ? Theme.accentDim : (ma.containsMouse ? Theme.hover : "transparent")

        MouseArea {
            id: ma
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: it.clicked()
        }

        Icon {
            id: lead
            anchors.left: parent.left
            anchors.leftMargin: 12
            anchors.verticalCenter: parent.verticalCenter
            name: it.icon
            size: 18
            color: it.selected ? Theme.accent : Theme.textDim
        }

        Text {
            anchors.left: lead.right
            anchors.leftMargin: 11
            anchors.right: del.visible ? del.left : parent.right
            anchors.rightMargin: 8
            anchors.verticalCenter: parent.verticalCenter
            text: it.label
            color: it.selected ? Theme.text : Theme.textDim
            font.pixelSize: 13
            font.weight: it.selected ? Font.DemiBold : Font.Normal
            elide: Text.ElideRight
        }

        IconButton {
            id: del
            visible: it.deletable && ma.containsMouse
            anchors.right: parent.right
            anchors.rightMargin: 2
            anchors.verticalCenter: parent.verticalCenter
            icon: "trash"
            iconSize: 15
            implicitWidth: 28
            implicitHeight: 28
            tip: Tr.t("nav.smart_delete")
            onClicked: it.deleteClicked()
        }
    }

    component SectionLabel: Text {
        Layout.fillWidth: true
        Layout.leftMargin: 12
        Layout.topMargin: 14
        Layout.bottomMargin: 4
        color: Theme.textFaint
        font.pixelSize: 11
        font.weight: Font.DemiBold
        font.letterSpacing: 1.2
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 12
        anchors.topMargin: 8
        spacing: 2

        SectionLabel { text: Tr.t("nav.library").toUpperCase() }

        SideItem {
            icon: "songs"
            label: Tr.t("nav.songs")
            selected: library.section === "songs"
            onClicked: library.setSection("songs")
        }
        SideItem {
            icon: "album"
            label: Tr.t("nav.albums")
            selected: library.section === "albums"
            onClicked: library.setSection("albums")
        }
        SideItem {
            icon: "artist"
            label: Tr.t("nav.artists")
            selected: library.section === "artists"
            onClicked: library.setSection("artists")
        }
        SideItem {
            icon: "genre"
            label: Tr.t("nav.genres")
            selected: library.section === "genres"
            onClicked: library.setSection("genres")
        }

        SideItem {
            icon: "queue"
            label: Tr.t("nav.playlists")
            selected: library.section === "playlists"
            onClicked: library.setSection("playlists")
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 14
            Layout.bottomMargin: 4
            Text {
                Layout.fillWidth: true
                Layout.leftMargin: 12
                text: Tr.t("nav.smart").toUpperCase()
                color: Theme.textFaint
                font.pixelSize: 11
                font.weight: Font.DemiBold
                font.letterSpacing: 1.2
            }
            IconButton {
                icon: "add"
                iconSize: 16
                implicitWidth: 26
                implicitHeight: 26
                tip: Tr.t("nav.smart_new")
                onClicked: root.newSmartRequested()
            }
        }

        ListView {
            id: smartList
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 2
            model: library.smartModel
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ThinScrollBar {}

            delegate: SideItem {
                id: smartItem
                required property var model
                width: smartList.width
                icon: root.iconFor(model.icon)
                label: model.name
                deletable: !model.builtin
                selected: library.section === "smart" && library.smartId === model.id
                onClicked: library.openSmart(model.id)
                onDeleteClicked: library.deleteSmartPlaylist(model.id)
            }
        }

        // --- pie: progreso de escaneo y acciones -------------------------------------
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6
            visible: library.scanning

            Text {
                text: Tr.t("nav.scanning", Math.round(library.scanProgress * 100))
                color: Theme.textDim
                font.pixelSize: 11
            }
            Rectangle {
                Layout.fillWidth: true
                height: 3
                radius: 2
                color: Theme.track
                Rectangle {
                    width: parent.width * library.scanProgress
                    height: parent.height
                    radius: 2
                    color: Theme.accent
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.topMargin: 6
            height: 1
            color: Theme.border
        }

        SideItem {
            icon: "folder"
            label: Tr.t("nav.add_folder")
            onClicked: root.addFolderRequested()
        }
        SideItem {
            icon: "refresh"
            label: Tr.t("nav.refresh")
            onClicked: library.rescan()
        }
    }
}
