"""Map documented TOML names to the existing runtime preference keys."""
import json
import re
import tomllib

from .common import PROFILE, tr
from .validation import BAR_MODULES, GROUPS, WIDGETS, validate

# Module templates live with the respective module. These names are the only
# settings that may reach the shared runtime file. In particular, no commands,
# trial state or arbitrary keys are accepted.
FIELDS = {
    "common": dict(language="language", font="interfaceFont", accent="accent", opacity="opacity",
                   adaptive_palette="adaptivePalette", auto_presentation="autoPresentation",
                   ascii=dict(enabled="asciiEnabled", shell="asciiShell", artwork="asciiArtwork",
                              web_covers="asciiWebCovers", low_battery="asciiLowBattery", custom="asciiCustom",
                              symbols="asciiSymbols", density="asciiDensity", speed="asciiSpeed", color="asciiColor"),
                   borders=dict(enabled="customBorders", width="borderWidth", opacity="borderOpacity",
                                active="borderActive", inactive="borderInactive", corners="borderCorners")),
    "bar": dict(position="barEdge", style="barStyle", frame="barFrame", auto_hide="autoHideBar",
                minimal="minimalBar", height="barHeight", gap="barGap", background="barBackground",
                brand="barBrand", clock_format="barClockFormat", conditional="conditionalModules",
                padding="barPadding", media_width="barMediaWidth", hide_delay_ms="barHideDelay",
                privacy_indicator="privacyIndicator", mouse="barMouse"),
    "widgets": dict(pause_covered="pauseCovered", edge_wave="edgeWave", weather_city="weatherCity"),
    "panels": dict(width="panelWidth", animations="panelAnimations", style="panelStyle", speed="panelSpeed", shade="panelShade",
                   ascii_power="asciiPower", contents="panelContents"),
    "services": dict(power_mode="powerMode", pause_headphones="pauseHeadphones", prevent_idle="preventIdle",
                     battery_history="batteryHistory", battery_target="batteryTarget", health_history="healthHistory",
                     process_sort="processSort", activity_tracking="activityTracking", memory_tracking="memoryTracking",
                     background_tracking="backgroundTracking", stall_logging="stallLogging", stall_threshold="stallThreshold",
                     ping="pingEnabled", ping_host="pingHost", refresh_seconds="telemetryInterval",
                     panel_refresh_seconds="telemetryPanelInterval",
                     temperature=dict(enabled="thermalMonitoring", alerts="thermalAlerts",
                                      ssd_limit="ssdLimit", gpu_limit="gpuLimit")),
    "launcher": dict(ascii="asciiLauncher", width="launcherWidth", rows="launcherRows", row_height="launcherRowHeight"),
    "notifications": dict(ascii="asciiNotifications", toast_seconds="toastSeconds", history_minutes="historyMinutes",
                          width="toastWidth", max_visible="toastMax", sound_volume="toastVolume",
                          overflow_limit="overflowLimit", overflow_seconds="overflowSeconds"),
    "wallpapers": dict(rotate="rotateWallpaper", rotate_minutes="rotateMinutes", ascii="asciiWallpaper",
                       style="asciiWallpaperStyle", size="asciiWallpaperSize", transition="asciiTransition",
                       repel="asciiRepel", music="asciiMusic", clock="asciiClock"),
    "lighting": dict(enabled="keyboardLight", source="lightStyle", output="lightOutput",
                     all_keyboards="lightAllKeyboards", openrgb="lightUseOpenRGB", start_server="lightServer",
                     brighten="lightBrighten", brightness="lightBrightness", tempo="lightTempo",
                     palette_slot="lightSlot", notifications="lightNotifications", layout="lightLayout",
                     calibration="lightCalibration"),
    "captions": dict(language="captionLanguage", target="captionTarget", position="captionPosition",
                     size="captionSize", output="captionOutput"),
    "tools": dict(remember_layout="rememberLayout", restore_workspace="restoreWorkspace", window_rules="windowRules"),
    "osd": dict(volume="asciiVolume", brightness="asciiBrightness", duration_ms="osdDuration",
                boot="asciiBoot", system_scan="systemScan"),
    "lock": dict(sleep_on_lid="sleepOnLid", ascii_mark="asciiLockMark", ascii_photo="asciiPhoto"),
}

