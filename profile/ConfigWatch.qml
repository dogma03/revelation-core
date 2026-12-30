import QtQuick
import Quickshell
import Quickshell.Io

// One file watch per installed part, no interval polling and no persistent
// helper. This also handles an editor saving via an atomic rename.
Scope {
    id: config
    readonly property string home: Quickshell.env("HOME")
    readonly property string directory: (Quickshell.env("XDG_CONFIG_HOME") || home + "/.config") + "/revelation/"

    Variants {
        model: WidgetPrefs.installedParts.map(key => key === "core" ? "common" : key)
        delegate: Component {
            FileView {
                required property string modelData
                path: config.directory + modelData + ".toml"
                watchChanges: true
                printErrors: false
                onFileChanged: reload()
                onLoaded: debounce.restart()
            }
        }
    }

    Timer {
        id: debounce
        interval: 240
        onTriggered: {
            if (apply.running) { restart(); return }
            apply.exec([config.home + "/.local/bin/revelation", "config", "sync"])
        }
    }

    Process {
        id: apply
        stderr: StdioCollector {
            onStreamFinished: if (text.trim()) console.warn("Revelation TOML", text.trim())
        }
    }
}
