"""Charts and layout pieces: valid XML, no layout problems, and clear refusals. Run: python3 -m unittest discover tests"""
import random, struct, sys, tempfile, unittest, zlib
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "readmath" / "scripts"))
from readmath import Sheet, themes
from readmath import charts as c, parts as p

LONG = "Donaudampfschifffahrtsgesellschaftskapitän"
THEMES = [themes("#0f766e"), themes("#b4532a", "#2f6fa8", "editorial")]
DAYS = {(date(2025, 1, 1) + timedelta(i)).isoformat(): i * 7 % 11 for i in range(365)}
FLOW = ({"u": ("Kullanıcı", "", "person"), "a": ("API", "FastAPI", "main"), "q": ("Queue", "Redis", "store"), "w": "Verarbeitung", "d": ("Postgres", "", "store"), "x": ("Mail", "", "outside")},
        [("u", "a", "HTTPS"), ("a", "q", "enqueue"), ("q", "w"), ("w", "d"), ("a", "d", "SQL"), ("w", "x"), ("w", "a", "retry")])
GOOD = {  # name: (height, height on phones, draw)
    "bars": (300, 420, lambda s, b: c.bars(s, b, {"ripgrep": 82, "grep": 671, LONG: 443, "none": 0}, "ms", "Kernel search", "Measured on an M2", "ripgrep")),
    "columns": (240, 240, lambda s, b: c.columns(s, b, [(f"2025-{i:02}", i * i) for i in range(1, 13)], "%", highlight="2025-03")),
    "lines": (300, 340, lambda s, b: c.lines(s, b, {"İstanbul": [1, 2, None, 4], "Köln": [4, 4, 4, 4.1], "Oslo": [4, 4, 4, 4]}, [2022, 2023, 2024, 2025], "°C", "Heat")),
    "lines long names": (300, 380, lambda s, b: c.lines(s, b, {LONG: [1, 2, 4], "b": [2, 2, 3], "c": [0, 1, 1]}, highlight="b")),
    "area": (200, 200, lambda s, b: c.lines(s, b, [3, 9, 30], area=True, trace=True)),
    "below zero": (200, 200, lambda s, b: c.lines(s, b, [-3, 9, -30])),
    "dots": (200, 260, lambda s, b: c.dots(s, b, {"a": 3, "b": 9})),
    "before after": (260, 330, lambda s, b: c.dots(s, b, [("Cold start", 1840, 620), ("Arabellek boşaltma süresi", 60, 74), ("same", 5, 5)], ("v1", "v2"), "ms")),
    "share": (150, 260, lambda s, b: c.share(s, b, {"Swift": 71, "Python": 18, LONG: 6, "Metal": 5, "x": .01})),
    "radial": (300, 300, lambda s, b: c.radial(s, b, {"Lines": 95, "Branches": 81, "None": 0}, 100, "%", "Coverage")),
    "calendar": (220, 340, lambda s, b: c.calendar(s, b, DAYS, "Commits")),
    "timeline": (300, 460, lambda s, b: c.timeline(s, b, [("2021", "First"), ("2021-02", "Zweite Veröffentlichung", "Mit Übersetzungen"), ("2021-03-01", "Third"), ("2025", "Last")], highlight="Last")),
    "slope": (300, 300, lambda s, b: c.slope(s, b, [("Go", 13.2, 16.4), ("Rust", 13.1, 14.8), ("Verschlüsselung", -5, 50)], ("2023", "2025"), "%")),
    "spark": (30, 30, lambda s, b: c.spark(s, b, [3, 3, 3])),
    "scatter": (320, 320, lambda s, b: c.scatter(s, b, [(1, 10), (20, 300, "yaml"), (900, 4000, "json")], "MB", "ms", logx=True, logy=True)),
    "matrix": (300, 420, lambda s, b: c.matrix(s, b, ["ours", "other"], [("Offline", [True, False]), ("Unterstützung für Barrierefreiheit", ["half", "12 MB"])], highlight="ours")),
    "histogram": (240, 240, lambda s, b: c.histogram(s, b, [i % 17 + i % 5 for i in range(200)], "ms", median="median")),
    "facts": (260, 300, lambda s, b: p.facts(s, b, {"Runs on": "iOS 17", LONG: "Everything stays on the device, always."}, "Facts", "Runs on")),
    "stack": (220, 300, lambda s, b: p.stack(s, b, {"Interface": ["SwiftUI", "Core Haptics"], "Entwicklungswerkzeuge": ["Xcode"] * 14}, "Tools")),
    "cards": (300, 640, lambda s, b: [p.card(s, q, "Kelimelik Çözücü", "Finds the best word.", lambda s, k: s.circle(k[0], k[1], 300), "Swift") for q in p.grid(s, b, 2)]),
    "card without drawing": (120, 120, lambda s, b: p.card(s, b, "Tidemark", "Tide times.")),
    "steps": (200, 420, lambda s, b: p.steps(s, b, [("Install", "One command."), ("Beschreiben", "Say what you like."), "Push"], "How")),
    "layers": (300, 520, lambda s, b: p.layers(s, b, {"Interface": ["Views", "Widgets"], "Veri katmanı": LONG}, "Layers", "Interface")),
    "tree": (200, 260, lambda s, b: p.tree(s, b, "app/\n  src/  # the code that runs on the phone and on the watch\n    main.swift\n  README.md", "README.md")),
    "session": (260, 360, lambda s, b: p.session(s, b, "$ make test\nok " + "x" * 90 + "\n\n$ make", "zsh")),
    "flow": (320, 900, lambda s, b: p.flow(s, b, *FLOW, title="Path")),
    "dividers": (80, 80, lambda s, b: [p.divider(s, (0, i * 20, s.w, 16), k) for i, k in enumerate(("wave", "beats", "primes", "ruler"))]),
    "swatches": (110, 240, lambda s, b: p.swatches(s, b, {"Main": "main", "Zurückhaltend": "dim", "Paper": "#fff"})),
}


