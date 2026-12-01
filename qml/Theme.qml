pragma Singleton
import QtQuick

QtObject {
    id: root

    // ------------------------------------------------------------------ paletas
    readonly property var palettes: ({
        dark: {
            bg: "#0d0e11", panel: "#14161a", sidebar: "#101216", surface: "#1a1d22", surfaceHi: "#252932",
            border: "#262a32", text: "#eceef3", textDim: "#9097a3", textFaint: "#5d6470",
            rowAlt: "#111317", rowHover: "#1c1f26", popup: "#1e2229", dialog: "#181b21", toast: "#262b34",
            track: "#2b3038", trackZero: "#4a515c", switchOff: "#2f343d", inset: "#0f1114",
            ph1: "#2c313c", ph2: "#171a20", phIcon: "#4b5260", scroll: "#4b5260", scrollHi: "#8a93a3",
            handle: "#f4f5f8", handleBorder: "#00000000",
            hover: Qt.rgba(1, 1, 1, 0.06), frame: Qt.rgba(1, 1, 1, 0.10), scrim: Qt.rgba(0, 0, 0, 0.55),
            npBg: "#0a0b0e", npCover: 0.60
        },
        midnight: {
            bg: "#000000", panel: "#07080a", sidebar: "#040506", surface: "#101216", surfaceHi: "#1b1e24",
            border: "#1c1f25", text: "#f1f3f7", textDim: "#8e95a1", textFaint: "#555c68",
            rowAlt: "#07080a", rowHover: "#12141a", popup: "#15171c", dialog: "#0d0f12", toast: "#1b1e24",
            track: "#23272e", trackZero: "#444a55", switchOff: "#272b33", inset: "#050607",
            ph1: "#20242c", ph2: "#0f1115", phIcon: "#434a56", scroll: "#3f4551", scrollHi: "#7d8594",
            handle: "#f4f5f8", handleBorder: "#00000000",
            hover: Qt.rgba(1, 1, 1, 0.06), frame: Qt.rgba(1, 1, 1, 0.10), scrim: Qt.rgba(0, 0, 0, 0.65),
            npBg: "#000000", npCover: 0.55
        },
        light: {
            bg: "#f6f7f9", panel: "#ffffff", sidebar: "#eceef2", surface: "#ffffff", surfaceHi: "#e6e9ef",
            border: "#dcdfe6", text: "#1b1e25", textDim: "#5b6270", textFaint: "#8c93a1",
            rowAlt: "#eef0f4", rowHover: "#e6e9ef", popup: "#ffffff", dialog: "#ffffff", toast: "#ffffff",
            track: "#d5d9e1", trackZero: "#aab1be", switchOff: "#cfd4dc", inset: "#eceef2",
            ph1: "#e4e7ed", ph2: "#d3d8e0", phIcon: "#aab1be", scroll: "#c2c8d2", scrollHi: "#8e96a5",
            handle: "#ffffff", handleBorder: "#c9ced8",
            hover: Qt.rgba(0, 0, 0, 0.05), frame: Qt.rgba(0, 0, 0, 0.10), scrim: Qt.rgba(0, 0, 0, 0.35),
            npBg: "#f6f7f9", npCover: 0.40
        }
    })

    // acentos: variante para fondos oscuros y para el tema claro
    readonly property var accents: ({
        orange: { dark: "#ff8f3f", light: "#e8710f" },
        red:    { dark: "#f0506a", light: "#d63a54" },
        pink:   { dark: "#f26aa8", light: "#d4478d" },
        purple: { dark: "#a283ff", light: "#7a56e0" },
        blue:   { dark: "#4aa3ff", light: "#1f7ae0" },
        teal:   { dark: "#2fc9b4", light: "#12998a" },
        green:  { dark: "#62d06f", light: "#2e9e47" }
    })
    readonly property var accentIds: ["orange", "red", "pink", "purple", "blue", "teal", "green"]

    readonly property string name: prefs.resolvedTheme
    readonly property bool isLight: name === "light"
    readonly property var pal: palettes[name] || palettes.dark

    function accentFor(id, light) {
        var a = accents[id] || accents.orange
        return light ? a.light : a.dark
    }

    // ------------------------------------------------------------------ colores
    readonly property color bg: pal.bg
    readonly property color panel: pal.panel
    readonly property color sidebar: pal.sidebar
    readonly property color surface: pal.surface
    readonly property color surfaceHi: pal.surfaceHi
    readonly property color border: pal.border
    readonly property color text: pal.text
    readonly property color textDim: pal.textDim
    readonly property color textFaint: pal.textFaint
    readonly property color rowAlt: pal.rowAlt
    readonly property color rowHover: pal.rowHover
    readonly property color popup: pal.popup
    readonly property color dialog: pal.dialog
    readonly property color toast: pal.toast
    readonly property color track: pal.track
    readonly property color trackZero: pal.trackZero
    readonly property color switchOff: pal.switchOff
    readonly property color inset: pal.inset
    readonly property color ph1: pal.ph1
    readonly property color ph2: pal.ph2
    readonly property color phIcon: pal.phIcon
    readonly property color scroll: pal.scroll
    readonly property color scrollHi: pal.scrollHi
    readonly property color handle: pal.handle
    readonly property color handleBorder: pal.handleBorder
    readonly property color hover: pal.hover
    readonly property color frame: pal.frame
    readonly property color scrim: pal.scrim
    readonly property color npBg: pal.npBg
    readonly property real npCover: pal.npCover

    readonly property color accent: accentFor(prefs.accent, isLight)
    readonly property color accentDim: Qt.rgba(accent.r, accent.g, accent.b, 0.16)
    readonly property color accentText: readableOn(accent)
    readonly property color danger: isLight ? "#c62828" : "#ef5350"
    readonly property color rowSelected: Qt.rgba(accent.r, accent.g, accent.b, 0.20)

    // ------------------------------------------------------------------ utilidades
    function luminance(c) {
        function f(v) { return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4) }
        return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b)
    }

    // texto (blanco u oscuro) con más contraste sobre el color dado
    function readableOn(c) {
        var L = luminance(c)
        var vsWhite = 1.05 / (L + 0.05)
        var vsDark = (L + 0.05) / 0.056
        return vsWhite > vsDark ? "#ffffff" : "#14100c"
    }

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
