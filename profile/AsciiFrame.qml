pragma ComponentBehavior: Bound
import QtQuick

// No pointer handlers. Edges are four short strings, not a full-window texture.
Item {
    id: frame
    anchors.fill: parent
    z: 3
    property color ink: WidgetPrefs.asciiColor || Theme.accent
    property bool heavy: false
    readonly property int horizontal: Math.max(1, Math.round(width/6)-2)
    readonly property int vertical: Math.max(1, Math.round(height/10)-2)
    component Stroke: Text {
        font.family: WidgetPrefs.asciiFont
        font.pixelSize: 10
        font.kerning: false
        color: frame.ink
        textFormat: Text.PlainText
    }
    component Rail: Stroke {
        id: rail
        required property bool upper
        y: upper ? -1 : frame.height-implicitHeight+1
        text: (upper ? (frame.heavy ? "╔" : "┌") : (frame.heavy ? "╚" : "└"))
            + (frame.heavy ? "═" : "─").repeat(frame.horizontal)
            + (upper ? (frame.heavy ? "╗" : "┐") : (frame.heavy ? "╝" : "┘"))
        transform: Scale { xScale: frame.width / Math.max(1,rail.implicitWidth) }
    }
    component Side: Stroke {
        id: side
        y: 9
        text: (frame.heavy ? "║\n" : "│\n").repeat(frame.vertical-1) + (frame.heavy ? "║" : "│")
        lineHeightMode: Text.FixedHeight
        lineHeight: 10
        transform: Scale { yScale: Math.max(1,frame.height-18) / Math.max(1,side.implicitHeight) }
    }
    Rail { upper: true }
    Rail { upper: false }
    Side { anchors.left: parent.left }
    Side { anchors.right: parent.right }
}
