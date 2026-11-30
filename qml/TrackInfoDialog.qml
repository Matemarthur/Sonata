import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Ventana "Obtener información": edita las etiquetas de UNA canción y las guarda en el archivo.
Popup {
    id: root
    modal: true
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: 520
    padding: 24
    closePolicy: Popup.CloseOnEscape

    property int row: -1          // fila de la tabla que se está editando
    property string error: ""

    function openFor(index) {
        var info = library.trackInfo(index)
        if (info.id === undefined)
            return
        row = index
        error = ""
        titleField.text = info.title
        artistField.text = info.artist
        albumArtistField.text = info.albumartist
        albumField.text = info.album
        genreField.text = info.genre
        yearField.text = info.year > 0 ? String(info.year) : ""
        trackField.text = info.track_no > 0 ? String(info.track_no) : ""
        open()
    }

    function save() {
        var err = library.saveTrackInfo(row, {
            title: titleField.text,
            artist: artistField.text,
            albumartist: albumArtistField.text,
            album: albumField.text,
            genre: genreField.text,
            year: yearField.text,
            track_no: trackField.text
        })
        if (err === "")
            close()
        else
            error = err
    }

    onOpened: titleField.focusInput()

    background: Rectangle {
        radius: 14
        color: Theme.dialog
        border.color: Theme.border
    }

    Overlay.modal: Rectangle { color: Theme.scrim }

    contentItem: ColumnLayout {
        spacing: 12

        Text {
            text: Tr.t("info.title")
            color: Theme.text
            font.pixelSize: 19
            font.weight: Font.Bold
        }
        Text {
            Layout.fillWidth: true
            text: Tr.t("info.warning")
            color: Theme.textDim
            font.pixelSize: 13
            wrapMode: Text.WordWrap
        }

        Text { text: Tr.t("field.title"); color: Theme.textDim; font.pixelSize: 12; Layout.topMargin: 4 }
        Field { id: titleField; Layout.fillWidth: true; radius: 8; onAccepted: root.save() }

        Text { text: Tr.t("field.artist"); color: Theme.textDim; font.pixelSize: 12 }
        Field { id: artistField; Layout.fillWidth: true; radius: 8; onAccepted: root.save() }

        Text { text: Tr.t("field.albumartist"); color: Theme.textDim; font.pixelSize: 12 }
        Field { id: albumArtistField; Layout.fillWidth: true; radius: 8; onAccepted: root.save() }

        Text { text: Tr.t("field.album"); color: Theme.textDim; font.pixelSize: 12 }
        Field { id: albumField; Layout.fillWidth: true; radius: 8; onAccepted: root.save() }

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                Text { text: Tr.t("field.genre"); color: Theme.textDim; font.pixelSize: 12 }
                Field { id: genreField; Layout.fillWidth: true; radius: 8; onAccepted: root.save() }
            }
            ColumnLayout {
                Layout.preferredWidth: 90
                spacing: 4
                Text { text: Tr.t("field.year"); color: Theme.textDim; font.pixelSize: 12 }
                Field {
                    id: yearField
                    Layout.fillWidth: true
                    radius: 8
                    validator: IntValidator { bottom: 0; top: 9999 }
                    onAccepted: root.save()
                }
            }
            ColumnLayout {
                Layout.preferredWidth: 90
                spacing: 4
                Text { text: Tr.t("field.track_no"); color: Theme.textDim; font.pixelSize: 12 }
                Field {
                    id: trackField
                    Layout.fillWidth: true
                    radius: 8
                    validator: IntValidator { bottom: 0; top: 999 }
                    onAccepted: root.save()
                }
            }
        }

        Text {
            Layout.fillWidth: true
            visible: root.error !== ""
            text: root.error
            color: Theme.accent
            font.pixelSize: 13
            wrapMode: Text.WordWrap
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 10
            spacing: 10

            Item { Layout.fillWidth: true }
            PillButton { text: Tr.t("common.cancel"); onClicked: root.close() }
            PillButton { text: Tr.t("info.save"); accent: true; onClicked: root.save() }
        }
    }
}
