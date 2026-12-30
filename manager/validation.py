"""Shared types for user preferences, backups and hand-written TOML."""
import os
import re

ASCII_SWITCHES = ("asciiEnabled asciiShell asciiVolume asciiBrightness asciiPanels asciiNotifications "
                  "asciiLauncher asciiPower asciiArtwork asciiWebCovers asciiRepel asciiMusic asciiClock asciiTransition asciiBoot asciiLowBattery asciiCustom asciiLockMark").split()
WALLPAPER_STYLES = ("classic", "block", "braille", "matrix", "eye", "glitch", "hex",
                    "lines", "petscii", "flow", "stars", "teletext")
SWITCHES = ("thermalAlerts healthHistory rememberLayout privacyIndicator autoPresentation panelAnimations adaptivePalette customBorders systemScan edgeWave batteryHistory "
            "preventIdle minimalBar autoHideBar rotateWallpaper asciiWallpaper pauseCovered pauseHeadphones safeSettings lightBrighten lightNotifications lightLayout").split()
GROUPS = {
    "widgets": ("cpu packets ram radar heat disk tags moon music events battery wifi updates dayClock week "
                "storage swatches nowPlaying uptime inbox yearDots widgetOrder artSpectrum artWeather "
                "artPlanet artAquarium artTree artCover artSigil activity processes ioMap latency topology lifetime monitorWidgets pauseCovered").split(),
    "ascii": ASCII_SWITCHES + ["asciiSymbols", "asciiDensity", "asciiSpeed", "asciiColor", "weatherCity", "systemScan", "edgeWave"],
    "appearance": ["lightBrightness", "lightBrighten", "lightStyle", "lightTempo", "lightSlot", "lightCalibration", "lightNotifications", "lightLayout",
                   "captionLanguage", "captionTarget", "captionPosition", "captionSize",
                   "panelContents", "panelAnimations", "panelStyle", "panelSpeed", "interfaceFont", "accent", "opacity", "language", "minimalBar", "barGroups", "barMouse", "barEdge", "barStyle", "barFrame", "conditionalModules", "autoHideBar", "rotateWallpaper",
                   "asciiWallpaper", "asciiWallpaperStyle", "asciiWallpaperSize", "panelShade", "adaptivePalette",
                   "customBorders", "borderWidth", "borderOpacity", "borderActive", "borderInactive",
                   "borderCorners", "pingHost", "processSort", "rememberLayout", "privacyIndicator", "autoPresentation", "windowRules", "pauseHeadphones", "safeSettings"],
    "power": ["powerMode", "preventIdle", "batteryHistory", "healthHistory", "batteryTarget", "thermalAlerts", "ssdLimit", "gpuLimit"],
}
SECTIONS = {*GROUPS, "notifications"}
WIDGETS = set(GROUPS["widgets"]) - {"widgetOrder", "monitorWidgets", "pauseCovered"}


BAR_MODULES = set(("brand tags title media volume mic cpu mem battery tray layout wifi bluetooth notifications "
                   "privacy timer clock wallpaper power cursor updates mouseBattery").split())
BAR_ACTIONS = set(("off launcher calendar notifications dnd audio up down mute mic play previous next media "
                   "wifi bluetooth layout system battery capture timer wallpaper random minimal power control").split())


# IDs and required blocks mirror PanelCatalog.js. No labels or commands
# from a backup are ever evaluated by a panel.
PANEL_BLOCKS = {
    "power": ("header minimal privacy idle actions", "actions"),
    "actions": ("lock screenshot logout suspend reboot shutdown", "lock"),
    "battery": ("charge profile rate time forecast health capacity history", "charge"),
    "calendar": ("header week days today", "days"),
    "notifications": ("header count list footer", "list"),
    "wifi": ("header status list footer", "header"),
    "bluetooth": ("header status list footer", "header"),
    "system": ("header labels list footer", "list"),
    "wallpaper": ("header gallery palette footer", "gallery"),
    "capture": ("header list footer", "list"),
    "audio": ("header volume list", "header list"),
    "media": ("art title artist seek controls", "title"),
}


