import QtQuick
import Quickshell
import Quickshell.Io

// Одноразовый запуск команды по клику: run(["playerctl", "play-pause"])
QtObject {
    id: root

    function run(args) {
        if (proc.running)
            return
        proc.command = args
        proc.running = true
    }

    readonly property Process proc: Process {}
}
