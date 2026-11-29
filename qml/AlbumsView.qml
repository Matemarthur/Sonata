import QtQuick
import QtQuick.Controls

Item {
    id: root
    readonly property int pad: 22

    GridView {
        id: grid
        anchors.fill: parent
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        leftMargin: root.pad
        rightMargin: root.pad
        ScrollBar.vertical: ThinScrollBar {}

        readonly property int cols: Math.max(2, Math.floor((width - 2 * root.pad) / 190))
        cellWidth: (width - 2 * root.pad) / cols
        cellHeight: cellWidth + 62
        model: library.albumModel

        header: Item {
            width: grid.width - 2 * root.pad
            height: 96

            Column {
                x: 6
                anchors.verticalCenter: parent.verticalCenter
                spacing: 4
                Text {
                    text: Tr.t("nav.albums")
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
        }

        delegate: Item {
            id: card
            required property var model
            required property int index
            width: grid.cellWidth
            height: grid.cellHeight

            readonly property bool hot: cardMouse.containsMouse || playMouse.containsMouse

            Item {
                anchors.fill: parent
                anchors.margins: 8

                Cover {
                    id: cv
                    width: parent.width
                    height: width
                    source: card.model.art || ""
                }

                Rectangle {
                    anchors.fill: cv
                    color: "#000000"
                    opacity: card.hot ? 0.38 : 0
                    Behavior on opacity { NumberAnimation { duration: 120 } }
                }

                Rectangle {
                    id: playBtn
                    width: 46
                    height: 46
                    radius: 23
                    x: cv.width - width - 12
                    y: cv.height - height - 12
                    color: playMouse.containsMouse ? Qt.lighter(Theme.accent, 1.12) : Theme.accent
                    opacity: card.hot ? 1 : 0
                    scale: card.hot ? 1 : 0.8
                    Behavior on opacity { NumberAnimation { duration: 120 } }
                    Behavior on scale { NumberAnimation { duration: 120 } }

                    Icon {
                        anchors.centerIn: parent
                        name: "play"
                        size: 24
                        color: Theme.accentText
                    }
                }

                Text {
                    anchors.top: cv.bottom
                    anchors.topMargin: 10
                    width: parent.width
                    text: card.model.album
                    color: Theme.text
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }
                Text {
                    anchors.top: cv.bottom
                    anchors.topMargin: 29
                    width: parent.width
                    text: Tr.artist(card.model.artist) + (card.model.year > 0 ? "  ·  " + card.model.year : "")
                    color: Theme.textDim
                    font.pixelSize: 12
                    elide: Text.ElideRight
                }

                MouseArea {
                    id: cardMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: library.openAlbum(card.model.album, card.model.artist)
                }
                MouseArea {
                    id: playMouse
                    x: playBtn.x
                    y: playBtn.y
                    width: playBtn.width
                    height: playBtn.height
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    enabled: card.hot
                    onClicked: library.playAlbum(card.model.album, card.model.artist, false)
                }
            }
        }
    }

    Column {
        anchors.centerIn: parent
        spacing: 12
        visible: grid.count === 0 && !library.scanning

        Icon { anchors.horizontalCenter: parent.horizontalCenter; name: "album"; size: 52; color: Theme.textFaint }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: library.search !== "" ? Tr.t("songs.no_results", library.search) : Tr.t("albums.empty")
            color: Theme.text
            font.pixelSize: 17
            font.weight: Font.DemiBold
        }
    }
}
