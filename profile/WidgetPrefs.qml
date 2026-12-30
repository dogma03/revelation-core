pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import "ModuleSet.js" as Parts

QtObject {
    id: prefs
    readonly property var installedParts: Parts.ids
    readonly property var catalog: [
        ["nowPlaying", prefs.label("Сейчас играет", "Now playing"), 0],
        ["uptime", prefs.label("Время работы системы", "System uptime"), 0],
        ["inbox", prefs.label("Непрочитанные", "Unread notifications"), 0],
        ["yearDots", prefs.label("Год в точках", "Year in dots"), 0],
        ["dayClock", prefs.label("Ритм суток", "Day clock"), 0],
        ["week", prefs.label("Текущая неделя", "This week"), 0],
        ["storage", prefs.label("Домашний раздел", "Home storage"), 0],
        ["swatches", prefs.label("Палитра рабочего стола", "Desktop palette"), 0],
        ["cpu",prefs.label("История ЦП", "CPU history"),3], ["packets",prefs.label("Исходящие пакеты", "Outgoing packets"),3], ["ram",prefs.label("Память", "Memory"),3],
        ["radar",prefs.label("Радар сети", "Network radar"),4], ["heat",prefs.label("Термокарта ЦП", "CPU heatmap"),2], ["disk",prefs.label("Дисковая лента", "Disk activity"),4],
        ["tags",prefs.label("Орбиты тегов", "Tag orbits"),1], ["moon",prefs.label("Лунный терминал", "Lunar terminal"),2], ["music",prefs.label("Спектр музыки", "Music spectrum"),1],
        ["events",prefs.label("Лента событий", "Event feed"),4],
        ["battery",prefs.label("Автономность", "Battery runtime"),0],
        ["wifi",prefs.label("Подключение Wi-Fi", "Wi-Fi connection"),0],
        ["updates",prefs.label("Обновления пакетов", "Package updates"),0],
        ["processes", label("Процессы","Processes"), 0],
        ["activity", label("Сегодня в приложениях", "App activity today"), 0],
        ["ioMap", label("Карта диска", "Disk heatmap"), 0],
        ["latency", label("Задержка сети", "Network latency"), 0]
    ].concat(asciiWidgets)
    readonly property var asciiWidgets: [
        ["artSpectrum", label("ASCII · Звуковая волна", "ASCII · Sound wave"), 0],
        ["artWeather", label("ASCII · Погода", "ASCII · Weather"), 0],
        ["artPlanet", label("ASCII · Земля", "ASCII · Earth"), 0],
        ["artAquarium", label("ASCII · Аквариум", "ASCII · Aquarium"), 0],
        ["artTree", label("ASCII · Дерево", "ASCII · Tree"), 0],
        ["artCover", label("ASCII · Обложка", "ASCII · Cover art"), 0],
        ["artSigil", label("ASCII · Знак системы", "ASCII · System emblem"), 0],
        ["topology", label("ASCII · Сеть", "ASCII · Network"), 0],
        ["lifetime", label("ASCII · Жизнь системы", "ASCII · System lifetime"), 0]
    ]
    readonly property var asciiKeys: new Set(asciiWidgets.map(item => item[0]))
    readonly property var widgetByKey: new Map(catalog.map(item => [item[0], item]))
    function isAsciiWidget(key) { return asciiKeys.has(key) }
    // The master switch gates presentation and data sources. Keep each
    // individual preference and widget position intact while it is off.
    // Avoid constructing default widgets or starting their data sources
    // during the first read of a profile that has them switched off.
    property bool settingsLoaded: false
    readonly property bool asciiEnabled: settingsLoaded && values.asciiEnabled !== false
    function asciiSelected(key) {
        return ["asciiWebCovers","asciiRepel","asciiMusic","asciiClock","asciiTransition","asciiLockMark","asciiPhoto"].includes(key) ? values[key] === true : values[key] !== false
    }
    function ascii(key) { return asciiEnabled && asciiSelected(key) }
    readonly property bool asciiShell: ascii("asciiShell")
    function barSymbol(key, normal) {
        if (!asciiShell) return normal
        return ({brand:">_" + normal, wifi:"▂▅▇", bluetooth:"BT", notifications:"[!]",
                 wallpaper:"[▦]", power:"[⏻]"})[key] || normal
    }
    function batteryGlitch(level, state) {
        return ascii("asciiLowBattery") && !savingPower && !minimalBar && level >= 0
            && level <= 20 && state === "Discharging"
    }
    // Before panel effects had dedicated controls, the sweep was a single ASCII
    // switch. Keep existing choices when opening an older profile.
    readonly property var panelStyles: ["ascii", "slide", "side", "fade", "zoom", "unfold"]
    readonly property bool panelAnimations: values.panelAnimations !== false
    readonly property string panelStyle: panelStyles.includes(values.panelStyle)
        ? values.panelStyle : values.asciiPanels === false ? "slide" : "ascii"
    readonly property real panelSpeed: typeof values.panelSpeed === "number"
        && values.panelSpeed >= 0.5 && values.panelSpeed <= 3 ? values.panelSpeed : 1
    readonly property string panelEffect: !settingsLoaded || !panelAnimations || savingPower ? "none"
        : panelStyle === "ascii" && !asciiEnabled ? "slide" : panelStyle
    function panelDuration(effect, speed) {
        const ms = {ascii: 240, slide: 160, side: 160, fade: 160, zoom: 180, unfold: 200}
        return Math.round((ms[effect] || 0) / (speed || panelSpeed))
    }
    readonly property bool asciiNotifications: ascii("asciiNotifications")
    readonly property bool asciiLauncher: ascii("asciiLauncher")
    readonly property bool asciiPower: ascii("asciiPower")
    readonly property bool asciiArtwork: ascii("asciiArtwork")
    readonly property bool asciiCustom: ascii("asciiCustom")
    readonly property string defaultSymbols: "·:+=*#▓█"
    function validSymbols(s) {
        return typeof s === "string" && s.length >= 3 && s.length <= 24
            && !/[^\x21-\x7e\u00a1-\u02ff\u0370-\u052f\u2190-\u22ff\u2500-\u28ff]/.test(s)
    }
    readonly property string asciiSymbols: asciiCustom && validSymbols(values.asciiSymbols)
        ? values.asciiSymbols : defaultSymbols
    readonly property real asciiDensity: asciiCustom && [0.75,1,1.25].includes(values.asciiDensity)
        ? values.asciiDensity : 1
    readonly property real asciiSpeed: asciiCustom && [0.5,1,1.5,2].includes(values.asciiSpeed)
        ? values.asciiSpeed : 1
    readonly property string asciiColor: asciiCustom && /^#[a-f0-9]{6}$/i.test(values.asciiColor || "")
        ? values.asciiColor : ""
    // Resolve the selected family directly. Enumerating every system font at
    // startup is costly, especially on systems with a full Nerd Fonts set.
    readonly property FontInfo defaultFace: FontInfo { font.family: prefs.defaultFont }
    readonly property string asciiFont: {
        if (defaultFace.family === defaultFont) return defaultFont
        const installed = Qt.fontFamilies()
        return [defaultFont, "Iosevka Nerd Font Mono", "DejaVu Sans Mono"]
            .find(name => installed.includes(name)) || "monospace"
    }
    readonly property string weatherCity: typeof values.weatherCity === "string"
        ? values.weatherCity.trim().slice(0, 80) : ""
    readonly property var positions: [prefs.label("Скрыт", "Hidden"),prefs.label("Сверху слева", "Top left"),prefs.label("Сверху справа", "Top right"),prefs.label("Снизу слева", "Bottom left"),prefs.label("Снизу справа", "Bottom right")]
    readonly property var barDefaults: ([["brand", "tags", "title"], [], ["media", "volume", "mic", "cpu", "mem", "battery", "tray", "layout", "wifi", "bluetooth", "notifications", "privacy", "timer", "clock", "wallpaper", "power"], ["cursor", "updates", "mouseBattery"]])
    readonly property var barNames: ({
        mouseBattery: label("Заряд мыши VXE","VXE mouse battery"),
        timer: label("Активные таймеры","Active timers"),
        privacy: label("Доступ к устройствам","Capture indicator"),
        updates: label("Обновления пакетов", "Package updates"),
        brand: label("Логотип и лаунчер", "Logo and launcher"),
        tags: label("Рабочие пространства", "Workspaces"),
        title: label("Заголовок окна", "Window title"),
        media: label("Плеер", "Media player"),
        volume: label("Громкость", "Volume"),
        mic: label("Микрофон", "Microphone"),
        cpu: label("Процессор", "CPU"),
        mem: label("Память", "Memory"),
        battery: label("Батарея", "Battery"),
        tray: label("Системный трей", "System tray"),
        layout: label("Раскладка", "Keyboard layout"),
        wifi: label("Wi-Fi", "Wi-Fi"),
        bluetooth: label("Bluetooth", "Bluetooth"),
        notifications: label("Уведомления", "Notifications"),
        clock: label("Дата и время", "Date and time"),
        wallpaper: label("Обои", "Wallpaper"),
        power: label("Питание", "Power"),
        cursor: label("Мигающий курсор", "Blinking cursor")
    })
    readonly property var pointerInputs: ["left","right","middle","up","down"]
    readonly property var pointerActions: ["off","launcher","calendar","notifications","dnd","audio","up","down","mute","mic","play","previous","next","media","wifi","bluetooth","layout","system","battery","capture","timer","wallpaper","random","minimal","power","control"]
    readonly property var barMouse: {
        const result = {}
        const raw = values.barMouse
        if (!raw || typeof raw !== "object") return result
        for (const module of Object.keys(barNames)) {
            const row = raw[module]
            if (!row || typeof row !== "object") continue
            const clean = {}
            for (const key of pointerInputs) if (pointerActions.includes(row[key])) clean[key] = row[key]
            if (Object.keys(clean).length) result[module] = clean
        }
        return result
    }
    function assignMouse(module, input, action) {
        if (!Object.prototype.hasOwnProperty.call(barNames,module)) return
        const next = Object.assign({},barMouse)
        const row = Object.assign({},next[module] || {})
        if (!input) delete next[module]
        else {
            if (!pointerInputs.includes(input) || (action && !pointerActions.includes(action))) return
            if (action) row[input] = action
            else delete row[input]
            if (Object.keys(row).length) next[module] = row
            else delete next[module]
        }
        save("barMouse",next)
    }
    readonly property var barZones: [label("Слева", "Left"), label("В центре", "Center"), label("Справа", "Right"), label("Скрыто", "Hidden")]
    readonly property var barGroups: {
        const source = values.barGroups
        if (!Array.isArray(source) || source.length !== 4 || !source.every(Array.isArray)) return barDefaults
        const seen = new Set()
        const groups = source.map(group => group.filter(key => {
            if (!Object.prototype.hasOwnProperty.call(barNames, key) || seen.has(key)) return false
            seen.add(key)
            return true
        }))
        barDefaults.forEach((group, i) => group.forEach(key => { if (!seen.has(key)) groups[i].push(key) }))
        return groups
    }
    readonly property string barFrame: ["outline", "rounded"].includes(values.barFrame) ? values.barFrame : "flat"
    readonly property string barStyle: ["compact","spacious"].includes(values.barStyle) ? values.barStyle : "classic"
    readonly property var barSlots: {
        const slots = {}
        barGroups.forEach((group, zone) => group.forEach((key, i) => slots[key] = zone * zoneStride + i * 3 + 1))
        return slots
    }
    readonly property int zoneStride: Object.keys(barNames).length * 3 + 1
    function moveModule(key, zone, offset) {
        const index = barGroups[zone].indexOf(key)
        placeModule(key, zone, index < 0 ? barGroups[zone].length : index + offset + (offset > 0 ? 1 : 0))
    }
    // insertion is the gap in the destination list before removing the source.
    function placeModule(key, zone, insertion) {
        const groups = barGroups.map(group => group.slice())
        const from = groups.findIndex(group => group.includes(key))
        if (from < 0 || zone < 0 || zone > 3) return
        const index = groups[from].indexOf(key)
        groups[from].splice(index, 1)
        const to = Math.max(0, Math.min(groups[zone].length, insertion - (from === zone && index < insertion ? 1 : 0)))
        if (from === zone && index === to) return
        groups[zone].splice(to, 0, key)
        save("barGroups", groups)
    }
    readonly property var conditionalModules: Array.isArray(values.conditionalModules) ? values.conditionalModules : []
    function conditional(key) { return conditionalModules.includes(key) }
    function setConditional(key, enabled) {
        const next = conditionalModules.filter(item => item !== key)
        if (enabled) next.push(key)
        save("conditionalModules", next)
    }
    function moduleAssigned(key) { return Parts.has("bar") && barSlots[key] < zoneStride * 3 }
    function showWhen(key, needed) { return conditional(key) ? needed : !minimalBar }
    property var values: ({})
    function numberOption(key, low, high, fallback) {
        const n = values[key]
        return Number.isInteger(n) && n >= low && n <= high ? n : fallback
    }
    readonly property bool asciiWallpaper: values.asciiWallpaper === true
    readonly property var wallpaperStyleOptions: [
        ["classic", label("Символы", "Text")],
        ["block", label("Блоки", "Blocks")],
        ["braille", label("Брайль", "Braille")],
        ["matrix", label("Матрица", "Matrix")],
        ["eye", label("Глаз", "Eye")],
        ["glitch", label("Глитч", "Glitch")],
        ["hex", "HEX"],
        ["lines", label("Линии", "Lines")],
        ["petscii", "PETSCII"],
        ["flow", label("Потоки", "Flow")],
        ["stars", label("Звёзды", "Stars")],
        ["teletext", label("Телетекст", "Teletext")]
    ]
    readonly property var wallpaperStyles: wallpaperStyleOptions.map(option => option[0])
    readonly property var wallpaperStyleNames: wallpaperStyleOptions.map(option => option[1])
    readonly property var wallpaperSizes: ["fine", "normal", "large"]
    readonly property var wallpaperSizeNames: [label("Мелкие", "Small"), label("Средние", "Medium"), label("Крупные", "Large")]
    readonly property string asciiWallpaperStyle: wallpaperStyles.includes(values.asciiWallpaperStyle)
        ? values.asciiWallpaperStyle : "classic"
    readonly property string asciiWallpaperSize: wallpaperSizes.includes(values.asciiWallpaperSize)
        ? values.asciiWallpaperSize : "normal"
    // A single change notification for the active render, including backup restores.
    readonly property string asciiWallpaperMode: asciiWallpaper
        ? asciiWallpaperStyle + "/" + asciiWallpaperSize : "plain"
    readonly property bool activeWallpaper: Parts.has("widgets") && Parts.has("wallpapers")
        && asciiEnabled && asciiWallpaper && !savingPower && !minimalBar
        && !presenting && !sessionLocked
    readonly property bool asciiRepel: activeWallpaper && asciiSelected("asciiRepel")
    readonly property bool asciiMusic: activeWallpaper && asciiSelected("asciiMusic")
    readonly property bool asciiClock: activeWallpaper && asciiSelected("asciiClock")
    readonly property bool watchWidgetCoverage: pauseCovered || asciiMusic || asciiClock
    property var coveredWallpapers: []
    function wallpaperVisible(output) {
        return !coveredOutputs.includes(output) && !coveredWallpapers.includes(output)
    }
    readonly property bool asciiTransition: ascii("asciiTransition") && !savingPower && !presenting
    readonly property bool rotateWallpaper: !maximumSaving && values.rotateWallpaper === true
    readonly property bool autoHideBar: Parts.has("bar") && values.autoHideBar === true
    readonly property bool minimalBar: values.minimalBar === true
    readonly property string language: values.language === "en" ? "en" : "ru"
    readonly property var locale: Qt.locale(language === "en" ? "en_US" : "ru_RU")
    function label(ru, en) { return language === "en" ? en : ru }
    readonly property bool preventIdle: values.preventIdle === true
    readonly property bool sleepOnLid: settingsLoaded && values.sleepOnLid !== false
    // Presentation is a live session signal, never a saved switch. Only the
    // shell publishes this short state. Control and the lock profile follow it.
    readonly property bool autoPresentation: settingsLoaded && values.autoPresentation !== false
    readonly property bool presenting: autoPresentation && shareState === "sharing"
    property string shareState: "waiting"
    property bool shareOwner: false
    function publishShare(state) {
        if (shareOwner && shareState === state) return
        shareOwner = true
        shareState = state
        if (shareFile.path) shareFile.setText(state)
    }
    readonly property FileView shareFile: FileView {
        readonly property string dir: Quickshell.env("XDG_RUNTIME_DIR") || ""
        readonly property string display: (Quickshell.env("WAYLAND_DISPLAY") || "default").replace(/[^a-zA-Z0-9_.-]/g,"_")
        path: dir ? dir+"/revelation-share-"+display : ""
        printErrors: false
        watchChanges: !prefs.shareOwner
        blockWrites: true
        atomicWrites: true
        onFileChanged: reload()
        onLoaded: if (!prefs.shareOwner) {
            const state = text().trim()
            prefs.shareState = ["sharing","idle","unavailable"].includes(state) ? state : "waiting"
        }
        onLoadFailed: if (!prefs.shareOwner) prefs.shareState = "waiting"
    }
    readonly property string processSort: values.processSort === "mem" ? "mem" : "cpu"
    readonly property bool privacyIndicator: settingsLoaded && values.privacyIndicator === true
    readonly property bool restoreWorkspace: settingsLoaded && values.restoreWorkspace === true
    readonly property bool rememberLayout: settingsLoaded && values.rememberLayout === true
    // The capture permission and selected stream belong to the running shell only.
    readonly property var captionLanguages: "auto en ru de es fr it pt uk pl tr ja ko zh ar hi nl cs sv fi".split(" ")
    readonly property string captionLanguage: captionLanguages.includes(values.captionLanguage) ? values.captionLanguage : "auto"
    readonly property string captionTarget: ["ru","en","original"].includes(values.captionTarget) ? values.captionTarget : "ru"
    readonly property string captionPosition: ["top","bottom","hud"].includes(values.captionPosition) ? values.captionPosition : "hud"
    readonly property int captionSize: [16,20,24,28,34].includes(values.captionSize) ? values.captionSize : 24
    readonly property string captionOutput: typeof values.captionOutput === "string" ? values.captionOutput : ""
    function captionMessage(code) {
        switch (code) {
        case "loading": return label("Загружаю модели субтитров…","Loading caption models…")
        case "listening": return label("Субтитры включены · жду речь","Captions on · waiting for speech")
        case "stopping": return label("Останавливаю…","Stopping…")
        case "private": return label("Субтитры выключены в режиме демонстрации и при блокировке.","Captions are off during sharing and while locked.")
        case "missing": return label("Сначала установи модели субтитров.","Install the caption models first.")
        case "pipewire": return label("Проверь PipeWire, pw-dump и pw-record.","Check PipeWire, pw-dump and pw-record.")
        case "gone": return label("Звуковой поток закрыт. Обнови список и выбери приложение заново.","Audio stream closed. Refresh and select the app again.")
        case "route": return label("Не удалось подключиться к выбранному потоку. Проверь WirePlumber.","Unable to connect to the selected stream. Check WirePlumber.")
        case "models": return label("Не удалось загрузить модели. Переустанови их.","Could not load the models. Reinstall them.")
        case "decode": return label("Ошибка распознавания или перевода. Запусти субтитры заново.","Speech recognition or translation failed. Restart captions.")
        case "invalid": return label("Выбери приложение и языки заново.","Select the app and languages again.")
        default: return ""
        }
    }
    readonly property bool keyboardLight: settingsLoaded && values.keyboardLight === true
    // Preserve an explicit opt-out from the older single-keyboard control.
    readonly property bool lightAllKeyboards: (values.lightAllKeyboards ?? values.lightHi75 ?? true) === true
    readonly property bool lightUseOpenRGB: values.lightUseOpenRGB === true
    readonly property bool lightServer: values.lightServer !== false
    readonly property bool lightBrighten: values.lightBrighten !== false
    readonly property string lightOutput: typeof values.lightOutput === "string" ? values.lightOutput : ""
    readonly property var lightStyles: ["dominant","average","palette","wallpaper"]
    readonly property string lightStyle: lightStyles.includes(values.lightStyle) ? values.lightStyle : "dominant"
    readonly property bool lightFromScreen: lightStyle === "dominant" || lightStyle === "average"
    readonly property bool lightNotifications: values.lightNotifications === true
    readonly property bool lightLayout: values.lightLayout === true
    readonly property int lightSlot: Number.isInteger(values.lightSlot) && values.lightSlot >= 1 && values.lightSlot <= 6
        ? values.lightSlot : 0
    function lightColors(accentColor, scheme) {
        const result = [String(accentColor)]
        // Use Revelation's built-in alert, text and accent colours until the
        // first wallpaper palette is available. Slot numbers stay stable.
        const defaults = ["#e60000","#8fa3b8","#ffa62b","#4fa3ae","#3a4a63","#c9d1db"]
        for (let i=1; i<=6; ++i) {
            const value = scheme?.colors?.["color"+i]
            result.push(String(tone(/^#[a-f0-9]{6}$/i.test(value || "") ? value : defaults[i-1])))
        }
        return result
    }
    function tuning(data) {
        const level = (key,defaultValue,limit) => Number.isInteger(data?.[key]) && data[key] >= 0 && data[key] <= limit
            ? data[key] : defaultValue
        return {saturation:level("saturation",100,200),minimum:level("minimum",0,100),
            red:level("red",100,150),green:level("green",100,150),blue:level("blue",100,150)}
    }
    readonly property var lightCalibration: tuning(values.lightCalibration)
    readonly property string lightTempo: ["soft","normal","fast"].includes(values.lightTempo) ? values.lightTempo : "normal"
    readonly property int lightBrightness: Number.isInteger(values.lightBrightness)
        && values.lightBrightness >= 10 && values.lightBrightness <= 100 ? values.lightBrightness : 80
    readonly property bool memoryTracking: settingsLoaded && !maximumSaving && values.memoryTracking === true
    readonly property bool backgroundTracking: settingsLoaded && values.backgroundTracking === true
    readonly property bool thermalMonitoring: settingsLoaded && values.thermalMonitoring === true
    readonly property bool thermalAlerts: thermalMonitoring && values.thermalAlerts !== false
    function heatLimit(type) {
        const v = values[type === "ssd" ? "ssdLimit" : "gpuLimit"]
        return Number.isInteger(v) && v >= 40 && v <= 110 ? v : (type === "ssd" ? 70 : 85)
    }
    readonly property bool activityTracking: settingsLoaded && values.activityTracking === true
    readonly property var refreshPlan: {
        const plan = values.refreshPlan
        return settingsLoaded && plan && /^(eDP|LVDS|DSI)-[0-9-]+$/.test(plan.name)
            && [plan.width,plan.height,plan.battery,plan.ac].every(n => Number.isInteger(n) && n>0)
            ? plan : null
    }
    readonly property bool healthHistory: settingsLoaded && values.healthHistory === true
    // Transient, fixed event keys only. Never journal titles, commands or paths.
    signal interaction(string key)
    readonly property var stallNames: ({
        wallpaper:label("Смена обоев","Wallpaper change"), palette:label("Смена палитры","Palette change"),
        settings:label("Настройки","Settings"), launcher:label("Лаунчер","Launcher"),
        chooser:label("Выбор обоев","Wallpaper picker"), calendar:label("Календарь","Calendar"),
        battery:label("Батарея","Battery"), wifi:"Wi-Fi", bluetooth:"Bluetooth",
        power:label("Питание","Power"), notify:label("Уведомления","Notifications"),
        audio:label("Микшер","Mixer"), media:label("Плеер","Media"),
        system:label("Статистика","Statistics"), capture:label("Приватность","Privacy"),
        tools:label("Инструменты","Tools")
    })
    function validStall(row) {
        return Array.isArray(row) && (row.length === 4 || (row.length === 6 && typeof row[4] === "string"
            && Object.prototype.hasOwnProperty.call(stallNames,row[4]) && Number.isFinite(row[5])
            && row[5] >= 0 && row[5] <= 6500)) && row.slice(0,4).every(Number.isFinite)
            && row[1] >= 0 && row[1] <= 5000
    }
    readonly property bool stallLogging: settingsLoaded && values.stallLogging === true
    readonly property int stallThreshold: [40,80,160].includes(values.stallThreshold) ? values.stallThreshold : 80
    readonly property bool batteryHistory: settingsLoaded && values.batteryHistory === true
    readonly property bool systemScan: asciiEnabled && values.systemScan === true
    readonly property bool edgeWave: asciiEnabled && desktopWidgetsEnabled && !savingPower && values.edgeWave === true
    readonly property bool pingEnabled: settingsLoaded && values.pingEnabled === true
    readonly property string pingHost: ["1.1.1.1", "8.8.8.8", "9.9.9.9"].includes(values.pingHost)
        ? values.pingHost : "1.1.1.1"
    readonly property real panelShade: [0.12,0.22,0.35].includes(values.panelShade) ? values.panelShade : 0
    readonly property bool customBorders: settingsLoaded && values.customBorders === true
    readonly property int borderWidth: Number.isInteger(values.borderWidth)
        && values.borderWidth >= 0 && values.borderWidth <= 12 ? values.borderWidth : 4
    readonly property real borderOpacity: [0.25,0.5,0.75,1].includes(values.borderOpacity) ? values.borderOpacity : 1
    readonly property string borderCorners: ["square","cross"].includes(values.borderCorners) ? values.borderCorners : ""
    function borderColor(key) {
        const v = values[key]
        return typeof v === "string" && /^#[0-9a-f]{6}$/i.test(v) ? v : ""
    }
    readonly property bool adaptivePalette: settingsLoaded && values.adaptivePalette === true
    property date localTime: new Date()
    readonly property Timer paletteClock: Timer {
        interval: 60000
        running: prefs.adaptivePalette
        repeat: true
        triggeredOnStart: true
        onTriggered: prefs.localTime = new Date()
    }
    // Smooth the two transitions and leave the original daytime colors intact.
    function warmthAt(hour) {
        const t = Math.max(0, Math.min(1, hour < 12 ? (9-hour)/3 : (hour-18)/4))
        return t*t*(3-2*t)
    }
    readonly property real warmth: adaptivePalette ? warmthAt(localTime.getHours() + localTime.getMinutes()/60) : 0
    function tone(c: color): color {
        const t = warmth
        if (!t) return c
        return Qt.rgba(c.r + (0.065 - 0.09*c.r)*t, c.g*(1-0.11*t), c.b*(1-0.24*t), c.a)
    }
    readonly property var powerNames: ({
        performance: label("Производительность", "Performance"), balanced: label("Баланс", "Balanced"),
        eco: label("Экономия", "Power saving"), ultra: label("Сильная экономия", "Deep saving"),
        maximum: label("Максимальная экономия", "Maximum saving")
    })
    readonly property var powerModes: Object.keys(powerNames)
    readonly property string powerMode: powerModes.includes(values.powerMode) ? values.powerMode : "balanced"
    readonly property bool maximumSaving: powerMode === "maximum"
    readonly property bool ultraSaving: maximumSaving || powerMode === "ultra"
    readonly property bool desktopWidgetsEnabled: Parts.has("widgets") && !minimalBar && !ultraSaving
    readonly property bool savingPower: ultraSaving || powerMode === "eco"
    function interval(normal, panel) {
        if (ultraSaving) return Math.max(normal, panel ? 5 : 60)
        if (savingPower) return Math.max(normal, panel ? 3 : 30)
        if (powerMode === "performance") return panel ? 1 : Math.min(normal, 2)
        return normal
    }
    property string message: ""
    // The editor selection is local to Control. A new screen inherits the global
    // layout until the first edit, which takes a complete snapshot of its zones.
    property string editorOutput: ""
    readonly property var monitorWidgets: values.monitorWidgets && typeof values.monitorWidgets === "object"
        && !Array.isArray(values.monitorWidgets) ? values.monitorWidgets : ({})
    readonly property string batteryTarget: typeof values.batteryTarget === "string"
        && /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(values.batteryTarget) ? values.batteryTarget : "18:00"
    readonly property bool pauseCovered: values.pauseCovered === true && desktopWidgetsEnabled
    property var coveredOutputs: []
    readonly property var uncoveredScreens: Quickshell.screens.filter(s => !coveredOutputs.includes(s.name))
    readonly property var windowRules: Array.isArray(values.windowRules) ? values.windowRules.filter(rule =>
        rule && typeof rule.app === "string" && rule.app.trim() && rule.app.length <= 255
        && !/[\u0000-\u001f\u007f]/.test(rule.app)
        && Number.isInteger(rule.tag) && rule.tag >= 1 && rule.tag <= 9
        && typeof rule.output === "string" && /^[a-zA-Z0-9_.-]{0,96}$/.test(rule.output)).slice(0,96) : []
    function hasLayout(output) {
        return !!output && Object.prototype.hasOwnProperty.call(monitorWidgets,output)
            && !!monitorWidgets[output] && typeof monitorWidgets[output] === "object"
    }
    function layout(output) { return hasLayout(output) ? monitorWidgets[output] : values }
    function position(item, output = editorOutput) { return zoneOf(item,layout(output)) }
    function zoneOf(item, current) {
        const n = current[item[0]]
        return Number.isInteger(n) && n >= 0 && n <= 4 ? n : item[2]
    }
    readonly property var widgetZones: zonesFor(editorOutput)
    function zonesFor(output) {
        const current = layout(output)
        const groups = [[],[],[],[],[]]
        const placed = new Set()
        // Keep the first known occurrence, then append unlisted widgets in
        // catalog order. An older profile can contain unknown or duplicate IDs.
        if (Array.isArray(current.widgetOrder)) {
            for (const key of current.widgetOrder) {
                const item = widgetByKey.get(key)
                if (!item || placed.has(key)) continue
                groups[zoneOf(item,current)].push(item)
                placed.add(key)
            }
        }
        for (const item of catalog) {
            if (!placed.has(item[0])) groups[zoneOf(item,current)].push(item)
        }
        return groups
    }
    function placeWidget(key, zone, insertion) {
        const groups = widgetZones.map(items => items.map(item => item[0]))
        const from = groups.findIndex(items => items.includes(key))
        if (from < 0 || !groups[zone]) return
        const index = groups[from].indexOf(key)
        groups[from].splice(index, 1)
        if (from === zone && index < insertion) insertion--
        if (from === zone && index === insertion) return
        groups[zone].splice(insertion, 0, key)
        const order = groups.reduce((all, group) => all.concat(group), [])
        if (!editorOutput) {
            saveValues({[key]: zone, widgetOrder: order})
            return
        }
        const snapshot = {widgetOrder: order}
        groups.forEach((keys,index) => { for (const id of keys) snapshot[id] = index })
        save("monitorWidgets",Object.assign({},monitorWidgets,{[editorOutput]:snapshot}))
    }
    function resetWidgets() {
        if (editorOutput) {
            const next = Object.assign({},monitorWidgets)
            delete next[editorOutput]
            save("monitorWidgets",next)
            return
        }
        const defaults = {widgetOrder: []}
        for (const item of catalog) defaults[item[0]] = item[2]
        saveValues(defaults)
    }
    function widgetAllowed(key) {
        if (key === "inbox" && !Parts.has("notifications")) return false
        if (presenting && ["activity","processes","events","inbox","nowPlaying","music","wifi","tags",
                           "artCover","artWeather","topology","lifetime"].includes(key)) return false
        return settingsLoaded && desktopWidgetsEnabled && (asciiEnabled || !isAsciiWidget(key))
    }
    // A shared index for telemetry, audio and the other data sources.
    // Keep locked desktops laid out for a smooth return, but stop their feeds.
    property bool sessionLocked: false
    readonly property var activeWidgets: {
        const active = new Set()
        if (!settingsLoaded || !desktopWidgetsEnabled || sessionLocked) return active
        for (const screen of uncoveredScreens) {
            const current = layout(screen.name)
            for (const item of catalog) {
                const key = item[0]
                if (!active.has(key) && zoneOf(item,current) && widgetAllowed(key)) active.add(key)
            }
        }
        return active
    }
    function enabled(key) { return activeWidgets.has(key) }
    readonly property string defaultFont: "JetBrainsMono Nerd Font Mono"
    readonly property string chosenFont: typeof values.interfaceFont === "string" && values.interfaceFont
        ? values.interfaceFont : defaultFont
    readonly property FontInfo chosenFace: FontInfo { font.family: prefs.chosenFont }
    // FontInfo may return a canonical name for an installed alias.
    readonly property string interfaceFont: chosenFont === defaultFont || chosenFace.family === chosenFont
        || Qt.fontFamilies().includes(chosenFont) ? chosenFont : defaultFont
    readonly property string accent: /^#[a-f0-9]{6}$/i.test(values.accent || "") ? values.accent : ""
    readonly property real opacity: [0.6,0.8,1].includes(values.opacity) ? values.opacity : 0.8
    onLanguageChanged: Qt.uiLanguage = language
    Component.onCompleted: {
        storage.reload()
        Qt.uiLanguage = language
    }
    // FileView can notify on our own atomic write and on a manual reload.
    // Do not invalidate all value bindings twice for the same file.
    property string loadedText: ""
    property var changeGuard: null
    function save(key, value) { saveValues({[key]: value}) }
    function saveValues(changes) {
        if (changeGuard && changeGuard.submit(changes)) return
        storage.reload()
        const original = storage.text() || "{}"
        let next
        try {
            next = JSON.parse(original)
            if (!next || typeof next !== "object" || Array.isArray(next)) throw new Error()
        } catch (error) {
            message = label("Не удалось прочитать настройки", "Could not read settings")
            return
        }
        const changed = Object.keys(changes).some(key => next[key] !== changes[key])
        if (!changed) return
        Object.assign(next, changes)
        const serialized = JSON.stringify(next, null, 2)
        if (serialized === original) return
        loadedText = serialized
        storage.setText(serialized)
        values = next
    }
    readonly property FileView storage: FileView {
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/kiroshi-control.json"
        blockAllReads: true
        blockWrites: true
        atomicWrites: true
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoadFailed: { prefs.loadedText = ""; prefs.settingsLoaded = true }
        onLoaded: {
            const raw = text()
            if (raw && raw === prefs.loadedText) return
            try {
                const data = JSON.parse(raw)
                if (data && typeof data === "object" && !Array.isArray(data)) {
                    if (prefs.stallLogging && JSON.stringify(prefs.values) !== JSON.stringify(data))
                        prefs.interaction("settings")
                    prefs.loadedText = raw
                    prefs.values = data
                }
            } catch(e) { prefs.message = prefs.label("Не удалось прочитать настройки", "Could not read settings") }
            prefs.settingsLoaded = true
        }
        onSaveFailed: {
            prefs.loadedText = ""
            prefs.message = prefs.label("Не удалось записать настройки", "Could not save settings")
        }
        onSaved: prefs.message = ""
    }
}
