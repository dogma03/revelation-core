"""Config contract tests also run from a core-only checkout."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from manager import options


class Options(unittest.TestCase):
    def test_common(self):
        self.assertEqual(options.render("common", {}, ROOT / "profile"),
                         (ROOT / "profile/defaults/common.toml").read_text())
        values = dict(language="en", interfaceFont='One "font"', accent="#abcdef", asciiSymbols="▨▧▓")
        text = options.render("common", values, ROOT / "profile")
        actual = options.parse("common", text)
        self.assertEqual(values, {key: actual[key] for key in values})

    def test_bar_and_pointer(self):
        data = options.parse("bar", """
position = "bottom"
clock_format = "ddd HH:mm"
[layout]
center = [
  "clock", # Only the time is visible
]
[mouse.clock]
right = "minimal"
""")
        self.assertEqual(data["barGroups"][:3], [[], ["clock"], []])
        self.assertEqual(set(data["barGroups"][3]), options.BAR_MODULES - {"clock"})
        self.assertEqual(data["barMouse"], {"clock": {"right": "minimal"}})

    def test_widget_order_and_per_screen(self):
        data = options.parse("widgets", """
[layout]
top_right = ["cpu", "battery"]
bottom_left = ["heat"]
[monitors."eDP-1"]
top_left = ["ram"]
""")
        self.assertEqual(data["widgetOrder"], ["cpu", "battery", "heat"])
        self.assertEqual([data[k] for k in ("cpu", "battery", "heat", "ram")], [2, 2, 3, 0])
        self.assertEqual(data["monitorWidgets"]["eDP-1"]["ram"], 1)
        self.assertEqual(data["monitorWidgets"]["eDP-1"]["cpu"], 0)

    def test_bad_keys_types_ranges_and_private_state(self):
        cases = [("bar", code) for code in (
            'position="west"', 'auto_hide="yes"', 'height=true', 'gap=50', 'style=1', 'background="red"',
            '_barTrial={}', 'layout.top=[]', 'layout.left=["unknown"]', 'layout.right=["clock","clock"]',
            'mouse.clock.left="exec bash"', 'mouse.unknown.right="mute"', 'conditional=["battery","battery"]')]
        cases += [("common", 'ascii.speed=nan'), ("panels", 'contents.power.hidden=["actions"]'),
                  ("services", 'temperature.gpu_limit=9000'), ("widgets", 'monitors.__proto__={}'),
                  ("lighting", 'calibration.green=180'), ("services", 'battery_target="99:00"'),
                  ("panels", 'speed=4'), ("notifications", 'history_minutes=0'), ("osd", 'duration_ms=10001'),
                  ("tools", 'window_rules=[{app="test",tag=0,output=""}]'),
                  ("lock", 'sleep_on_lid=1'), ("captions", 'target="other"')]
        for name, line in cases:
            with self.subTest(name=name, line=line), self.assertRaises(ValueError):
                options.parse(name, line)

    def test_templates_round_trip_without_duplicate_owners(self):
        seen = set()
        for name in options.FIELDS:
            key = "core" if name == "common" else name
            folder = ROOT.parent / ("revelation-" + key) / "profile"
            if not folder.is_dir():
                continue
            with self.subTest(name=name):
                path = folder / "defaults" / (name + ".toml")
                source = path.read_text()
                self.assertEqual(options.render(name, {}, folder), source)
                values = options.parse(name, source)
                self.assertFalse(seen.intersection(values))
                seen.update(values)
                rendered = options.render(name, values, folder)
                self.assertEqual(options.parse(name, rendered), values)
