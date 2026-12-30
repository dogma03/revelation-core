import QtQuick
import Quickshell
import Quickshell.Io

// IPC remains available with just the core. An optional target can be absent.
IpcHandler {
    target: "kiroshi"
    function modules(): string { return JSON.stringify(WidgetPrefs.installedParts) }
    function toggleLauncher(): void { Ui.toggleLauncher() }
    function openLauncher(): void { Modules.launcher?.open() }
    function closeLauncher(): void { Modules.launcher?.close() }
    function toggleSys(): void { Ui.toggleSys() }
    function toggleCalendar(): void { Ui.toggleCalendar() }
    function togglePower(): void { Ui.togglePower() }
    function toggleWallpaper(): void { Ui.toggleWallpaper() }
    function randomWallpaper(): void { Modules.wallpaper?.random() }
    function toggleNotifications(): void { Ui.toggleNotify() }
    function clearNotifications(): void { Modules.notifications?.clearHistory() }
    function toggleDnd(): void { Ui.toggleDnd() }
    function toggleWifi(): void { Ui.toggleWifi() }
    function rescanWifi(): void { Modules.services?.rescanWifi() }
    function toggleBluetooth(): void { Ui.toggleBt() }
    function toggleLayout(): void { Modules.services?.toggleLayout() }
    function toggleAudio(): void { Ui.toggleAudio(Ui.focusedScreen) }
    function toggleBattery(): void { Ui.toggleBattery(Ui.focusedScreen) }
}
