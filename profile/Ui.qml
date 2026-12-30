pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland

// Общее состояние окон оболочки: открыт лаунчер / панель.
// Одно и то же время открыто не больше одного окна.
QtObject {
    id: ui

    readonly property bool presenting: WidgetPrefs.presenting
    onPresentingChanged: if (presenting) closeAll()

    function openSettings(section = "") {
        const app = DesktopEntries.byId("kiroshi-control")
        if (app?.command?.length) {
            const args = section ? ["--section", section] : []
            Quickshell.execDetached(Array.from(app.command).concat(args))
            return
        }
        const aliases = {
            desktop: "widgets", lifetime: "widgets", motion: "panels", openrgb: "lighting",
            wallpaper: "wallpapers", interaction: "wallpapers", palettes: "wallpapers",
            photo: "lock", emblem: "lock", lid: "lock", performance: "services",
            ping: "services", power: "services", energy: "services", temperatures: "services",
            headphones: "services", forecast: "services", stalls: "services", typing: "tools",
            workspace: "tools", rules: "tools", privacy: "bar", boot: "osd"
        }
        const key = section ? (aliases[section] || section) : "bar"
        const file = key !== "core" && Modules.has(key) ? key : "common"
        const base = Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config"
        Quickshell.execDetached(["xdg-open", base + "/revelation/" + file + ".toml"])
    }

    // Register real layer windows so the external settings guard can confirm
    // that every connected screen still has a usable bar.
    property var barWindows: []
    function barsReady() {
        const screens = Quickshell.screens
        return screens.length > 0 && screens.every(s =>
            barWindows.some(bar => bar && bar.screen === s && bar.usable()))
    }
    property var mediaScreen: null
    property real mediaX: 0
    property bool launcherOpen: false
    property bool sysOpen: false
    property bool calendarOpen: false
    property bool batteryOpen: false
    property bool captureOpen: false
    function toggleDnd() {
        const service = Modules.notifications
        if (service) service.dnd = !service.dnd
    }
    function toggleCapture(origin) {
        if (!Modules.has("panels")) return
        const open = !captureOpen || panelOrigin !== origin
        closeAll()
        if (open) {
            panelOrigin = origin
            captureOpen = true
        }
    }
    property bool powerOpen: false
    property var wallpaperOrigin: null
    property bool wallpaperOpen: false
    property bool notifyOpen: false
    property bool wifiOpen: false
    property bool btOpen: false
    property var panelOrigin: null
    readonly property bool panelOpen: sysOpen || calendarOpen || powerOpen || wallpaperOpen
        || notifyOpen || wifiOpen || btOpen || batteryOpen || captureOpen

    // монитор, который сейчас в фокусе (там и показываем попапы)
    readonly property var focusedScreen: {
        const list = Quickshell.screens
        for (let i = 0; i < list.length; i++) {
            const mon = Hyprland.monitorFor(list[i])
            if (mon && mon.focused)
                return list[i]
        }
        return list.length > 0 ? list[0] : null
    }

    function closeAll() {
        mediaScreen = null
        launcherOpen = false
        sysOpen = false
        calendarOpen = false
        powerOpen = false
        batteryOpen = false
        captureOpen = false
        wallpaperOpen = false
        notifyOpen = false
        wifiOpen = false
        btOpen = false
        panelOrigin = null
        audioOpen = false
    }

    function toggleLauncher() {
        if (!Modules.has("launcher")) return
        if (launcherOpen) {
            launcherOpen = false
            return
        }
        closeAll()
        launcherOpen = true
    }

    function toggleSys(origin) {
        if (!Modules.has("panels")) return
        if (sysOpen && (!origin || origin === panelOrigin)) {
            sysOpen = false
            panelOrigin = null
            return
        }
        closeAll()
        panelOrigin = origin || null
        sysOpen = true
    }

    function toggleCalendar(origin) {
        if (!Modules.has("panels")) return
        if (calendarOpen && (!origin || origin === panelOrigin)) {
            calendarOpen = false
            panelOrigin = null
            return
        }
        closeAll()
        panelOrigin = origin || null
        calendarOpen = true
    }

    property bool audioOpen: false
    property var audioScreen: null
    function toggleAudio(origin) {
        if (!Modules.has("panels")) return
        const open = !audioOpen || origin !== audioScreen
        closeAll()
        audioScreen = origin
        audioOpen = open
    }

    function toggleBattery(origin) {
        if (!Modules.has("panels")) return
        const open = !batteryOpen || origin !== panelOrigin
        closeAll()
        if (open) {
            panelOrigin = origin
            batteryOpen = true
        }
    }

    function togglePower(origin) {
        if (!Modules.has("panels")) return
        if (powerOpen && (!origin || origin === panelOrigin)) {
            powerOpen = false
            panelOrigin = null
            return
        }
        closeAll()
        panelOrigin = origin || null
        powerOpen = true
    }

    function toggleWallpaper(origin) {
        if (!Modules.has("panels") || !Modules.has("wallpapers")) return
        if (wallpaperOpen) {
            wallpaperOpen = false
            return
        }
        closeAll()
        wallpaperOrigin = origin || null
        wallpaperOpen = true
    }

    function toggleNotify(origin) {
        if (!Modules.has("panels") || !Modules.has("notifications")) return
        if (notifyOpen && (!origin || origin === panelOrigin)) {
            notifyOpen = false
            panelOrigin = null
            return
        }
        closeAll()
        panelOrigin = origin || null
        notifyOpen = true
        if (!presenting) Modules.notifications?.markAllRead()
    }

    function toggleWifi(origin) {
        if (!Modules.has("panels")) return
        if (presenting) return
        if (wifiOpen && (!origin || origin === panelOrigin)) {
            wifiOpen = false
            panelOrigin = null
            return
        }
        closeAll()
        panelOrigin = origin || null
        wifiOpen = true
    }

    function toggleBt(origin) {
        if (!Modules.has("panels")) return
        if (presenting) return
        if (btOpen && (!origin || origin === panelOrigin)) {
            btOpen = false
            panelOrigin = null
            return
        }
        closeAll()
        panelOrigin = origin || null
        btOpen = true
    }
}
