pragma Singleton
import QtQuick
import "ModuleSet.js" as Parts

// An optional module registers its object once. An absent module neither
// creates a singleton nor needs a placeholder driver or a polling timer.
QtObject {
    function has(key) { return Parts.has(key) }
    property var launcher: null
    property var notifications: null
    property var wallpaper: null
    property var tools: null
    property var lighting: null
    property var captions: null
    property var services: null
}
