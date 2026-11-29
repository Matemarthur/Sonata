import QtQuick

Canvas {
    id: cv
    property color color: Theme.accent
    property var peaks: []

    Connections {
        target: viz
        function onBandsChanged() { cv.requestPaint() }
    }
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onColorChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        var b = viz.bands
        var n = b.length
        if (n === 0 || width < 10 || height < 10)
            return
        if (peaks.length !== n) {
            var p = []
            for (var k = 0; k < n; k++) p.push(0)
            peaks = p
        }

        var gap = Math.max(3, width * 0.007)
        var bw = (width - gap * (n - 1)) / n
        var base = height * 0.80          // línea base; debajo va el reflejo
        var maxH = base - 6

        var g = ctx.createLinearGradient(0, base, 0, base - maxH)
        g.addColorStop(0, Qt.rgba(color.r, color.g, color.b, 0.45))
        g.addColorStop(1, Qt.rgba(color.r, color.g, color.b, 1.0))
        var gr = ctx.createLinearGradient(0, base + 3, 0, height)
        gr.addColorStop(0, Qt.rgba(color.r, color.g, color.b, 0.22))
        gr.addColorStop(1, Qt.rgba(color.r, color.g, color.b, 0.0))
        var cap = Theme.isLight ? Qt.darker(color, 1.35) : Qt.rgba(Math.min(1, color.r + 0.35), Math.min(1, color.g + 0.35), Math.min(1, color.b + 0.35), 0.95)

        for (var i = 0; i < n; i++) {
            var x = i * (bw + gap)
            var h = Math.max(3, b[i] * maxH)
            ctx.fillStyle = g
            ctx.fillRect(x, base - h, bw, h)

            var rh = Math.min(h * 0.55, height - base - 3)
            ctx.fillStyle = gr
            ctx.fillRect(x, base + 3, bw, rh)

            peaks[i] = Math.max(h, peaks[i] - 1.6)
            ctx.fillStyle = cap
            ctx.fillRect(x, base - peaks[i] - 5, bw, 3)
        }
    }
}