EXTRA_SWITCHES = set(("activityTracking memoryTracking backgroundTracking stallLogging pingEnabled thermalMonitoring "
                      "keyboardLight lightAllKeyboards lightUseOpenRGB lightServer restoreWorkspace sleepOnLid asciiPhoto").split())
RANGES = {"barGap": (-1, 48), "barPadding": (0, 96), "barMediaWidth": (64, 800), "barHideDelay": (0, 3000),
          "panelWidth": (340, 900), "toastWidth": (260, 900), "toastMax": (1, 10), "toastVolume": (0, 100),
          "launcherWidth": (360, 1400), "launcherRows": (1, 20), "launcherRowHeight": (24, 64),
          "telemetryInterval": (1, 300), "telemetryPanelInterval": (1, 60),
          "rotateMinutes": (1, 1440), "historyMinutes": (1, 1440),
          "overflowSeconds": (1, 3600), "toastSeconds": (1, 60), "overflowLimit": (1, 60), "osdDuration": (200, 10000)}
GROUP = {key: group for group, keys in GROUPS.items() for key in keys}
BAR = ("left", "center", "right")
CORNERS = ("top_left", "top_right", "bottom_left", "bottom_right")
CALIBRATION = dict(saturation=100, minimum=0, red=100, green=100, blue=100)


def valid(key, value):
    if key in EXTRA_SWITCHES:
        return type(value) is bool
    if key in RANGES:
        low, high = RANGES[key]
        return type(value) is int and low <= value <= high
    if key == "barHeight":
        return type(value) is int and (value == 0 or 24 <= value <= 96)
    if key == "stallThreshold":
        return type(value) is int and value in (40, 80, 160)
    if key == "barBackground":
        return isinstance(value, str) and re.fullmatch("#[0-9a-fA-F]{6}", value)
    if key in ("barBrand", "barClockFormat"):
        return isinstance(value, str) and len(value) <= 64 and value.isprintable() and "<" not in value
    if key in ("lightOutput", "captionOutput"):
        return isinstance(value, str) and re.fullmatch(r"[\w.-]{0,96}", value)
    if key == "conditionalModules" and isinstance(value, list) and len(value) != len(set(map(str, value))):
        return False
    if key not in GROUP:
        return False
    try:
        validate({GROUP[key]: {key: value}})
    except (TypeError, ValueError):
        return False
    return True


def layout(groups, bar=False):
    names, allowed = (BAR, BAR_MODULES) if bar else (CORNERS, WIDGETS)
    if not isinstance(groups, dict) or groups.keys() - set(names):
        raise ValueError("layout " + tr("ожидаются поля", "expected fields") + " " + ", ".join(names))
    seen, order, rows = set(), [], []
    for zone in names:
        ids = groups.get(zone, [])
        if not isinstance(ids, list):
            raise ValueError(f"layout.{zone} " + tr("нужен список", "expected a list"))
        for item in ids:
            if not isinstance(item, str) or item not in allowed:
                raise ValueError(f"layout.{zone} " + tr("неизвестное имя", "unknown ID") + f" {item!r}")
            if item in seen:
                raise ValueError(f"layout.{zone} " + tr("повтор", "duplicate") + f" {item}")
            seen.add(item)
            order.append(item)
        rows.append(ids)
    if bar:
        return dict(barGroups=rows + [sorted(allowed - seen)])
    values = dict.fromkeys(sorted(allowed), 0)
    for i, ids in enumerate(rows, 1):
        values.update(dict.fromkeys(ids, i))
    return dict(values, widgetOrder=order)


