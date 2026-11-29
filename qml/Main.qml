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
           ? player.currentTrack.title + " — " + player.currentTrack.artist
           : "Sonata"
    color: Theme.bg

    property bool nowPlaying: false

    function openFolderDialog() { folderDialog.open() }

    Component.onCompleted: {
        if (player.engineError !== "")
            console.warn(player.engineError)
    }

    FolderDialog {
        id: folderDialog
        title: "Elige la carpeta de tu música"
        onAccepted: library.addFolder(selectedFolder.toString())
    }

    SmartDialog { id: smartDialog; objectName: "smartDialog" }

    Connections {
        target: library
        function onToast(text) { toast.show(text) }
    }
    Connections {
        target: player
        function onMessage(text) { toast.show(text) }
    }

    // atajos de teclado
    Shortcut {
        sequence: "Space"
        enabled: !topBar.searchFocused && !smartDialog.visible
        onActivated: player.togglePlay()
    }
    Shortcut { sequence: "Ctrl+F"; onActivated: topBar.focusSearch() }
    Shortcut { sequence: "Ctrl+Right"; onActivated: player.next() }
    Shortcut { sequence: "Ctrl+Left"; onActivated: player.previous() }
    Shortcut { sequence: "Ctrl+Up"; onActivated: player.volume = Math.min(100, player.volume + 5) }
    Shortcut { sequence: "Ctrl+Down"; onActivated: player.volume = Math.max(0, player.volume - 5) }
    Shortcut { sequence: "Ctrl+L"; onActivated: win.nowPlaying = !win.nowPlaying }
    Shortcut {
        sequence: "Escape"
        enabled: win.nowPlaying
        onActivated: win.nowPlaying = false
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        TopBar {
            id: topBar
            Layout.fillWidth: true
            Layout.preferredHeight: 76
            nowPlayingOpen: win.nowPlaying
            onToggleNowPlaying: win.nowPlaying = !win.nowPlaying
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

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
                Behavior on y { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }

                // la animación del espectro solo corre cuando se ve
                Binding { target: viz; property: "active"; value: nowView.visible && nowView.tab === 0 }
            }
        }

        StatusBar {
            Layout.fillWidth: true
            Layout.preferredHeight: 28
        }
    }

    Toast {
        id: toast
        y: parent.height - 28 - 64
    }

    Component { id: songsComp; SongsView { onAddFolderRequested: win.openFolderDialog() } }
    Component { id: albumsComp; AlbumsView {} }
    Component {
        id: artistsComp
        CollectionList {
            title: "Artistas"
            listModel: library.artistModel
            nameField: "artist"
            iconName: "artist"
            emptyText: "No hay artistas todavía"
            describe: function (m) { return m.albums + (m.albums === 1 ? " álbum" : " álbumes") + "  ·  " + m.n + (m.n === 1 ? " canción" : " canciones") }
            onOpened: function (name) { library.openArtist(name) }
        }
    }
    Component {
        id: genresComp
        CollectionList {
            title: "Géneros"
            listModel: library.genreModel
            nameField: "genre"
            iconName: "genre"
            emptyText: "No hay géneros todavía"
            describe: function (m) { return m.artists + (m.artists === 1 ? " artista" : " artistas") + "  ·  " + m.n + (m.n === 1 ? " canción" : " canciones") }
            onOpened: function (name) { library.openGenre(name) }
        }
    }
}
