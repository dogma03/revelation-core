pragma ComponentBehavior: Bound
import QtQuick
import "AsciiArt.js" as Art

Canvas {
    id: plot
    required property string kind
    required property color accent
    required property color foreground
    property real uptime: 0
    property var levels: []
    property int weatherCode: 0
    property bool day: true
    property bool moving: true
    property bool demo: false
    property real seconds: 0
    readonly property real density: WidgetPrefs.asciiDensity * (kind==="artPlanet" || kind==="artTree" ? 1.25 : 1)
    readonly property int columns: Math.max(18, Math.min(114, Math.round(width * density / 5.7)))
    readonly property int rows: Math.max(8, Math.min(36, Math.round(height * density / 9.4)))
    readonly property var cells: Art.grid(columns, rows)
    property string symbols: WidgetPrefs.asciiSymbols
    property color ink: WidgetPrefs.asciiColor || accent
    readonly property var palette: [ "transparent",
        Qt.rgba(ink.r,ink.g,ink.b,0.36).toString(), Qt.rgba(ink.r,ink.g,ink.b,0.7).toString(),
        ink.toString(), foreground.toString() ]
    readonly property bool ticking: visible && moving && !WidgetPrefs.savingPower
    implicitWidth: 228
    implicitHeight: 102
    Timer {
        interval: plot.kind === "artTree" ? 240 : 120
        running: plot.ticking && (plot.kind !== "artSpectrum" || plot.demo)
        repeat: true
        onTriggered: {
            plot.seconds += interval / 1000 * WidgetPrefs.asciiSpeed
            plot.requestPaint()
        }
    }
    onLevelsChanged: {
        if (kind === "artSpectrum" && ticking) seconds += WidgetPrefs.asciiSpeed/12
        requestPaint()
    }
    onPaletteChanged: requestPaint()
    onSymbolsChanged: requestPaint()
    onCellsChanged: requestPaint()
    onKindChanged: requestPaint()
    onUptimeChanged: requestPaint()
    onWeatherCodeChanged: requestPaint()
    onDayChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()
    onPaint: {
        if (!visible || !width || !height) return
        const ctx = getContext("2d")
        ctx.clearRect(0,0,width,height)
        const g = cells
        g.clear()
        const t = seconds
        switch (kind) {
        case "artSpectrum": {
            const samples = demo ? Array.from({length:20}, (_,i) =>
                Math.round(4+2.8*Math.sin(t*3+i*0.4)+1.2*Math.sin(i*2-t*4))) : levels
            Art.spectrum(g, t, symbols, samples)
            break
        }
        case "artPlanet": Art.planet(g, t, symbols); break
        case "artAquarium": Art.aquarium(g, t, symbols); break
        case "artWeather": Art.weather(g, t, symbols, weatherCode, day); break
        case "artTree": Art.tree(g, t, symbols, uptime); break
        }
        const size = Math.max(6, Math.round(Math.min(height/rows, width/columns/0.6)))
        ctx.font = size + "px '" + WidgetPrefs.asciiFont + "', monospace"
        ctx.textBaseline = "middle"
        ctx.textAlign = "center"
        g.draw(ctx,width,height,palette)
    }
}