def parse(name, text):
    data = tomllib.loads(text)
    values = {}
    if name in ("bar", "widgets") and "layout" in data:
        values.update(layout(data.pop("layout"), bar=name == "bar"))
    if name == "widgets" and "monitors" in data:
        monitors = data.pop("monitors")
        if not isinstance(monitors, dict) or len(monitors) > 96:
            raise ValueError("monitors " + tr("нужна таблица", "expected a table"))
        values["monitorWidgets"] = {output: layout(row) for output, row in monitors.items()}
        if not valid("monitorWidgets", values["monitorWidgets"]):
            raise ValueError(tr("Неверное имя экрана в monitors", "Invalid output name in monitors"))
    if name == "lighting" and isinstance(data.get("calibration"), dict):
        data["calibration"] = CALIBRATION | data["calibration"]

    def convert(section, mapping, prefix=""):
        for field, value in section.items():
            key = mapping.get(field)
            if key is None:
                raise ValueError(tr("Неизвестное поле", "Unknown option") + f" {prefix}{field}")
            if isinstance(key, dict):
                if not isinstance(value, dict):
                    raise ValueError(f"{prefix}{field} " + tr("нужна таблица", "expected a table"))
                convert(value, key, prefix + field + ".")
            elif valid(key, value):
                values[key] = value
            else:
                raise ValueError(tr("Недопустимое значение", "Invalid value") + f" {prefix}{field} = {value!r}")

    convert(data, FIELDS[name])
    return values


def render_value(value):
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{quoted(k)} = {render_value(v)}" for k, v in value.items()) + " }"
    if isinstance(value, list):
        return "[" + ", ".join(map(render_value, value)) + "]"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def quoted(key):
    return key if re.fullmatch(r"[A-Za-z0-9_-]+", key) else render_value(key)


def placed(name, values, default):
    if name == "bar":
        groups = values.get("barGroups")
        if not valid("barGroups", groups):
            return default
        seen = {item for row in groups for item in row}
        return {zone: [key for key in row if key in BAR_MODULES] + [k for k in default[zone] if k not in seen]
                for zone, row in zip(BAR, groups)}
    order = values.get("widgetOrder", [])
    result = {zone: [] for zone in CORNERS}
    defaults = layout(default)
    for key in dict.fromkeys((order if valid("widgetOrder", order) else []) +
                             defaults["widgetOrder"] + sorted(WIDGETS)):
        position = values.get(key)
        if not valid(key, position):
            position = defaults[key]
        if position:
            result[CORNERS[position - 1]].append(key)
    return result


def render(name, prefs, folder=PROFILE):
    """Seed one annotated template with current settings without touching the original."""
    template = (folder / "defaults" / (name + ".toml")).read_text(encoding="utf-8")
    defaults = tomllib.loads(template)

    def project(data, mapping):
        out = {}
        for field, key in mapping.items():
            if isinstance(key, dict):
                out[field] = project(data[field], key)
            else:
                value = prefs.get(key)
                if value is None and key == "panelStyle" and prefs.get("asciiPanels") is False:
                    value = "slide"
                if value is None and key == "lightAllKeyboards":
                    value = prefs.get("lightHi75")
                out[field] = value if valid(key, value) else data[field]
        return out

    effective = project(defaults, FIELDS[name])
    if name in ("bar", "widgets"):
        effective["layout"] = placed(name, prefs, defaults["layout"])
    if name == "widgets":
        monitors = prefs.get("monitorWidgets")
        effective["monitors"] = {out: placed(name, row, defaults["layout"]) for out, row in monitors.items()} \
            if valid("monitorWidgets", monitors) else {}

    # Only write into pristine templates. Existing user files may use multi-line
    # arrays, custom comments or dotted syntax and are never reformatted.
    lines, section = [], effective
    source = iter(template.splitlines())
    for line in source:
        if line.startswith("["):
            section = effective[line[1:-1]]
            lines.append(line)
            if line in ("[mouse]", "[contents]", "[monitors]"):
                lines.extend(f"{quoted(key)} = {render_value(value)}" for key, value in section.items())
            continue
        if line and not line.startswith("#"):
            field = line.split(" = ", 1)[0]
            comment = re.search(r"  +#", line)
            value = section[field]
            if line.endswith("= ["):
                for continuation in source:
                    if continuation == "]":
                        break
            base = f"{field} = {render_value(value)}"
            if isinstance(value, list) and len(base) > 90:
                lines.append(f"{field} = [")
                step = 1 if isinstance(value[0], dict) else 5
                for index in range(0, len(value), step):
                    lines.append("    " + ", ".join(map(render_value, value[index:index + step])) + ",")
                lines.append("]")
                continue
            line = base if not comment else base.ljust(max(32, len(base) + 2)) + line[comment.end() - 1:]
        lines.append(line)
    result = "\n".join(lines) + "\n"
    parse(name, result)
    return result
