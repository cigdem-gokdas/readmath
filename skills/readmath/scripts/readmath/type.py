"""Text as outlines. GitHub shows SVG files as images, and images cannot load web fonts."""
import gzip, json
from functools import lru_cache
from pathlib import Path

FONTS = Path(__file__).resolve().parents[2] / "assets" / "fonts"
FALLBACK = ("jetbrains-mono-400", "inter-400", "space-grotesk-400")


class MissingGlyph(ValueError):
    pass


@lru_cache(None)
def load(face):
    f = FONTS / f"{face}.json.gz"
    if not f.exists():
        raise ValueError(f"no font {face!r}; have: {', '.join(sorted(p.name[:-8] for p in FONTS.glob('*.json.gz')))}")
    return json.loads(gzip.decompress(f.read_bytes()))


def glyph(ch, face):
    """(face that has the glyph, advance, path) in a 1000 unit square."""
    for f in (face, *FALLBACK):
        g = load(f).get(ch)
        if g: return f, g[0], g[1]
    raise MissingGlyph(f"no outline for {ch!r} (U+{ord(ch):04X}). Bundled fonts cover Latin, Greek and Cyrillic. "
                       "Put this text in the README as Markdown, or draw a shape instead.")


def width(s, size, face, track=0):
    return sum(glyph(c, face)[1] for c in s) * size / 1000 + track * max(0, len(s) - 1)


def wrap(s, size, face, limit):
    """Greedy line breaking by real glyph widths."""
    lines, cur = [], ""
    for word in s.split():
        t = f"{cur} {word}".strip()
        if cur and width(t, size, face) > limit: lines.append(cur); cur = word
        else: cur = t
    return lines + [cur] if cur else lines


def fit(s, size, face, limit, smallest=11):
    """The largest size, up to `size`, at which s fits in `limit`. Raises when it would get too small to read."""
    w = width(s, size, face)
    if w <= limit: return size
    k = size * limit / w
    if k < smallest: raise ValueError(f"{s!r} needs {k:.1f}px to fit {limit:.0f}px. Shorten it.")
    return k
