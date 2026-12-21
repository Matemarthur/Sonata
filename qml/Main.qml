import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

ApplicationWindow {
    id: win
    width: 1280
    height: 800
    minimumWidth: 960
    minimumHeight: 600
    visible: true
    title: player.currentTrack.title !== undefined
           ? player.currentTrack.title + " — " + Tr.artist(player.currentTrack.artist)
           : "Sonata"
    color: Theme.bg

    property bool nowPlaying: false
    property bool settingsOpen: false

    onNowPlayingChanged: if (nowPlaying) settingsOpen = false
    onSettingsOpenChanged: if (settingsOpen) nowPlaying = false

    function openFolderDialog() { folderDialog.open() }

    Component.onCompleted: {
        if (player.engineError !== "")
            console.warn(player.engineError)
    }

    FolderDialog {
        id: folderDialog
        title: Tr.t("dialog.pick_folder")
        onAccepted: library.addFolder(selectedFolder.toString())
    }

    SmartDialog { id: smartDialog; objectName: "smartDialog" }

    PlaylistDialog {
        id: playlistDialog
        objectName: "playlistDialog"
        title: renameId > 0 ? Tr.t("pl.rename") : Tr.t("pl.new")
        confirmText: renameId > 0 ? Tr.t("info.save") : Tr.t("pl.create")
        onSubmitted: function (name) {
            var ok
            if (playlistDialog.renameId > 0)
                ok = library.renamePlaylist(playlistDialog.renameId, name)
                else if (playlistDialog.forTrack > 0)
                    ok = library.createPlaylistWith(name, playlistDialog.forTrack)
                    else
                        ok = library.createPlaylist(name)
            if (ok) playlistDialog.close()
        }
    }
    PlaylistPicker {
        id: playlistPicker
        objectName: "playlistPicker"
        onNewRequested: function (trackId) { playlistDialog.openFor(trackId) }
    }

    Connections {
        target: library
        function onToast(text) { toast.show(text) }
    }
    Connections {
        target: player
        function onMessage(text) { toast.show(text) }
    }
    Connections {
        target: clicks
        function onPressed(x, y) { topBar.clearSearchFocus(Qt.point(x, y)) }
    }


    // atajos de teclado
    Shortcut {
        sequence: "Space"
        enabled: !topBar.searchFocused && !smartDialog.visible && !playlistDialog.visible
        onActivated: player.togglePlay()
    }
    Shortcut { sequence: "Ctrl+F"; onActivated: topBar.focusSearch() }
    Shortcut { sequence: "Ctrl+Right"; onActivated: player.next() }
    Shortcut { sequence: "Ctrl+Left"; onActivated: player.previous() }
    Shortcut { sequence: "Ctrl+Up"; onActivated: player.volume = Math.min(100, player.volume + 5) }
    Shortcut { sequence: "Ctrl+Down"; onActivated: player.volume = Math.max(0, player.volume - 5) }
    Shortcut { sequence: "Ctrl+L"; onActivated: win.nowPlaying = !win.nowPlaying }
    Shortcut { sequence: "Ctrl+,"; onActivated: win.settingsOpen = !win.settingsOpen }
    Shortcut {
        sequence: "Escape"
        enabled: win.nowPlaying || win.settingsOpen
        onActivated: { win.nowPlaying = false; win.settingsOpen = false }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        TopBar {
            id: topBar
            Layout.fillWidth: true
            Layout.preferredHeight: 76
            nowPlayingOpen: win.nowPlaying
            settingsOpen: win.settingsOpen
            onToggleNowPlaying: win.nowPlaying = !win.nowPlaying
            onToggleSettings: win.settingsOpen = !win.settingsOpen
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            RowLayout {
                anchors.fill: parent
                spacing: 0

                Sidebar {
                    Layout.preferredWidth: 232
                    Layout.fillHeight: true
                    onAddFolderRequested: win.openFolderDialog()
                    onNewSmartRequested: smartDialog.open()
                }

                // contenido de la biblioteca
                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true

                    Loader {
                        anchors.fill: parent
                        sourceComponent: {
                            var s = library.section
                            var inDetail = library.detail.kind !== undefined
                            if (s === "albums" && !inDetail) return albumsComp
                            if (s === "artists" && !inDetail) return artistsComp
                            if (s === "genres" && !inDetail) return genresComp
                            if (s === "playlists" && !inDetail) return playlistsComp
                            return songsComp
                        }
                    }
                }
            }

            // pantalla de reproducción (se desliza desde abajo)
            NowPlaying {
                id: nowView
                objectName: "nowView"
                width: parent.width
                height: parent.height
                y: win.nowPlaying ? 0 : parent.height
                visible: y < parent.height
                onCloseRequested: win.nowPlaying = false
                onAddToPlaylistRequested: function (trackId) { playlistPicker.openFor(trackId) }
                Behavior on y { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }

                // la animación del espectro solo corre cuando se ve
                Binding { target: viz; property: "active"; value: nowView.visible && nowView.tab === 0 && prefs.showSpectrum }
            }

            // configuración (se muestra encima de todo lo demás)
            SettingsView {
                id: settingsView
                objectName: "settingsView"
                anchors.fill: parent
                opacity: win.settingsOpen ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 160 } }
                onCloseRequested: win.settingsOpen = false
                onAddFolderRequested: win.openFolderDialog()
            }
        }

        StatusBar {
            z: 10
            Layout.fillWidth: true
            Layout.preferredHeight: 28
        }
    }

    Toast {
        id: toast
        y: parent.height - 28 - 64
    }

    Component {
        id: songsComp
        SongsView {
            onAddFolderRequested: win.openFolderDialog()
            onAddToPlaylistRequested: function (trackId) { playlistPicker.openFor(trackId) }
            onRenamePlaylistRequested: function (id, name) { playlistDialog.openRename(id, name) }
        }
    }
    Component { id: albumsComp; AlbumsView {} }
    Component {
        id: artistsComp
        CollectionList {
            title: Tr.t("nav.artists")
            listModel: library.artistModel
            nameField: "artist"
            iconName: "artist"
            emptyText: Tr.t("artists.empty")
            displayName: function (v) { return Tr.artist(v) }
            describe: function (m) { return Tr.p("count.albums", m.albums) + "  ·  " + Tr.p("count.songs", m.n) }
            onOpened: function (name) { library.openArtist(name) }
        }
    }
    Component {
        id: genresComp
        CollectionList {
            title: Tr.t("nav.genres")
            listModel: library.genreModel
            nameField: "genre"
            iconName: "genre"
            emptyText: Tr.t("genres.empty")
            describe: function (m) { return Tr.p("count.artists", m.artists) + "  ·  " + Tr.p("count.songs", m.n) }
            onOpened: function (name) { library.openGenre(name) }
        }
    }

    Component {
        id: playlistsComp
        CollectionList {
            title: Tr.t("nav.playlists")
            listModel: library.playlistModel
            nameField: "name"
            iconName: "queue"
            emptyText: Tr.t("pl.empty")
            actionText: Tr.t("pl.new")
            describe: function (m) { return Tr.p("count.songs", m.n) }
            onOpened: function (name, m) { library.openPlaylist(m.id) }
            onActionTriggered: playlistDialog.openFor(0)
        }
    }

}
