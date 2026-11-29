pragma Singleton
import QtQuick

QtObject {
    readonly property color bg: "#0d0e11"
    readonly property color panel: "#14161a"
    readonly property color sidebar: "#101216"
    readonly property color surface: "#1a1d22"
    readonly property color surfaceHi: "#252932"
    readonly property color border: "#262a32"
    readonly property color text: "#eceef3"
    readonly property color textDim: "#9097a3"
    readonly property color textFaint: "#5d6470"
    readonly property color accent: "#ff8f3f"
    readonly property color accentDim: Qt.rgba(1, 0.56, 0.25, 0.16)
    readonly property color accentText: "#15110d"
    readonly property color rowAlt: "#111317"
    readonly property color rowHover: "#1c1f26"
    readonly property color rowSelected: Qt.rgba(1, 0.56, 0.25, 0.20)

    function fmtTime(seconds) {
        var s = Math.max(0, Math.floor(seconds || 0))
        var h = Math.floor(s / 3600)
        var m = Math.floor((s % 3600) / 60)
        var sec = s % 60
        var ss = (sec < 10 ? "0" : "") + sec
        if (h > 0)
            return h + ":" + (m < 10 ? "0" : "") + m + ":" + ss
        return m + ":" + ss
    }
}
