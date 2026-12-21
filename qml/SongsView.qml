import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root

    signal addFolderRequested()
    signal addToPlaylistRequested(int trackId)
    signal renamePlaylistRequested(int playlistId, string name)

    readonly property var detail: library.detail
    readonly property bool inDetail: detail.kind !== undefined
    readonly property int pad: 28
    property int selectedIndex: -1

    readonly property real flex: Math.max(240, width - 2 * pad - 44 - 38 - 60 - 56 - 74)
    readonly property real wTitle: flex * 0.36
    readonly property real wArtist: flex * 0.24
    readonly property real wAlbum: flex * 0.26
    readonly property real wGenre: flex * 0.14

    function detailSubtitle() {
        var d = detail
        if (d.kind === "artist")
            return Tr.p("count.albums", d.albums) + "  ·  " + Tr.p("count.songs", d.n)
        if (d.kind === "genre")
            return Tr.p("count.songs", d.n)
        if (d.kind === "playlist")
                return library.statsText
        return ""
    }

    function backLabel() {
        var k = detail.kind
        if (k === "playlist")
            return Tr.t("nav.playlists")
        return k === "album" ? Tr.t("nav.albums") : (k === "artist" ? Tr.t("nav.artists") : Tr.t("nav.genres"))
    }

    component HeadCell: Item {
        id: cell
        property string label: ""
        property string sortKey: ""
        property bool alignRight: false
        height: 30

        Row {
            x: cell.alignRight ? cell.width - width : 0
            height: parent.height
            spacing: 3

            Text {
                width: Math.min(implicitWidth, cell.width - 17)
                anchors.verticalCenter: parent.verticalCenter
                text: cell.label
                color: library.sortField === cell.sortKey && cell.sortKey !== "" ? Theme.text : Theme.textDim
                font.pixelSize: 11
                font.weight: Font.DemiBold
                font.letterSpacing: 0.6
                elide: Text.ElideRight
            }
            Icon {
                anchors.verticalCenter: parent.verticalCenter
                visible: cell.sortKey !== "" && library.sortField === cell.sortKey
                name: library.sortAscending ? "chevron-up" : "chevron-down"
                size: 14
                color: Theme.accent
            }
        }

        MouseArea {
            anchors.fill: parent
            enabled: cell.sortKey !== ""
            cursorShape: Qt.PointingHandCursor
            onClicked: library.sortBy(cell.sortKey)
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ------------------------------------------------------------- encabezado
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: root.inDetail ? 216 : 96

            // vista normal
            Item {
                anchors.fill: parent
                visible: !root.inDetail

                Column {
                    anchors.left: parent.left
                    anchors.leftMargin: root.pad
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 4

                    Text {
                        text: library.viewTitle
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

                Row {
                    anchors.right: parent.right
                    anchors.rightMargin: root.pad
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 10
                    visible: list.count > 0

                    PillButton { text: Tr.t("songs.play"); icon: "play"; accent: true; onClicked: library.playAll(false) }
                    PillButton { text: Tr.t("songs.shuffle"); icon: "shuffle"; onClicked: library.playAll(true) }
                }
            }

            // vista de detalle (álbum, artista, género)
            Item {
                anchors.fill: parent
                visible: root.inDetail

                Row {
                    x: root.pad - 8
                    y: 12
                    spacing: 0

                    IconButton {
                        icon: "chevron-left"
                        iconSize: 20
                        color: Theme.textDim
                        onClicked: library.back()
                    }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: root.inDetail ? root.backLabel() : ""
                        color: Theme.textDim
                        font.pixelSize: 13
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: library.back()
                        }
                    }
                }

                Cover {
                    id: bigCover
                    x: root.pad
                    y: 52
                    width: 148
                    height: 148
                    source: root.detail.art || ""
                    iconSize: 56
                }

                Column {
                    anchors.left: bigCover.right
                    anchors.leftMargin: 24
                    anchors.right: parent.right
                    anchors.rightMargin: root.pad
                    anchors.verticalCenter: bigCover.verticalCenter
                    spacing: 6

                    Text {
                        width: parent.width
                        text: root.detail.kind === "artist" ? Tr.artist(root.detail.title) : (root.detail.title || "")
                        color: Theme.text
                        font.pixelSize: 30
                        font.weight: Font.Bold
                        elide: Text.ElideRight
                    }
                    Text {
                        width: parent.width
                        visible: root.detail.kind === "album"
                        text: Tr.artist(root.detail.subtitle || "")
                        color: Theme.accent
                        font.pixelSize: 17
                        elide: Text.ElideRight
                    }
                    Text {
                        width: parent.width
                        text: root.detail.kind === "album"
                              ? ((root.detail.year > 0 ? root.detail.year + "  ·  " : "") + library.statsText)
                              : root.detailSubtitle()
                        color: Theme.textDim
                        font.pixelSize: 13
                        elide: Text.ElideRight
                    }
                    Item { width: 1; height: 6 }
                    Row {
                        spacing: 10
                        PillButton { text: Tr.t("songs.play"); icon: "play"; accent: true; onClicked: library.playAll(false) }
                        PillButton { text: Tr.t("songs.shuffle"); icon: "shuffle"; onClicked: library.playAll(true)}
                        IconButton {
                                visible: root.detail.kind === "playlist"
                                anchors.verticalCenter: parent.verticalCenter
                                icon: "edit"
                                iconSize: 20
                                tip: Tr.t("pl.rename")
                                onClicked: root.renamePlaylistRequested(root.detail.id, root.detail.title)
                            }
                            IconButton {
                                visible: root.detail.kind === "playlist"
                                anchors.verticalCenter: parent.verticalCenter
                                icon: "trash"
                                iconSize: 20
                                tip: Tr.t("pl.delete")
                                onClicked: deletePlaylistDialog.open()

                        }
                    }
                }
            }
        }

        // ------------------------------------------------------------- columnas
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 30
            visible: list.count > 0

            Row {
                x: root.pad
                height: parent.height

                HeadCell { width: 44; label: "#"; sortKey: root.inDetail && root.detail.kind === "album" ? "track_no" : "" }
                Item { width: 38; height: 30 }
                HeadCell { width: root.wTitle; label: Tr.t("col.title").toUpperCase(); sortKey: "title" }
                HeadCell { width: root.wArtist; label: Tr.t("col.artist").toUpperCase(); sortKey: "artist" }
                HeadCell { width: root.wAlbum; label: Tr.t("col.album").toUpperCase(); sortKey: "album" }
                HeadCell { width: root.wGenre; label: Tr.t("col.genre").toUpperCase(); sortKey: "genre" }
                HeadCell { width: 60; label: Tr.t("col.year").toUpperCase(); sortKey: "year" }
                HeadCell { width: 56; label: Tr.t("col.plays").toUpperCase(); sortKey: "play_count"; alignRight: true }
                HeadCell { width: 74; label: Tr.t("col.time").toUpperCase(); sortKey: "duration"; alignRight: true }
            }

            Rectangle {
                anchors.bottom: parent.bottom
                x: root.pad
                width: parent.width - 2 * root.pad
                height: 1
                color: Theme.border
            }
        }

        // ------------------------------------------------------------- lista
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: library.trackModel
            boundsBehavior: Flickable.StopAtBounds
            reuseItems: true
            ScrollBar.vertical: ThinScrollBar {}

            delegate: Rectangle {
                id: row
                required property var model
                required property int index

                readonly property bool isCurrent: player.currentTrack.id === model.id
                readonly property bool hot: rowMouse.containsMouse || favBtn.hovered || playMouse.containsMouse

                width: list.width
                height: 34
                color: index === root.selectedIndex
                       ? Theme.rowSelected
                       : (hot ? Theme.rowHover : (index % 2 === 1 ? Theme.rowAlt : "transparent"))

                MouseArea {
                    id: rowMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    onClicked: function (m) {
                        root.selectedIndex = row.index
                        if (m.button === Qt.RightButton) {
                            var p = rowMouse.mapToItem(Overlay.overlay, m.x, m.y)
                            menu.row = row.index
                            menu.entries = [
                                { id: "play", label: Tr.t("menu.play"), icon: "play" },
                                { id: "next", label: Tr.t("menu.play_next"), icon: "next" },
                                { id: "queue", label: Tr.t("menu.queue"), icon: "queue" },
                                { id: "playlist", label: Tr.t("menu.add_playlist"), icon: "add" },
                                { sep: true },
                                { id: "info", label: Tr.t("menu.info"), icon: "edit" },
                                { id: "fav", icon: row.model.favorite ? "heart-outline" : "heart",
                                    label: row.model.favorite ? Tr.t("menu.unfav") : Tr.t("menu.fav") },
                                        { sep: true },
                                        { id: "delete", label: Tr.t("menu.delete"), icon: "trash" }
                            ]

                            if (root.detail.kind === "playlist") {
                                var items = menu.entries.slice()
                                var at = items.findIndex(function (e) { return e.id === "playlist" })
                                items.splice(at + 1, 0, { id: "remove", label: Tr.t("pl.remove"), icon: "trash" })
                                menu.entries = items
                            }

                            menu.openAt(p.x, p.y)
                        }
                    }
                    onDoubleClicked: library.playRow(row.index)
                }

                Row {
                    x: root.pad
                    height: parent.height

                    Item {
                        width: 44
                        height: row.height

                        Text {
                            anchors.left: parent.left
                            anchors.leftMargin: 6
                            anchors.verticalCenter: parent.verticalCenter
                            visible: !row.isCurrent && !row.hot
                            text: root.inDetail && root.detail.kind === "album" && row.model.track_no > 0
                                  ? row.model.track_no : row.index + 1
                            color: Theme.textFaint
                            font.pixelSize: 12
                        }
                        Icon {
                            anchors.left: parent.left
                            anchors.leftMargin: 4
                            anchors.verticalCenter: parent.verticalCenter
                            visible: row.isCurrent || row.hot
                            name: row.isCurrent
                            ? (playMouse.containsMouse ? (player.playing ? "pause" : "play") : "volume")
                            : "play"
                            size: 16
                            color: row.isCurrent ? Theme.accent : Theme.textDim
                        }

                        MouseArea {
                            id: playMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                root.selectedIndex = row.index
                                row.isCurrent ? player.togglePlay() : library.playRow(row.index)
                            }
                            onDoubleClicked: {}
                        }

                    }

                    Item {
                        width: 38
                        height: row.height

                        IconButton {
                            id: favBtn
                            anchors.centerIn: parent
                            visible: row.model.favorite || row.hot
                            icon: row.model.favorite ? "heart" : "heart-outline"
                            iconSize: 16
                            implicitWidth: 30
                            implicitHeight: 30
                            active: row.model.favorite
                            onClicked: library.toggleFavoriteRow(row.index)
                        }
                    }

                    Text {
                        width: root.wTitle - 10
                        height: row.height
                        verticalAlignment: Text.AlignVCenter
                        text: row.model.title
                        color: row.isCurrent ? Theme.accent : Theme.text
                        font.pixelSize: 13
                        font.weight: row.isCurrent ? Font.DemiBold : Font.Normal
                        elide: Text.ElideRight
                    }
                    Item { width: 10; height: 1 }
                    Text {
                        width: root.wArtist - 10
                        height: row.height
                        verticalAlignment: Text.AlignVCenter
                        text: Tr.artist(row.model.artist)
                        color: Theme.textDim
                        font.pixelSize: 13
                        elide: Text.ElideRight
                    }
                    Item { width: 10; height: 1 }
                    Text {
                        width: root.wAlbum - 10
                        height: row.height
                        verticalAlignment: Text.AlignVCenter
                        text: row.model.album
                        color: Theme.textDim
                        font.pixelSize: 13
                        elide: Text.ElideRight
                    }
                    Item { width: 10; height: 1 }
                    Text {
                        width: root.wGenre - 10
                        height: row.height
                        verticalAlignment: Text.AlignVCenter
                        text: row.model.genre
                        color: Theme.textDim
                        font.pixelSize: 13
                        elide: Text.ElideRight
                    }
                    Item { width: 10; height: 1 }
                    Text {
                        width: 60
                        height: row.height
                        verticalAlignment: Text.AlignVCenter
                        text: row.model.year > 0 ? row.model.year : ""
                        color: Theme.textDim
                        font.pixelSize: 13
                    }
                    Text {
                        width: 56
                        height: row.height
                        verticalAlignment: Text.AlignVCenter
                        horizontalAlignment: Text.AlignRight
                        text: row.model.play_count > 0 ? row.model.play_count : ""
                        color: Theme.textFaint
                        font.pixelSize: 12
                    }
                    Text {
                        width: 74
                        height: row.height
                        verticalAlignment: Text.AlignVCenter
                        horizontalAlignment: Text.AlignRight
                        text: Theme.fmtTime(row.model.duration)
                        color: Theme.textDim
                        font.pixelSize: 13
                    }
                }
            }
        }
    }

    // ----------------------------------------------------------------- vacío
    Column {
        anchors.centerIn: parent
        anchors.verticalCenterOffset: 40
        spacing: 14
        visible: list.count === 0 && !library.scanning

        Icon {
            anchors.horizontalCenter: parent.horizontalCenter
            name: library.hasLibrary ? "search" : "note"
            size: 56
            color: Theme.textFaint
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: library.hasLibrary
                 ? (library.search !== "" ? Tr.t("songs.no_results", library.search) : (root.detail.kind === "playlist" ? Tr.t("pl.empty_detail") : Tr.t("songs.empty_here")))
                  : Tr.t("songs.empty_library")
            color: Theme.text
            font.pixelSize: 18
            font.weight: Font.DemiBold
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: !library.hasLibrary
            text: Tr.t("songs.empty_hint")
            color: Theme.textDim
            font.pixelSize: 13
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10
            visible: !library.hasLibrary

            PillButton {
                visible: library.defaultMusicFolder !== ""
                text: Tr.t("songs.use_music_folder")
                icon: "folder"
                accent: true
                onClicked: library.addFolder(library.defaultMusicFolder)
            }
            PillButton {
                text: Tr.t("songs.pick_folder")
                icon: "folder"
                accent: library.defaultMusicFolder === ""
                onClicked: root.addFolderRequested()
            }
        }
    }

    Text {
        anchors.centerIn: parent
        visible: list.count === 0 && library.scanning
        text: Tr.t("songs.reading")
        color: Theme.textDim
        font.pixelSize: 15
    }

    RowMenu {
        id: menu
        onTriggered: function (id) {
            if (id === "play") library.playRow(row)
            else if (id === "next") library.playNextRow(row)
            else if (id === "queue") library.enqueueRow(row)
            else if (id === "playlist") root.addToPlaylistRequested(library.trackIdAt(row))
            else if (id === "remove") library.removeFromPlaylistRow(row)
            else if (id === "fav") library.toggleFavoriteRow(row)
            else if (id === "info") infoDialog.openFor(row)
            else if (id === "delete") deleteDialog.askFor(row)
        }
    }
    ConfirmDialog {
        id: deleteDialog
        property int row: -1
        danger: true
        title: Tr.t("del.title")
        confirmText: Tr.t("del.confirm")
        function askFor(index) {
            row = index
            text = Tr.t("del.text", library.trackPath(index))
            open()
        }
        onConfirmed: library.deleteTrack(row)
    }
    ConfirmDialog {
        id: deletePlaylistDialog
        danger: true
        title: Tr.t("pl.delete_title")
        confirmText: Tr.t("pl.delete")
        text: Tr.t("pl.delete_text", root.detail.title || "")
        onConfirmed: library.deletePlaylist(root.detail.id)
    }
    TrackInfoDialog { id: infoDialog }
}
