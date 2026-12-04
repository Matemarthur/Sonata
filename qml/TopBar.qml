import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    property bool nowPlayingOpen: false
    property bool settingsOpen: false
    readonly property bool searchFocused: search.focused
    readonly property var t: player.currentTrack
    readonly property bool hasTrack: t.title !== undefined

    signal toggleNowPlaying()
    signal toggleSettings()

    function focusSearch() { search.focusInput() }
    function clearSearchFocus(scenePos) {
        var p = search.mapFromItem(null, scenePos.x, scenePos.y)
        if (!search.contains(p)) search.releaseFocus()
    }

    implicitHeight: 76
    color: Theme.panel

    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 1
        color: Theme.border
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 18
        anchors.rightMargin: 18
        spacing: 6

        // --- transporte ---------------------------------------------------
        IconButton {
            icon: "prev"
            iconSize: 22
            color: Theme.text
            tip: Tr.t("tb.prev")
            onClicked: player.previous()
        }
        IconButton {
            icon: player.playing ? "pause" : "play"
            iconSize: 26
            implicitWidth: 46
            implicitHeight: 46
            circle: true
            color: Theme.accentText
            hoverColor: Theme.accentText
            background: Theme.accent
            backgroundHover: Qt.lighter(Theme.accent, 1.12)
            tip: player.playing ? Tr.t("tb.pause") : Tr.t("tb.play")
            onClicked: player.togglePlay()
        }
        IconButton {
            icon: "next"
            iconSize: 22
            color: Theme.text
            tip: Tr.t("tb.next")
            onClicked: player.next()
        }

        // --- volumen -------------------------------------------------------
        Item { Layout.preferredWidth: 10 }
        IconButton {
            icon: player.muted || player.volume === 0 ? "volume-off" : (player.volume < 40 ? "volume-low" : "volume")
            iconSize: 18
            tip: player.muted ? Tr.t("tb.unmute") : Tr.t("tb.mute")
            onClicked: player.toggleMute()
        }
        HSlider {
            Layout.preferredWidth: 96
            from: 0
            to: 100
            wheelStep: 4
            value: player.muted ? 0 : player.volume
            color: Theme.text
            onMoved: function (v) { player.volume = Math.round(v) }
        }

        Item { Layout.fillWidth: true }

        // --- pantalla central (LCD) -------------------------------------------
        Rectangle {
            id: lcd
            Layout.preferredWidth: Math.max(300, Math.min(580, root.width * 0.42))
            Layout.fillWidth: true
            Layout.minimumWidth: 200
            Layout.maximumWidth: 580
            Layout.preferredHeight: 56
            radius: 8
            color: Theme.inset
            border.color: Theme.border
            border.width: 1

            Item {
                anchors.fill: parent
                anchors.margins: 4
                visible: root.hasTrack

                Cover {
                    id: lcdCover
                    width: 48
                    height: 48
                    source: root.t.art || ""
                    iconSize: 20

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.toggleNowPlaying()
                    }
                }

                Column {
                    anchors.left: lcdCover.right
                    anchors.leftMargin: 12
                    anchors.right: favBtn.left
                    anchors.rightMargin: 6
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 1

                    Text {
                        width: parent.width
                        text: root.t.title || ""
                        color: Theme.text
                        font.pixelSize: 13
                        font.weight: Font.DemiBold
                        elide: Text.ElideRight
                    }
                    Text {
                        width: parent.width
                        text: Tr.artist(root.t.artist || "") + (root.t.album ? "  —  " + root.t.album : "")
                        color: Theme.textDim
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }
                    Row {
                        width: parent.width
                        spacing: 8
                        height: 14

                        Text {
                            width: 34
                            text: Theme.fmtTime(player.position)
                            color: Theme.textDim
                            font.pixelSize: 10
                            horizontalAlignment: Text.AlignRight
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        HSlider {
                            width: parent.width - 34 * 2 - 16
                            anchors.verticalCenter: parent.verticalCenter
                            height: 14
                            trackHeight: 3
                            from: 0
                            to: Math.max(1, player.duration)
                            value: player.position
                            onCommitted: function (v) { player.seek(v) }
                        }
                        Text {
                            width: 34
                            text: "-" + Theme.fmtTime(Math.max(0, player.duration - player.position))
                            color: Theme.textDim
                            font.pixelSize: 10
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }
                }

                IconButton {
                    id: favBtn
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    icon: root.t.favorite ? "heart" : "heart-outline"
                    iconSize: 16
                    implicitWidth: 30
                    implicitHeight: 30
                    active: root.t.favorite === true
                    tip: Tr.t("tb.favorite")
                    onClicked: library.toggleCurrentFavorite()
                }
            }

            Column {
                anchors.centerIn: parent
                visible: !root.hasTrack
                spacing: 2

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Sonata"
                    color: Theme.textDim
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: Tr.t("tb.lcd_empty")
                    color: Theme.textFaint
                    font.pixelSize: 11
                }
            }
        }

        Item { Layout.fillWidth: true }

        // --- modos y búsqueda ---------------------------------------------------
        IconButton {
            icon: "shuffle"
            iconSize: 19
            active: player.shuffle
            tip: player.shuffle ? Tr.t("tb.shuffle_on") : Tr.t("tb.shuffle")
            onClicked: player.shuffle = !player.shuffle
        }
        IconButton {
            icon: player.repeat === 2 ? "repeat-one" : "repeat"
            iconSize: 19
            active: player.repeat !== 0
            tip: player.repeat === 0 ? Tr.t("tb.repeat_off") : (player.repeat === 1 ? Tr.t("tb.repeat_all") : Tr.t("tb.repeat_one"))
            onClicked: player.cycleRepeat()
        }

        Item { Layout.preferredWidth: 6 }

        Field {
            id: search
            Layout.preferredWidth: 210
            Layout.fillWidth: true
            Layout.minimumWidth: 120
            Layout.maximumWidth: 210
            icon: "search"
            placeholder: Tr.t("tb.search")
            clearable: true
            onTextEdited: debounce.restart()

            Timer {
                id: debounce
                interval: 140
                onTriggered: library.search = search.text
            }
        }

        IconButton {
            icon: "equalizer"
            iconSize: 20
            active: root.nowPlayingOpen
            background: root.nowPlayingOpen ? Theme.accentDim : "transparent"
            tip: Tr.t("tb.now_playing")
            onClicked: root.toggleNowPlaying()
        }

        IconButton {
            icon: "settings"
            iconSize: 20
            active: root.settingsOpen
            background: root.settingsOpen ? Theme.accentDim : "transparent"
            tip: Tr.t("nav.settings")
            onClicked: root.toggleSettings()
        }
    }
}
