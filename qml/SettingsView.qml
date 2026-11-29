import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    color: Theme.bg

    property string pendingRemove: ""
    readonly property var languageIds: ["auto", "es", "en"]
    readonly property var themeIds: ["system", "dark", "midnight", "light"]

    signal closeRequested()
    signal addFolderRequested()

    // evita que los clics lleguen a la biblioteca que queda detrás
    MouseArea { anchors.fill: parent; hoverEnabled: true }

    Flickable {
        id: flick
        objectName: "settingsFlick"
        anchors.fill: parent
        contentWidth: width
        contentHeight: col.implicitHeight + 90
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ThinScrollBar {}

        ColumnLayout {
            id: col
            width: Math.min(flick.width - 64, 780)
            x: (flick.width - width) / 2
            y: 26
            spacing: 0

            // ---------------------------------------------------------------- encabezado
            RowLayout {
                Layout.fillWidth: true
                spacing: 6

                IconButton {
                    icon: "chevron-left"
                    iconSize: 22
                    tip: Tr.t("set.back")
                    onClicked: root.closeRequested()
                }
                Text {
                    text: Tr.t("set.title")
                    color: Theme.text
                    font.pixelSize: 28
                    font.weight: Font.Bold
                }
            }

            // ---------------------------------------------------------------- apariencia
            SectionTitle { text: Tr.t("set.appearance").toUpperCase() }
            Card {
                SettingRow {
                    stacked: true
                    title: Tr.t("set.theme")
                    description: Tr.t("set.theme_desc")

                    Row {
                        spacing: 14
                        Repeater {
                            model: root.themeIds
                            delegate: ThemeCard {
                                required property string modelData
                                themeId: modelData
                                label: Tr.t("theme." + modelData)
                                selected: prefs.theme === modelData
                                onClicked: prefs.theme = modelData
                            }
                        }
                    }
                }
                SettingRow {
                    title: Tr.t("set.accent")
                    description: Tr.t("set.accent_desc")

                    Row {
                        spacing: 6
                        Repeater {
                            model: Theme.accentIds
                            delegate: Rectangle {
                                id: swatch
                                required property string modelData
                                readonly property bool on: prefs.accent === modelData
                                width: 36
                                height: 36
                                radius: 18
                                color: "transparent"
                                border.width: 2
                                border.color: on ? Theme.text : "transparent"

                                Rectangle {
                                    anchors.centerIn: parent
                                    width: 26
                                    height: 26
                                    radius: 13
                                    color: Theme.accentFor(swatch.modelData, Theme.isLight)
                                    scale: swatchMouse.containsMouse ? 1.1 : 1
                                    Behavior on scale { NumberAnimation { duration: 90 } }

                                    Icon {
                                        anchors.centerIn: parent
                                        visible: swatch.on
                                        name: "check"
                                        size: 16
                                        color: Theme.readableOn(parent.color)
                                    }
                                }
                                MouseArea {
                                    id: swatchMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: prefs.accent = swatch.modelData
                                }
                                ToolTip.visible: swatchMouse.containsMouse
                                ToolTip.text: Tr.t("accent." + swatch.modelData)
                                ToolTip.delay: 500
                            }
                        }
                    }
                }
                SettingRow {
                    last: true
                    title: Tr.t("set.cover_accent")
                    description: Tr.t("set.cover_accent_desc")

                    Toggle {
                        checked: prefs.coverAccent
                        onToggled: function (v) { prefs.coverAccent = v }
                    }
                }
            }

            // ---------------------------------------------------------------- idioma
            SectionTitle { text: Tr.t("set.language").toUpperCase() }
            Card {
                SettingRow {
                    last: true
                    title: Tr.t("set.language")
                    description: Tr.t("set.language_desc")

                    Dropdown {
                        width: 240
                        options: [{ label: Tr.t("lang.auto") }, { label: "Español" }, { label: "English" }]
                        currentIndex: Math.max(0, root.languageIds.indexOf(i18n.language))
                        onActivated: function (i) { i18n.language = root.languageIds[i] }
                    }
                }
            }

            // ---------------------------------------------------------------- biblioteca
            SectionTitle { text: Tr.t("set.library").toUpperCase() }
            Card {
                SettingRow {
                    stacked: true
                    title: Tr.t("set.folders")
                    description: Tr.t("set.folders_desc")

                    Column {
                        width: parent.width
                        spacing: 6

                        Repeater {
                            model: library.foldersInfo
                            delegate: Rectangle {
                                id: folderRow
                                required property var modelData
                                width: parent.width
                                height: 50
                                radius: 8
                                color: Theme.surface
                                border.color: Theme.border

                                Icon {
                                    id: folderIcon
                                    anchors.left: parent.left
                                    anchors.leftMargin: 14
                                    anchors.verticalCenter: parent.verticalCenter
                                    name: "folder"
                                    size: 20
                                    color: folderRow.modelData.available ? Theme.textDim : Theme.accent
                                }
                                Column {
                                    anchors.left: folderIcon.right
                                    anchors.leftMargin: 12
                                    anchors.right: removeBtn.left
                                    anchors.rightMargin: 8
                                    anchors.verticalCenter: parent.verticalCenter
                                    spacing: 1

                                    Text {
                                        width: parent.width
                                        text: folderRow.modelData.path
                                        color: Theme.text
                                        font.pixelSize: 13
                                        elide: Text.ElideMiddle
                                    }
                                    Text {
                                        width: parent.width
                                        text: folderRow.modelData.available
                                              ? Tr.p("count.songs", folderRow.modelData.count)
                                              : Tr.t("set.folder_unavailable") + "  ·  " + Tr.p("count.songs", folderRow.modelData.count)
                                        color: folderRow.modelData.available ? Theme.textDim : Theme.accent
                                        font.pixelSize: 11
                                    }
                                }
                                IconButton {
                                    id: removeBtn
                                    anchors.right: parent.right
                                    anchors.rightMargin: 8
                                    anchors.verticalCenter: parent.verticalCenter
                                    icon: "trash"
                                    iconSize: 17
                                    tip: Tr.t("set.folder_remove")
                                    onClicked: {
                                        root.pendingRemove = folderRow.modelData.path
                                        confirm.open()
                                    }
                                }
                            }
                        }

                        Text {
                            visible: library.foldersInfo.length === 0
                            text: Tr.t("set.folders_empty")
                            color: Theme.textFaint
                            font.pixelSize: 13
                            topPadding: 4
                            bottomPadding: 4
                        }

                        Row {
                            spacing: 10
                            topPadding: 6

                            PillButton {
                                text: Tr.t("set.folder_add")
                                icon: "folder"
                                accent: true
                                onClicked: root.addFolderRequested()
                            }
                            PillButton {
                                text: library.scanning ? Tr.t("nav.scanning", Math.round(library.scanProgress * 100)) : Tr.t("set.rescan")
                                icon: "refresh"
                                onClicked: library.rescan()
                            }
                        }
                    }
                }
                SettingRow {
                    last: true
                    title: Tr.t("set.scan_on_start")
                    description: Tr.t("set.scan_on_start_desc")

                    Toggle {
                        checked: prefs.scanOnStart
                        onToggled: function (v) { prefs.scanOnStart = v }
                    }
                }
            }

            // ---------------------------------------------------------------- audio
            SectionTitle { text: Tr.t("set.audio").toUpperCase() }
            Card {
                SettingRow {
                    title: Tr.t("set.replaygain")
                    description: Tr.t("set.replaygain_desc")

                    Row {
                        spacing: 8
                        PillButton { text: Tr.t("replay.no"); selected: player.replayGain === "no"; onClicked: player.replayGain = "no" }
                        PillButton { text: Tr.t("replay.track"); selected: player.replayGain === "track"; onClicked: player.replayGain = "track" }
                        PillButton { text: Tr.t("replay.album"); selected: player.replayGain === "album"; onClicked: player.replayGain = "album" }
                    }
                }
                SettingRow {
                    last: true
                    title: Tr.t("set.spectrum")
                    description: Tr.t("set.spectrum_desc")

                    Toggle {
                        checked: prefs.showSpectrum
                        onToggled: function (v) { prefs.showSpectrum = v }
                    }
                }
            }

            // ---------------------------------------------------------------- acerca de
            SectionTitle { text: Tr.t("set.about").toUpperCase() }
            Card {
                SettingRow {
                    title: "Sonata"
                    description: Tr.t("set.version") + " " + prefs.version

                    Icon { name: "note"; size: 22; color: Theme.accent }
                }
                SettingRow {
                    last: true
                    title: Tr.t("set.data_folder")
                    description: prefs.dataPath

                    PillButton { text: Tr.t("set.open"); onClicked: prefs.openDataFolder() }
                }
            }
        }
    }

    ConfirmDialog {
        id: confirm
        title: Tr.t("set.remove_title")
        text: Tr.t("set.remove_text")
        confirmText: Tr.t("set.remove_confirm")
        onConfirmed: library.removeFolder(root.pendingRemove)
    }
}
