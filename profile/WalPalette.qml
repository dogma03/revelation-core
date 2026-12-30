import QtQuick
import Quickshell
import Quickshell.Io

QtObject {
    id: palette
    property bool custom: false
    property var scheme: null
    property string loadedJson: ""
    readonly property string cache: Quickshell.env("PYWAL_CACHE_DIR")
        || (Quickshell.env("XDG_CACHE_HOME") || (Quickshell.env("HOME") + "/.cache")) + "/wal"
    readonly property FileView colors: FileView {
        path: palette.custom
            ? (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/kiroshi/interface-colors.json"
            : palette.cache + "/colors.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            // Keep the previous complete palette during a partial file write.
            try {
                const json = text()
                if (json === palette.loadedJson) return
                const data = JSON.parse(json)
                const accent = data.ui?.accent ?? data.colors.color4
                const values = [data.special.background, data.special.foreground,
                                accent, data.colors.color8]
                if (values.every(v => typeof v === "string" && /^#[0-9a-f]{6}$/i.test(v))) {
                    palette.loadedJson = json
                    data.colors.color4 = accent
                    palette.scheme = data
                }
            } catch (e) {}
        }
    }
    function blend(base, tint, amount) {
        return Qt.rgba(base.r + (tint.r - base.r) * amount,
                       base.g + (tint.g - base.g) * amount,
                       base.b + (tint.b - base.b) * amount, 1)
    }
}
