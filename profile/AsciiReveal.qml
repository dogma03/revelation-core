pragma ComponentBehavior: Bound
import QtQuick

// A short, input-transparent sweep. Release the Canvas once the card settles.
Loader {
    id: sweep
    anchors.fill: parent
    anchors.margins: 4
    z: 2
    required property real progress
    required property bool fromBottom
    required property color background
    required property color ink
    readonly property int step: Math.min(7, Math.floor(progress*8))
    active: visible && progress < 1
    onStepChanged: if (item) item.requestPaint()
    sourceComponent: Canvas {
        onPaint: {
            if (!width || !height) return
            const ctx = getContext("2d")
            ctx.clearRect(0,0,width,height)
            const cw = Math.round(9/WidgetPrefs.asciiDensity)
            const ch = cw*1.7
            const ramp = WidgetPrefs.asciiSymbols
            const edge = (sweep.step/7)*1.22
            ctx.textBaseline = "middle"
            ctx.font = Math.round(ch-1) + "px '" + WidgetPrefs.asciiFont + "', monospace"
            for (let y = 0; y < height; y += ch) {
                const v = sweep.fromBottom ? 1-y/height : y/height
                const k = v - edge
                if (k < -0.27) continue
                ctx.fillStyle = sweep.background
                ctx.globalAlpha = Math.min(0.97,Math.max(0,(k+0.27)*3.6))
                ctx.fillRect(0,y,width,ch+1)
                ctx.fillStyle = sweep.ink
                ctx.globalAlpha = k > 0.17 ? 0.21 : 0.85
                let row = ""
                for (let x=0; x<width; x+=cw) {
                    const seed = Math.sin(x*73.2+y*7.54+sweep.step*37.1)*1031.77
                    const value = seed-Math.floor(seed)
                    row += value > (k>0.17 ? 0.27 : 0.74) ? " " : ramp[Math.floor(value*ramp.length)]
                }
                ctx.fillText(row,0,y+ch/2)
            }
            ctx.globalAlpha = 1
        }
    }
}
