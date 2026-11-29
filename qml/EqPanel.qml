import QtQuick
import QtQuick.Layouts

Item {
    id: root
    property color accent: Theme.accent

    readonly property var freqLabels: ["31", "62", "125", "250", "500", "1k", "2k", "4k", "8k", "16k"]

    function fmtGain(v) {
        return (v > 0 ? "+" : "") + (Math.abs(v - Math.round(v)) < 0.01 ? Math.round(v) : v.toFixed(1))
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        // --- cabecera: interruptor, preajustes, restablecer -----------------------------
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Rectangle {
                id: sw
                width: 42
                height: 24
                radius: 12
                color: player.eqEnabled ? root.accent : Theme.switchOff
                Behavior on color { ColorAnimation { duration: 120 } }

                Rectangle {
                    x: player.eqEnabled ? parent.width - width - 3 : 3
                    anchors.verticalCenter: parent.verticalCenter
                    width: 18
                    height: 18
                    radius: 9
                    color: "#ffffff"
                    Behavior on x { NumberAnimation { duration: 120 } }
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: player.eqEnabled = !player.eqEnabled
                }
            }

            Text {
                text: player.eqEnabled ? Tr.t("eq.on") : Tr.t("eq.off")
                color: player.eqEnabled ? Theme.text : Theme.textDim
                font.pixelSize: 13
                font.weight: Font.DemiBold
            }

            Item { Layout.fillWidth: true }

            Dropdown {
                Layout.preferredWidth: 190
                property var ids: player.eqPresets.concat(["custom"])
                options: ids.map(function (id) { return { label: Tr.t("eq.preset." + id), id: id } })
                currentIndex: Math.max(0, ids.indexOf(player.eqPreset))
                onActivated: function (i) {
                    if (i < player.eqPresets.length)
                        player.applyPreset(player.eqPresets[i])
                }
            }

            PillButton { text: Tr.t("eq.reset"); onClicked: player.resetEq() }
        }

        // --- sliders ---------------------------------------------------------------------
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0
            opacity: player.eqEnabled ? 1.0 : 0.55
            Behavior on opacity { NumberAnimation { duration: 150 } }

            // escala en dB
            Item {
                Layout.preferredWidth: 34
                Layout.fillHeight: true
                Layout.topMargin: 22
                Layout.bottomMargin: 22

                Repeater {
                    model: [12, 6, 0, -6, -12]
                    delegate: Text {
                        required property int modelData
                        width: 30
                        horizontalAlignment: Text.AlignRight
                        y: parent.height * (1 - (modelData + 12) / 24) - height / 2
                        text: (modelData > 0 ? "+" : "") + modelData
                        color: Theme.textFaint
                        font.pixelSize: 10
                    }
                }
            }

            // preamp
            ColumnLayout {
                Layout.preferredWidth: 58
                Layout.fillHeight: true
                spacing: 4

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: root.fmtGain(player.eqPreamp)
                    color: Theme.text
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                }
                VSlider {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.fillHeight: true
                    Layout.preferredWidth: 36
                    color: Theme.text
                    value: player.eqPreamp
                    onMoved: function (v) { player.setEqPreamp(v) }
                    onReset: player.setEqPreamp(0)
                }
                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: Tr.t("eq.pre")
                    color: Theme.textDim
                    font.pixelSize: 11
                }
            }

            Rectangle {
                Layout.preferredWidth: 1
                Layout.fillHeight: true
                Layout.topMargin: 22
                Layout.bottomMargin: 22
                Layout.leftMargin: 6
                Layout.rightMargin: 10
                color: Theme.border
            }

            Repeater {
                model: 10
                delegate: ColumnLayout {
                    id: band
                    required property int index
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.maximumWidth: 80
                    spacing: 4

                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: root.fmtGain(player.eqBands[band.index])
                        color: Math.abs(player.eqBands[band.index]) > 0.05 ? root.accent : Theme.textDim
                        font.pixelSize: 11
                        font.weight: Font.DemiBold
                    }
                    VSlider {
                        Layout.alignment: Qt.AlignHCenter
                        Layout.fillHeight: true
                        Layout.preferredWidth: 36
                        color: root.accent
                        value: player.eqBands[band.index]
                        onMoved: function (v) { player.setEqBand(band.index, v) }
                        onReset: player.setEqBand(band.index, 0)
                    }
                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: root.freqLabels[band.index]
                        color: Theme.textDim
                        font.pixelSize: 11
                    }
                }
            }
        }

        // --- ReplayGain -------------------------------------------------------------------------
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Text {
                text: Tr.t("eq.replaygain")
                color: Theme.textDim
                font.pixelSize: 12
            }
            Item { Layout.fillWidth: true }
            PillButton { text: Tr.t("replay.no"); tint: root.accent; selected: player.replayGain === "no"; onClicked: player.replayGain = "no" }
            PillButton { text: Tr.t("replay.track"); tint: root.accent; selected: player.replayGain === "track"; onClicked: player.replayGain = "track" }
            PillButton { text: Tr.t("replay.album"); tint: root.accent; selected: player.replayGain === "album"; onClicked: player.replayGain = "album" }
        }
    }
}
