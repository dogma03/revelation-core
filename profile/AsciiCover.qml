pragma ComponentBehavior: Bound
import QtQuick

// Keep the decoded artwork small. Only resample when the cover or settings
// change, never on a playback timer. MPRIS metadata never enters a shell command.
Item {
    id: art
    required property string url
    readonly property string symbols: WidgetPrefs.asciiSymbols
    readonly property real density: WidgetPrefs.asciiDensity
    readonly property color accent: WidgetPrefs.asciiColor || Theme.accent
    readonly property bool available: glyphs.ready
    implicitWidth: 104
    implicitHeight: 104
    clip: true

    onSymbolsChanged: glyphs.requestPaint()
    onDensityChanged: glyphs.requestPaint()
    Canvas {
        id: glyphs
        anchors.fill: parent
        readonly property string source: art.visible && (/^(file:|data:image\/)/i.test(art.url)
            || (WidgetPrefs.ascii("asciiWebCovers") && /^https:\/\//i.test(art.url))) ? art.url : ""
        property string requested: ""
        property bool ready: false
        function sync() {
            if (!available || requested === source) return
            if (requested) unloadImage(requested)
            ready = false
            requested = source
            if (requested) loadImage(requested, Qt.size(144,144))
            requestPaint()
        }
        onSourceChanged: sync()
        onAvailableChanged: sync()
        onImageLoaded: requestPaint()
        onPaint: {
            if (!available || !width || !height) return
            const ctx = getContext("2d")
            ctx.clearRect(0,0,width,height)
            if (!requested || !isImageLoaded(requested)) return
            const cols = Math.max(8, Math.round(width*art.density/3.8))
            const rows = Math.max(4, Math.round(height*art.density/6.4))
            const cw = width/cols, ch = height/rows
            try {
                ctx.drawImage(requested, 0,0,cols,rows)
                const pixels = ctx.getImageData(0,0,cols,rows).data
                ctx.clearRect(0,0,width,height)
                ctx.font = Math.max(5,Math.round(ch)) + "px '" + WidgetPrefs.asciiFont + "', monospace"
                ctx.textAlign = "center"
                ctx.textBaseline = "middle"
                for (let i=0; i<cols*rows; ++i) {
                    const k = i*4
                    if (pixels[k+3]<32) continue
                    const r = pixels[k], g = pixels[k+1], b = pixels[k+2]
                    const lum = (0.299*r+0.587*g+0.114*b)/255
                    const glyph = art.symbols[Math.round(Math.sqrt(lum)*(art.symbols.length-1))]
                    const gain = Math.min(1.7,255/Math.max(1,r,g,b))
                    ctx.fillStyle = Qt.rgba(r*gain/255,g*gain/255,b*gain/255,1)
                    ctx.fillText(glyph,(i%cols+0.5)*cw,(Math.floor(i/cols)+0.5)*ch)
                }
                ready = true
            } catch (error) { ready = false }
        }
    }
    Text {
        visible: !art.available
        anchors.centerIn: parent
        textFormat: Text.PlainText
        text: "╭────╮\n│ ♫  │\n╰────╯"
        color: art.accent
        font.family: WidgetPrefs.asciiFont
        font.pixelSize: Math.max(8, Math.min(18,art.width/5))
    }
}
