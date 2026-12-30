"""Apply the two normal window borders from the selected Revelation palette."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SETTING = re.compile(
    r"^([ \t]*)(focus_color|border_color)([ \t]*=[ \t]*)0x([0-9a-fA-F]{8})([ \t]*(?:#.*)?)$",
    re.MULTILINE,
)


def rgb(value):
    return tuple(bytes.fromhex(value.removeprefix("#")))


def chroma(value):
    channels = rgb(value)
    return max(channels) - min(channels)


def borders(theme, preset, template):
    colors = theme["colors"]
    focus = colors["color4"].lstrip("#")
    inactive = colors["color8"].lstrip("#")
    values = {"focus_color": focus + "ff", "border_color": inactive + "ff"}
    if preset.startswith("custom:"):
        values["focus_color"] = theme["ui"]["accent"][1:] + "ff"
        return values
    for match in SETTING.finditer(template):
        values[match[2]] = match[4].lower()

    # Only adjust Auto's standard pywal mappings when the accent is nearly gray.
    if preset == "Auto" and values["focus_color"][:6] == focus.lower() and chroma(focus) < 32:
        accent = max((colors[f"color{i}"] for i in range(1, 7)), key=chroma)
        if chroma(accent) >= 48:
            values["focus_color"] = accent[1:] + values["focus_color"][6:]
            if values["border_color"][:6] == inactive.lower():
                bg = rgb(theme["special"]["background"])
                muted = bytes(round(a * 0.55 + b * 0.45) for a, b in zip(rgb(accent), bg))
                values["border_color"] = muted.hex() + values["border_color"][6:]
    return values


def settings():
    config = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
    try:
        data = json.loads((config / "kiroshi-control.json").read_text())
    except (OSError, ValueError):
        data = {}
    return config, data if isinstance(data, dict) else {}


def native_width(directory):
    session = directory / "kiroshi-mango/config.conf"
    filename = Path(os.getenv("KIROSHI_MANGO_CONFIG") or (
        session if session.is_file() else directory / "mango/config.conf")).expanduser()
    try:
        text = filename.read_text()
    except OSError:
        return 4
    widths = re.findall(r"^\s*border_px\s*=\s*(\d+)\s*(?:#.*)?$", text, re.M)
    return int(widths[-1]) if widths else 4


def style(width, opacity, active, inactive):
    if not all(re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in (active, inactive)):
        raise ValueError("border color")
    if float(opacity) not in (0.25, 0.5, 0.75, 1.0):
        raise ValueError("border opacity")
    alpha = f"{round(255 * float(opacity)):02x}"
    result = {"focus_color": "0x" + active[1:] + alpha, "border_color": "0x" + inactive[1:] + alpha}
    if width != "-":
        if not 0 <= int(width) <= 12:
            raise ValueError("border width")
        result["border_px"] = str(int(width))
    return result


def dispatch(options):
    for key, value in options.items():
        result = subprocess.run(["mmsg", "dispatch", f"setoption,{key},{value}"],
                                stdout=subprocess.PIPE, check=True, timeout=2)
        if result.stdout and json.loads(result.stdout).get("error"):
            raise RuntimeError("MangoWM rejected " + key)


def main():
    if not os.getenv("MANGO_INSTANCE_SIGNATURE") and "mango" not in os.getenv("XDG_CURRENT_DESKTOP", "").lower().split(":"):
        return
    directory, prefs = settings()
    if sys.argv[1] == "--style":
        dispatch(style(*sys.argv[2:]))
        return
    cache = os.getenv("PYWAL_CACHE_DIR") or Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache") / "wal"
    config = Path(cache) / "mango-colors.conf"
    template = config.read_text() if config.is_file() else ""
    if sys.argv[1] == "--restore":
        options = {match[2]: "0x" + match[4] for match in SETTING.finditer(template)}
        options["border_px"] = str(native_width(directory))
        if not template:
            options.update(focus_color="0x4fa3aeff", border_color="0x263847ff")
        dispatch(options)
        return
    theme = json.loads(Path(sys.argv[1]).read_text())
    values = borders(theme, sys.argv[2], template)
    updated = SETTING.sub(lambda m: f"{m[1]}{m[2]}{m[3]}0x{values[m[2]]}{m[5]}", template)
    if updated != template:
        with tempfile.NamedTemporaryFile(mode="w", dir=config.parent, delete=False) as f:
            tmp = Path(f.name)
            try:
                f.write(updated)
                f.flush()
                tmp.chmod(config.stat().st_mode & 0o777)
                tmp.replace(config)
            finally:
                tmp.unlink(missing_ok=True)
    if prefs.get("customBorders") is not True:
        dispatch({key: "0x" + value for key, value in values.items()})


if __name__ == "__main__":
    main()
