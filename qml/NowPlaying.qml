import QtQuick
import QtQuick.Layouts

Item {
    id: root
    property int tab: 0   // 0 espectro, 1 ecualizador, 2 cola

    readonly property var t: player.currentTrack
    readonly property bool hasTrack: t.title !== undefined
    readonly property color accent: (prefs.coverAccent && player.hasCoverAccent) ? player.accent : Theme.accent

    signal closeRequested()
    signal addToPlaylistRequested(int trackId)

    // --- fondo: portada difuminada (reescalada desde una miniatura) ------------------
    Rectangle { anchors.fill: parent; color: Theme.npBg }

    Image {
        anchors.fill: parent
        source: root.t.art || ""
        sourceSize: Qt.size(24, 24)
        fillMode: Image.PreserveAspectCrop
        smooth: true
        opacity: Theme.npCover
        visible: status === Image.Ready
    }

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: Qt.rgba(Theme.npBg.r, Theme.npBg.g, Theme.npBg.b, 0.30) }
            GradientStop { position: 0.65; color: Qt.rgba(Theme.npBg.r, Theme.npBg.g, Theme.npBg.b, 0.82) }
            GradientStop { position: 1.0; color: Qt.rgba(Theme.npBg.r, Theme.npBg.g, Theme.npBg.b, 0.96) }
        }
    }

    // --- contenido ------------------------------------------------------------------------
    RowLayout {
        anchors.fill: parent
        anchors.margins: 40
        anchors.topMargin: 28
        spacing: 52

        // portada grande
        Item {
            Layout.fillHeight: true
            Layout.preferredWidth: Math.max(240, Math.min(parent.height, parent.width * 0.40))
            Layout.maximumWidth: parent.width * 0.46

            Rectangle {
                anchors.centerIn: coverBox
                width: coverBox.width + 36
                height: coverBox.height + 36
                radius: 24
                color: Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.10)
            }
            Cover {
                id: coverBox
                anchors.centerIn: parent
                width: Math.min(parent.width, parent.height)
                height: width
                source: root.t.art || ""
                iconSize: width * 0.3
            }
        }

        // información y controles
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            RowLayout {
                Layout.fillWidth: true

                Text {
                    text: Tr.t("np.title").toUpperCase()
                    color: root.accent
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                    font.letterSpacing: 1.6
                }
                Item { Layout.fillWidth: true }
                IconButton {
                    icon: "chevron-down"
                    tip: Tr.t("np.back")
                    onClicked: root.closeRequested()
                }
            }

            Item { Layout.preferredHeight: 10 }

            Text {
                Layout.fillWidth: true
                text: root.hasTrack ? root.t.title : Tr.t("np.nothing")
                color: Theme.text
                font.pixelSize: 34
                font.weight: Font.Bold
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
            Item { Layout.preferredHeight: 4 }
            Text {
                Layout.fillWidth: true
                visible: root.hasTrack
                text: Tr.artist(root.t.artist || "")
                color: root.accent
                font.pixelSize: 21
                font.weight: Font.DemiBold
                elide: Text.ElideRight
            }
            Item { Layout.preferredHeight: 2 }
            Text {
                Layout.fillWidth: true
                visible: root.hasTrack
                text: (root.t.album || "") + (root.t.year > 0 ? "  ·  " + root.t.year : "")
                color: Theme.textDim
                font.pixelSize: 15
                elide: Text.ElideRight
            }

            Item { Layout.preferredHeight: 10 }

            RowLayout {
                visible: root.hasTrack
                spacing: 10

                IconButton {
                    icon: root.t.favorite ? "heart" : "heart-outline"
                    iconSize: 22
                    active: root.t.favorite === true
                    activeColor: root.accent
                    tip: Tr.t("tb.favorite")
                    onClicked: library.toggleCurrentFavorite()
                }

                IconButton {
                    icon: "add"
                    iconSize: 22
                    tip: Tr.t("menu.add_playlist")
                    onClicked: root.addToPlaylistRequested(root.t.id)
                }

                Rectangle {
                    implicitWidth: infoText.implicitWidth + 18
                    implicitHeight: 24
                    radius: 12
                    color: "transparent"
                    border.color: Theme.border
                    Text {
                        id: infoText
                        anchors.centerIn: parent
                        text: player.currentInfo
                        color: Theme.textDim
                        font.pixelSize: 11
                        font.weight: Font.DemiBold
                    }
                }
            }

            Item { Layout.preferredHeight: 16 }

            // pestañas
            Row {
                spacing: 8
                Repeater {
                    model: [Tr.t("np.tab.spectrum"), Tr.t("np.tab.eq"), Tr.t("np.tab.queue")]
                    delegate: PillButton {
                        required property string modelData
                        required property int index
                        text: modelData
                        selected: root.tab === index
                        tint: root.accent
                        onClicked: root.tab = index
                    }
                }
            }

            Item { Layout.preferredHeight: 12 }

            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 150
                currentIndex: root.tab

                Item {
                    Spectrum {
                        anchors.fill: parent
                        visible: prefs.showSpectrum
                        color: root.accent
                    }
                    Text {
                        anchors.centerIn: parent
                        visible: !prefs.showSpectrum
                        text: Tr.t("np.spectrum_off")
                        color: Theme.textDim
                        font.pixelSize: 14
                    }
                }
                EqPanel { accent: root.accent }
                QueuePanel { accent: root.accent }
            }

            Item { Layout.preferredHeight: 14 }

            // barra de progreso
            HSlider {
                Layout.fillWidth: true
                height: 22
                color: root.accent
                trackHeight: 6
                from: 0
                to: Math.max(1, player.duration)
                value: player.position
                onCommitted: function (v) { player.seek(v) }
            }
            RowLayout {
                Layout.fillWidth: true
                Text {
                    text: Theme.fmtTime(player.position)
                    color: Theme.textDim
                    font.pixelSize: 12
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: Theme.fmtTime(player.duration)
                    color: Theme.textDim
                    font.pixelSize: 12
                }
            }

            Item { Layout.preferredHeight: 6 }

            // controles
            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Item { Layout.fillWidth: true }

                IconButton {
                    icon: "shuffle"
                    iconSize: 22
                    active: player.shuffle
                    activeColor: root.accent
                    tip: Tr.t("tb.shuffle")
                    onClicked: player.shuffle = !player.shuffle
                }
                IconButton {
                    icon: "prev"
                    iconSize: 30
                    color: Theme.text
                    tip: Tr.t("tb.prev")
                    onClicked: player.previous()
                }
                Rectangle {
                    Layout.preferredWidth: 68
                    Layout.preferredHeight: 68
                    radius: 34
                    color: playMouse.containsMouse ? Qt.lighter(root.accent, 1.12) : root.accent
                    scale: playMouse.pressed ? 0.95 : 1
                    Behavior on scale { NumberAnimation { duration: 70 } }

                    Icon {
                        anchors.centerIn: parent
                        name: player.playing ? "pause" : "play"
                        size: 34
                        color: Theme.readableOn(root.accent)
                    }
                    MouseArea {
                        id: playMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: player.togglePlay()
                    }
                }
                IconButton {
                    icon: "next"
                    iconSize: 30
                    color: Theme.text
                    tip: Tr.t("tb.next")
                    onClicked: player.next()
                }
                IconButton {
                    icon: player.repeat === 2 ? "repeat-one" : "repeat"
                    iconSize: 22
                    active: player.repeat !== 0
                    activeColor: root.accent
                    tip: Tr.t("tb.repeat")
                    onClicked: player.cycleRepeat()
                }

                Item { Layout.fillWidth: true }
            }
        }
    }
}