def panel_contents(value):
    if not isinstance(value, dict):
        return False
    for panel, config in value.items():
        if panel not in PANEL_BLOCKS or not isinstance(config, dict) or set(config) - {"order", "hidden", "compact"}:
            return False
        blocks, required = (set(row.split()) for row in PANEL_BLOCKS[panel])
        for key in ("order", "hidden"):
            keys = config.get(key, [])
            if (not isinstance(keys, list) or len(keys) > len(blocks)
                    or not all(isinstance(item, str) and item in blocks for item in keys)
                    or len(set(keys)) != len(keys) or (key == "hidden" and required.intersection(keys))):
                return False
        if not isinstance(config.get("compact", False), bool):
            return False
    return True


def mouse_actions(value):
    return (isinstance(value, dict) and all(
        key in BAR_MODULES and isinstance(row, dict)
        and all(button in {"left", "right", "middle", "up", "down"}
                and isinstance(action, str) and action in BAR_ACTIONS for button, action in row.items())
        for key, row in value.items()))


def widget_order(value):
    return (isinstance(value, list) and all(isinstance(item, str) and item in WIDGETS for item in value)
            and len(set(value)) == len(value))


def monitor_layouts(value):
    return (isinstance(value, dict) and len(value) <= 96
            and all(re.fullmatch(r"[\w.-]{1,96}", screen) and screen != "__proto__"
                    and isinstance(layout, dict) and all(
                        widget_order(v) if k == "widgetOrder" else k in WIDGETS and type(v) is int and 0 <= v <= 4
                        for k, v in layout.items()) for screen, layout in value.items()))


def window_rules(value):
    return (isinstance(value, list) and len(value) <= 96
            and all(isinstance(rule, dict) and set(rule) == {"app", "tag", "output"}
                    and isinstance(rule["app"], str) and 1 <= len(rule["app"]) <= 255
                    and rule["app"].strip() and rule["app"].isprintable()
                    and type(rule["tag"]) is int and 1 <= rule["tag"] <= 9
                    and isinstance(rule["output"], str) and re.fullmatch(r"[a-zA-Z0-9_.-]{0,96}", rule["output"])
                    for rule in value)
            and len({rule["app"] for rule in value}) == len(value))


def label(ru, en):
    return en if os.environ.get("KIROSHI_LANGUAGE") == "en" else ru


