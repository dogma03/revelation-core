import QtQuick

// The card already animates both directions, including interrupted closes.
Rectangle {
    required property real progress
    anchors.fill: parent
    color: "black"
    opacity: progress * WidgetPrefs.panelShade
    visible: opacity > 0
}
