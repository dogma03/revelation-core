pragma Singleton
import QtQuick

// ---------------------------------------------------------------
//  ЕДИНЫЙ ФАЙЛ НАСТРОЕК. Меняешь здесь — меняется вся оболочка.
//  Палитра взята из kiroshi-shell (config/quickshell/Theme.qml).
// ---------------------------------------------------------------
QtObject {

    // ---- палитра -------------------------------------------------
    readonly property WalPalette wal: WalPalette { custom: Modules.wallpaper?.savedPreset.startsWith("custom:") ?? false }
    readonly property color bg: WidgetPrefs.tone(wal.scheme?.special.background ?? "#081020")
    readonly property color fg: WidgetPrefs.tone(wal.scheme?.special.foreground ?? "#c9d1db")
    readonly property color accent: WidgetPrefs.tone(WidgetPrefs.accent || (wal.scheme?.colors.color4 ?? "#4fa3ae"))
    readonly property color surface: WidgetPrefs.asciiShell ? wal.blend(bg, accent, 0.055)
        : wal.scheme || WidgetPrefs.warmth ? wal.blend(bg, fg, 0.07) : "#0e1a30"
    readonly property color surfaceA: Qt.rgba(surface.r, surface.g, surface.b, 0.90)
    readonly property color line: Modules.wallpaper?.savedPreset === "Afterlife" && wal.scheme ? WidgetPrefs.tone(wal.scheme.colors.color8)
        : wal.scheme || WidgetPrefs.warmth ? wal.blend(bg, accent, 0.32) : "#16233a"
    readonly property int edgeWidth: 1
    readonly property color muted: wal.scheme ? wal.blend(bg, fg, 0.78) : "#8fa3b8"
    readonly property color dim: wal.scheme ? wal.blend(bg, fg, 0.56) : "#3a4a63"
    readonly property color warn: Modules.wallpaper?.savedPreset === "Icebreaker" && wal.scheme ? wal.scheme.colors.color5 : "#ffa62b"   // предупреждение (батарея)
    readonly property color alert:    "#e60000"   // ошибка, критично

    // ---- типографика ---------------------------------------------
    readonly property string mono: WidgetPrefs.interfaceFont
    readonly property string ui: mono
    readonly property string text: mono
    readonly property int fontSize: 12
    readonly property int letterSpacing: 1

    // ---- геометрия ------------------------------------------------
    readonly property int barHeight: !Modules.has("bar") ? 0
        : WidgetPrefs.numberOption("barHeight", 24, 96, 0) ||
            (WidgetPrefs.barStyle === "compact" ? 24 : WidgetPrefs.barStyle === "spacious" ? 40 : 30)
    readonly property int pad: WidgetPrefs.numberOption("barPadding", 0, 96, 10)
    readonly property int gap: 6
    readonly property int radius: 0        // 0 = строго терминально, без скруглений

    // ---- поведение ------------------------------------------------
    readonly property string barPosition: WidgetPrefs.values.barEdge === "bottom" ? "bottom" : "top"     // "top" или "bottom"
    readonly property string brand: typeof WidgetPrefs.values.barBrand === "string" ? WidgetPrefs.values.barBrand : "REVELATION"
    readonly property bool kanjiWeekday: true       // 金 вместо Fri
    readonly property bool blinkCursor: false        // мигающий блок в конце бара
    readonly property bool showCpu: true
    readonly property bool showMem: true
    readonly property bool showBat: true
    readonly property bool showVolume: true
    readonly property bool showMedia: true
    readonly property bool showWallpaper: true
    readonly property bool showPower: true
    readonly property int mediaMaxWidth: WidgetPrefs.numberOption("barMediaWidth", 64, 800, 220)
    readonly property int telemetryInterval: WidgetPrefs.numberOption("telemetryInterval", 1, 300, 8)
    readonly property int telemetryPanelInterval: WidgetPrefs.numberOption("telemetryPanelInterval", 1, 60, 1)

    // ---- уведомления ---------------------------------------------
    readonly property bool showNotifications: true
    readonly property int toastWidth: WidgetPrefs.numberOption("toastWidth", 260, 900, 420)
    readonly property real toastSoundVolume: WidgetPrefs.numberOption("toastVolume", 0, 100, 100) / 100
    readonly property int toastTimeout: WidgetPrefs.numberOption("toastSeconds", 1, 60, 6)
    readonly property int toastMax: WidgetPrefs.numberOption("toastMax", 1, 10, 3)
    readonly property int notifHistoryMax: 60       // глубина истории

    // ---- трей / сеть / bluetooth / раскладка ---------------------
    readonly property bool showTray: true
    readonly property bool showWifi: true
    readonly property bool showBluetooth: true
    readonly property bool showLayout: true
    readonly property int panelWidth: WidgetPrefs.numberOption("panelWidth", 340, 900, 400)

    // ---- лаунчер ---------------------------------------------------
    readonly property int launcherWidth: WidgetPrefs.numberOption("launcherWidth", 360, 1400, 640)
    readonly property int launcherRows: WidgetPrefs.numberOption("launcherRows", 1, 20, 8)
    readonly property int launcherRowHeight: WidgetPrefs.numberOption("launcherRowHeight", 24, 64, 30)
}
