import QtQuick

Rectangle {
    id: root
    property alias text: input.text
    property string placeholder: ""
    property string icon: ""
    property alias validator: input.validator
    property alias inputMethodHints: input.inputMethodHints
    readonly property bool focused: input.activeFocus
    property bool clearable: false

    signal accepted()
    signal textEdited()

    function focusInput() { input.forceActiveFocus() }
    function releaseFocus() { input.focus = false }
    function clear() { input.text = ""; root.textEdited() }

    implicitHeight: 34
    implicitWidth: 180
    radius: height / 2
    color: Theme.surface
    border.width: 1
    border.color: input.activeFocus ? Theme.accent : Theme.border

    Icon {
        id: lead
        visible: root.icon !== ""
        anchors.left: parent.left
        anchors.leftMargin: 12
        anchors.verticalCenter: parent.verticalCenter
        name: root.icon
        size: 16
        color: input.activeFocus ? Theme.accent : Theme.textFaint
    }

    TextInput {
        id: input
        anchors.left: lead.visible ? lead.right : parent.left
        anchors.leftMargin: lead.visible ? 8 : 14
        anchors.right: clearBtn.visible ? clearBtn.left : parent.right
        anchors.rightMargin: 10
        anchors.verticalCenter: parent.verticalCenter
        color: Theme.text
        selectionColor: Theme.accent
        selectedTextColor: Theme.accentText
        font.pixelSize: 13
        clip: true
        selectByMouse: true
        onAccepted: root.accepted()
        onTextEdited: root.textEdited()

        Text {
            visible: input.text === "" && !input.activeFocus
            anchors.verticalCenter: parent.verticalCenter
            text: root.placeholder
            color: Theme.textFaint
            font.pixelSize: 13
        }
    }

    HoverHandler {
        cursorShape: Qt.IBeamCursor
    }

    Item {
        id: clearBtn
        visible: root.clearable && input.text !== ""
        anchors.right: parent.right
        anchors.rightMargin: 8
        anchors.verticalCenter: parent.verticalCenter
        width: 20
        height: 20

        Icon { anchors.centerIn: parent; name: "close"; size: 14; color: Theme.textDim }
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: { root.clear(); input.forceActiveFocus() }
        }
    }
}