def png(folder, w=8, h=16):
    k = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    f = Path(folder) / "a.png"
    f.write_bytes(b"\x89PNG\r\n\x1a\n" + k(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + k(b"IDAT", zlib.compress((b"\0" + b"\x80" * 3 * w) * h)) + k(b"IEND", b""))
    return f


class Pieces(unittest.TestCase):
    def check(self, s):
        ET.fromstring(s.svg()); self.assertEqual(s.problems(), [])

    def test_every_piece_in_every_version(self):
        for name, (h, mh, draw) in GOOD.items():
            for i, th in enumerate(THEMES):
                for mode in th:
                    for w, hh, mobile in ((880, h, False), (440, mh, True)):
                        with self.subTest(name, fonts=i, mode=mode, mobile=mobile):
                            s = Sheet(w, hh, th[mode], name, mobile); end = draw(s, (0, 0, w, hh)); self.check(s)
                            if isinstance(end, (int, float)): self.assertLessEqual(end, hh + 1)

    def test_frames(self):
        with tempfile.TemporaryDirectory() as d:
            f = png(d)
            for kind in ("browser", "phone", "desktop", "plain"):
                s = Sheet(400, 900, THEMES[0]["light"]); x, y, w, h = p.frame(s, (0, 0, 300, None), f, kind)
                self.assertAlmostEqual(h / w, 2, 2); self.assertIn("data:image/png;base64,", s.svg()); self.check(s)
            with self.assertRaisesRegex(ValueError, "limit"): p.frame(s, (0, 0, 300, None), f, limit_kb=.01)

    def test_button_and_height(self):
        t = THEMES[1]["light"]
        for kind in ("main", "line"): s = Sheet(*p.button_size("Belgeleri oku", t), t); p.button(s, "Belgeleri oku", kind); self.check(s)
        h = p.height(lambda s: p.facts(s, (0, 0, s.w, s.h), {"a": "b"}), 600, THEMES[1]); self.assertTrue(20 < h < 80)

    def test_refusals(self):
        s = Sheet(880, 300, THEMES[0]["light"]); b = (0, 0, 880, 300); many = {str(i): i + 1 for i in range(40)}
        for name, f in {
            "bars empty": lambda: c.bars(s, b, {}), "bars negative": lambda: c.bars(s, b, {"a": -1}), "bars many": lambda: c.bars(s, b, many), "bars text": lambda: c.bars(s, b, {"a": "3"}),
            "bars nan": lambda: c.bars(s, b, {"a": float("nan")}), "bars low box": lambda: c.bars(s, (0, 0, 880, 40), {"a": 1, "b": 2}), "bars highlight": lambda: c.bars(s, b, {"a": 1}, highlight="z"),
            "columns many": lambda: c.columns(s, b, many), "share negative": lambda: c.share(s, b, {"a": 3, "b": -1}), "share zero": lambda: c.share(s, b, {"a": 0}), "share many": lambda: c.share(s, b, many),
            "lines empty": lambda: c.lines(s, b, []), "lines many": lambda: c.lines(s, b, {str(i): [1, 2] for i in range(5)}), "lines uneven": lambda: c.lines(s, b, {"a": [1, 2], "b": [1]}),
            "radial over": lambda: c.radial(s, b, {"a": 120}, 100), "dots names": lambda: c.dots(s, b, [("a", 1, 2)]), "calendar long": lambda: c.calendar(s, b, {"2020-01-01": 1, "2025-01-01": 1}),
            "timeline date": lambda: c.timeline(s, b, [("May", "x")]), "histogram few": lambda: c.histogram(s, b, [1, 2]), "scatter log": lambda: c.scatter(s, b, [(0, 1)], "x", "y", logx=True),
            "matrix unknown": lambda: c.matrix(s, b, ["a"], [("r", [None])]), "matrix wide": lambda: c.matrix(s, b, list("abcdefgh"), [("r", [True] * 8)]),
            "flow node": lambda: p.flow(s, b, {"a": "A"}, [("a", "b")]), "flow many": lambda: p.flow(s, b, dict.fromkeys(many, "x"), []), "session no command": lambda: p.session(s, b, "output"), "session long": lambda: p.session(s, b, "$ a\n" + "x\n" * 40),
            "tree indent": lambda: p.tree(s, b, "a/\n   b"), "steps one": lambda: p.steps(s, b, ["a"]), "facts high": lambda: p.facts(s, (0, 0, 880, 20), {"a": "b"}), "button wide": lambda: p.button(Sheet(60, 44, s.t), "Open the demo"),
        }.items():
            with self.subTest(name), self.assertRaises(ValueError) as e:
                f()
            if hasattr(e, "exception"): self.assertGreater(len(str(e.exception)), 15)

    def test_share_adds_up(self):
        s = Sheet(880, 200, THEMES[0]["light"]); c.share(s, (0, 0, 880, 200), {str(i): 1 for i in range(9)}, other="Other")
        self.assertEqual(sum(int(w[0][:-1]) for w in s.words if w[0].endswith("%")), 100)

    def test_spread(self):
        at = c.spread([5, 5, 5, 90], [10] * 4, 0, 100); self.assertTrue(all(b - a >= 9.99 for a, b in zip(at, at[1:])) and at[0] >= 5 and at[-1] <= 95)

    def test_random_flows_never_overlap(self):
        r = random.Random(1); drawn = 0
        for _ in range(60):
            k = r.randint(2, 9); es = {(str(a), str(b)) for a, b in ((r.randrange(k), r.randrange(k)) for _ in range(k + 2)) if a != b}
            s = Sheet(880, 900, THEMES[1]["light"])
            try: p.flow(s, (0, 0, 880, 900), {str(i): f"Node {i}" for i in range(k)}, [(*e, "x") for e in sorted(es)])
            except ValueError: continue
            drawn += 1; self.assertEqual(s.problems(), [])
        self.assertGreater(drawn, 45)


if __name__ == "__main__": unittest.main()
