"""Colour in OKLCH: one or two seed colours in, a checked light and dark theme out."""
import math
from dataclasses import dataclass, field

GITHUB = {"light": "#ffffff", "dark": "#0d1117"}  # GitHub's own page backgrounds


def _lin(c): return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
def _gam(c): return 12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055


def _cbrt(v): return math.copysign(abs(v) ** (1 / 3), v)


def rgb(h):
    h = h.lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    if len(h) != 6: raise ValueError(f"not a hex colour: {h!r}")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def to_oklch(hex_):
    r, g, b = map(_lin, rgb(hex_))
    l = _cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b)
    m = _cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b)
    s = _cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b)
    L = .2104542553 * l + .793617785 * m - .0040720468 * s
    a = 1.9779984951 * l - 2.428592205 * m + .4505937099 * s
    B = .0259040371 * l + .7827717662 * m - .808675766 * s
    return L, math.hypot(a, B), math.degrees(math.atan2(B, a)) % 360


def _oklch_lin(L, C, H):
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l, m, s = (L + .3963377774 * a + .2158037573 * b) ** 3, (L - .1055613458 * a - .0638541728 * b) ** 3, (L - .0894841775 * a - 1.291485548 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
            -.0041960863 * l - .7034186147 * m + 1.707614701 * s)


def oklch(L, C, H):
    """OKLCH to hex. Chroma is reduced until the colour fits in sRGB, so hue and lightness hold."""
    L = min(1, max(0, L))
    def fits(c): return all(-1e-4 <= v <= 1.0001 for v in _oklch_lin(L, c, H))
    if not fits(C):
        lo, hi = 0, C
        for _ in range(24):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if fits(mid) else (lo, mid)
        C = lo
    return "#" + "".join(f"{round(255 * _gam(min(1, max(0, v)))):02x}" for v in _oklch_lin(L, C, H))


def luminance(h): return sum(k * _lin(c) for k, c in zip((.2126, .7152, .0722), rgb(h)))


def contrast(a, b):
    """WCAG 2 contrast ratio, 1 to 21."""
    x, y = sorted((luminance(a), luminance(b)), reverse=True)
    return (x + .05) / (y + .05)


def mix(a, b, t):
    """Blend two colours in linear light; t=0 gives a, t=1 gives b."""
    return "#" + "".join(f"{round(255 * _gam(_lin(p) * (1 - t) + _lin(q) * t)):02x}" for p, q in zip(rgb(a), rgb(b)))


def readable(L, C, H, bg, ratio):
    """Move lightness away from the background until the contrast is reached."""
    step = -.01 if luminance(bg) > .18 else .01
    while contrast(oklch(L, C, H), bg) < ratio and 0 < L < 1: L += step
    return oklch(L, C, H)


@dataclass
class Theme:
    """Named colours. Use the names as fills: t.ink, t.dim, t.main ... or "ink" in Sheet calls."""
    mode: str
    bg: str      # page
    panel: str   # raised surface
    line: str    # hairlines, never text
    ink: str     # main text, 7:1 or better
    dim: str     # secondary text, 4.5:1 or better
    main: str    # the person's colour, safe for text
    pop: str     # the accent, safe for text; use it in few places
    glow: str    # the accent at full strength, for shapes only
    on: str      # text on top of `main`
    ramp: list = field(default_factory=list)  # 7 steps, from close to the page to strongest
    hues: list = field(default_factory=list)  # 6 distinct colours for categories
    fonts: dict = field(default_factory=dict)

    def __getitem__(self, k):
        if k.startswith("ramp"): return self.ramp[int(k[4:])]
        if k.startswith("hue"): return self.hues[int(k[3:])]
        return getattr(self, k)


PAIRS = {  # display face, body face. Pick by character, not by habit.
    "terminal": ("jetbrains-mono-700", "jetbrains-mono"), "bold": ("unbounded-500", "jetbrains-mono"), "editorial": ("fraunces-600", "inter"),
    "quiet": ("instrument-serif-400", "inter"), "technical": ("space-grotesk-600", "jetbrains-mono"), "warm": ("bricolage-grotesque-700", "inter"),
    "art": ("syne-700", "space-grotesk")}
BOLD = {"jetbrains-mono": 700, "inter": 600, "space-grotesk": 600}


def themes(seed, accent=None, fonts="technical", tint=1.0):
    """Return {"light": Theme, "dark": Theme} from one hex colour, or two.

    tint: how much of the seed is in the greys. 0 is neutral, 1 is gentle, 2 is strong.
    """
    L0, C0, H = to_oklch(seed)
    grey = C0 < .03
    C = 0 if grey else min(max(C0, .09), .21)
    if accent: _, Ca, Ha = to_oklch(accent); Ca = max(Ca, .12)
    else: Ha, Ca = (H + 150) % 360, .15
    display, body = PAIRS[fonts] if isinstance(fonts, str) else fonts
    face = {"display": display, "body": f"{body}-400", "bold": f"{body}-{BOLD[body]}", "mono": "jetbrains-mono-400", "monobold": "jetbrains-mono-700"}
    out, n = {}, (0 if grey else .014 * tint)
    for mode, bg in GITHUB.items():
        lt = mode == "light"
        panel = oklch(.965 if lt else .205, n * (.9 if lt else 1.6), H)
        main = readable(.52 if lt else .76, C, H, panel, 4.6)
        ramp = [oklch(a, C * k, H) for a, k in (zip((.92, .85, .76, .66, .56, .46, .36), (.3, .5, .75, 1, 1, .95, .8)) if lt
                else zip((.28, .36, .46, .57, .68, .79, .91), (.5, .7, .9, 1, .95, .7, .35)))]
        hues = [readable(.58 if lt else .76, .13 if not grey or i else 0, (H + d) % 360, bg, 3.1) for i, d in enumerate((0, 150, 60, 210, 285, 105))]
        out[mode] = Theme(mode, bg, panel, oklch(.87 if lt else .34, n * 1.8, H), readable(.24 if lt else .96, n * 2, H, panel, 7.5),
                          readable(.5 if lt else .74, n * 2.2, H, panel, 4.8), main, readable(.56 if lt else .8, Ca, Ha, panel, 4.6),
                          oklch(.76 if lt else .8, Ca, Ha), "#ffffff" if contrast("#ffffff", main) >= contrast("#0d1117", main) else "#0d1117", ramp, hues, face)
    return out
