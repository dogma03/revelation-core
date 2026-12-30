pragma ComponentBehavior: Bound
import QtQuick

// Keep the outgoing content on its original output until the last frame. The
// window drops keyboard focus and pointer input as soon as requested is false.
Rectangle {
    id: panelCard
    required property bool requested
    required property color effectInk
    property Component requestedPanel: null
    property var requestedScreen: null
    property Component shownPanel: null
    property var shownScreen: null
    property bool present: false
    property bool fromBottom: WidgetPrefs.values.barEdge === "bottom"
    property real pivot: 1
    property bool allowAscii: true
    property real progress: 0
    readonly property string effect: WidgetPrefs.panelEffect === "ascii" && !allowAscii
        ? "slide" : WidgetPrefs.panelEffect
    readonly property int duration: WidgetPrefs.panelDuration(effect)
    readonly property bool animating: transition.running
    readonly property real distance: 1 - progress
    // Keep the same frame when reversing a partially opened panel.
    opacity: !present ? 0 : effect === "ascii" ? Math.min(1, progress * 4) : progress
    transform: [
        Scale {
            origin.x: panelCard.width * panelCard.pivot
            origin.y: panelCard.fromBottom ? panelCard.height : 0
            xScale: panelCard.effect === "zoom" ? 1 - 0.12*panelCard.distance : 1
            yScale: panelCard.effect === "unfold" ? 1 - 0.86*panelCard.distance : xScale
        },
        Translate {
            x: panelCard.effect === "side" ? 32*panelCard.distance : 0
            y: (panelCard.fromBottom ? 1 : -1) * panelCard.distance
                * (panelCard.effect === "slide" ? 22 : panelCard.effect === "ascii" ? 6 : 0)
        }
    ]

    function finish() {
        if (!requested && progress === 0) {
            shownPanel = null
            shownScreen = null
            present = false
        }
    }
    function sync() {
        if (!requested && !present) return
        transition.stop()
        if (requested) {
            if (!present || requestedPanel !== shownPanel || requestedScreen !== shownScreen)
                progress = 0
            shownScreen = requestedScreen
            shownPanel = requestedPanel
            present = true
        }
        const end = requested ? 1 : 0
        if (!duration || progress === end) {
            progress = end
            finish()
            return
        }
        transition.to = end
        transition.duration = Math.max(1, Math.round(duration * Math.abs(end-progress)))
        transition.easing.type = effect === "ascii" ? Easing.Linear
            : requested ? Easing.OutCubic : Easing.InCubic
        transition.start()
    }
    function replay() {
        if (!requested || !duration) return
        transition.stop()
        progress = 0
        sync()
    }

    NumberAnimation {
        id: transition
        target: panelCard
        property: "progress"
        onFinished: panelCard.finish()
    }
    AsciiReveal {
        visible: panelCard.present && panelCard.effect === "ascii"
        progress: panelCard.progress
        fromBottom: panelCard.fromBottom
        background: panelCard.color
        ink: WidgetPrefs.asciiColor || panelCard.effectInk
    }
    // Coalesce the Ui.closeAll() and open calls made in the same event.
    onRequestedChanged: Qt.callLater(sync)
    onRequestedScreenChanged: if (requested) Qt.callLater(sync)
    onRequestedPanelChanged: if (requested) Qt.callLater(sync)
    onDurationChanged: if (present) Qt.callLater(sync)
    Component.onCompleted: Qt.callLater(sync)
}