def validate(sections):
    if not isinstance(sections, dict) or not sections or sections.keys() - SECTIONS:
        raise ValueError(label("Неизвестные разделы копии", "Unknown backup sections"))
    for group, entries in sections.items():
        if not isinstance(entries, dict):
            raise ValueError(label("Повреждён раздел ", "Damaged section: ") + group)
        for key, value in entries.items():
            if group == "notifications":
                ok = key.startswith(("name:", "desktop:", "tray:")) and value in ("silent", "history", "sound")
            elif key not in GROUPS[group]:
                ok = False
            elif key == "widgetOrder":
                ok = widget_order(value)
            elif key == "monitorWidgets":
                ok = monitor_layouts(value)
            elif key == "windowRules":
                ok = window_rules(value)
            elif key in {"ssdLimit", "gpuLimit"}:
                ok = type(value) is int and 40 <= value <= 110
            elif key == "batteryTarget":
                ok = isinstance(value, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value)
            elif key == "pauseCovered":
                ok = type(value) is bool
            elif group == "widgets":
                ok = type(value) is int and 0 <= value <= 4
            elif key == "conditionalModules":
                ok = isinstance(value, list) and all(item in ("battery", "mic", "updates") for item in value)
            elif key == "captionLanguage":
                ok = value in "auto en ru de es fr it pt uk pl tr ja ko zh ar hi nl cs sv fi".split()
            elif key == "captionTarget":
                ok = value in ("ru", "en", "original")
            elif key == "captionPosition":
                ok = value in ("top", "bottom", "hud")
            elif key == "captionSize":
                ok = type(value) is int and value in (16, 20, 24, 28, 34)
            elif key == "lightStyle":
                ok = value in ("dominant", "average", "palette", "wallpaper")
            elif key == "lightSlot":
                ok = type(value) is int and 0 <= value <= 6
            elif key == "lightCalibration":
                limits = dict(saturation=200, minimum=100, red=150, green=150, blue=150)
                ok = (isinstance(value, dict) and value.keys() == limits.keys()
                      and all(type(v) is int and 0 <= v <= limits[k] for k, v in value.items()))
            elif key == "lightBrightness":
                ok = type(value) is int and 10 <= value <= 100
            elif key == "lightTempo":
                ok = value in ("soft", "normal", "fast")
            elif key == "panelContents":
                ok = panel_contents(value)
            elif key == "panelShade":
                ok = type(value) in (int, float) and value in (0, 0.12, 0.22, 0.35)
            elif key == "borderWidth":
                ok = type(value) is int and 0 <= value <= 12
            elif key == "borderOpacity":
                ok = type(value) in (int, float) and value in (0.25, 0.5, 0.75, 1)
            elif key == "borderCorners":
                ok = value in ("", "square", "cross")
            elif key == "processSort":
                ok = value in ("cpu", "mem")
            elif key == "pingHost":
                ok = value in ("1.1.1.1", "8.8.8.8", "9.9.9.9")
            elif key == "panelStyle":
                ok = value in ("ascii", "slide", "side", "fade", "zoom", "unfold")
            elif key == "panelSpeed":
                ok = type(value) in (float, int) and 0.5 <= value <= 3
            elif key == "barEdge":
                ok = value in ("top", "bottom")
            elif key == "barFrame":
                ok = value in ("flat", "outline", "rounded")
            elif key == "barStyle":
                ok = value in ("compact", "classic", "spacious")
            elif key == "barMouse":
                ok = mouse_actions(value)
            elif key == "barGroups":
                ok = (isinstance(value, list) and len(value) == 4
                      and all(isinstance(group, list) and all(isinstance(item, str) for item in group)
                              for group in value))
                if ok:
                    items = [item for group in value for item in group]
                    ok = len(items) == len(set(items))
            elif key in ASCII_SWITCHES or key in SWITCHES:
                ok = type(value) is bool
            elif key == "asciiWallpaperStyle":
                ok = value in WALLPAPER_STYLES
            elif key == "asciiWallpaperSize":
                ok = value in ("fine", "normal", "large")
            elif key == "asciiSymbols":
                ok = isinstance(value, str) and bool(re.fullmatch(
                    r"[\x21-\x7e\u00a1-\u02ff\u0370-\u052f\u2190-\u22ff\u2500-\u28ff]{3,24}", value))
            elif key in ("asciiDensity", "asciiSpeed"):
                choices = (0.75, 1, 1.25) if key == "asciiDensity" else (0.5, 1, 1.5, 2)
                ok = type(value) in (float, int) and value in choices
            elif key == "weatherCity":
                ok = isinstance(value, str) and len(value) <= 80 and all(c.isprintable() for c in value)
            elif key == "interfaceFont":
                ok = isinstance(value, str) and len(value) <= 512 and not any(ord(c) < 32 for c in value)
            elif key == "language":
                ok = value in ("ru", "en")
            elif key == "opacity":
                ok = type(value) in (int, float) and value in (0.6, 0.8, 1)
            elif key in ("accent", "asciiColor", "borderActive", "borderInactive"):
                ok = isinstance(value, str) and (value == "" or re.fullmatch(r"#[0-9a-fA-F]{6}", value))
            else:
                ok = key == "powerMode" and value in ("maximum", "ultra", "eco", "balanced", "performance")
            if not ok:
                raise ValueError(label("Недопустимое значение в разделе ", "Invalid value in section: ") + group)
