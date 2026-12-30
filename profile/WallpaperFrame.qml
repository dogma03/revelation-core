import QtQuick
import Quickshell
import Quickshell.Io

// The only input is the last successfully applied wallpaper. In particular,
// the lock screen never reads a screenshot or the desktop's window contents.
QtObject {
    id: frame
    property bool follow: false
    property var info: null
    property bool loaded: false
    readonly property string folder: (Quickshell.env("XDG_STATE_HOME") ||
        Quickshell.env("HOME") + "/.local/state") + "/kiroshi/"
    readonly property FileView source: FileView {
        path: frame.folder+"wallpaper-frame"
        watchChanges: frame.follow
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            const data = text()
            const header = data.split("\n",1)[0]
            const [mode,style,size,revision] = header.split(" ")
            const file = data.slice(header.length+1).replace(/\n$/,"")
            // Never reinterpret a file name as a remote URL or a QML source.
            const ascii = mode === "ascii"
            const valid = ascii ? [0,1].some(i => file === frame.folder+"filtered-"+i+".png")
                                : mode === "plain" && file.startsWith("/")
            // A fresh key matters when either of the two PNG slots is reused.
            const url = "file://"+file.split("/").map(encodeURIComponent).join("/")+"?v="+encodeURIComponent(revision || "0")
            frame.info = valid ? {ascii,style,size,url,file,revision} : null
            frame.loaded = true
        }
        onLoadFailed: { frame.info = null; frame.loaded = true }
    }
}
