"""The sheet you draw on, and render(), which writes light, dark and phone versions."""
from html import escape
from pathlib import Path
from . import type as ty

STILL = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"


def n(v):
    """Short number for SVG."""
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def d(points, close=False):
    """Points to path data. Relative, one decimal, so big curves stay small files."""
    pts = [(round(x, 1), round(y, 1)) for x, y in points]
    if not pts: return ""
    out, (px, py) = [f"M{n(pts[0][0])} {n(pts[0][1])}l"], pts[0]
    for x, y in pts[1:]:
        if (x, y) == (px, py): continue
        a, b = n(x - px), n(y - py)
        out.append((a if a[0] == "-" or out[-1][-1] == "l" else " " + a) + (b if b[0] == "-" else " " + b)); px, py = x, y
    if len(out) == 1: out[0] = out[0][:-1]
    return "".join(out) + ("z" if close else "")


def smooth(points, close=False, tension=.5):
    """Points to a smooth path (Catmull-Rom as cubic Beziers). Fewer points for the same curve."""
    p = list(points)
    if len(p) < 3: return d(p, close)
    m = len(p); at = (lambda i: p[i % m]) if close else (lambda i: p[max(0, min(m - 1, i))])
    out, k = [f"M{n(p[0][0])} {n(p[0][1])}"], tension / 3
    for i in range(m if close else m - 1):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = at(i - 1), at(i), at(i + 1), at(i + 2)
        out.append(f"C{n(x1+(x2-x0)*k)} {n(y1+(y2-y0)*k)} {n(x2-(x3-x1)*k)} {n(y2-(y3-y1)*k)} {n(x2)} {n(y2)}")
    return "".join(out) + ("Z" if close else "")


class Sheet:
    """Colours can be hex or theme names: "ink", "dim", "main", "pop", "glow", "line", "panel", "ramp0".."ramp6", "hue0".."hue5"."""

    def __init__(self, w, h, theme, label="", mobile=False):
        self.w, self.h, self.t, self.label, self.mobile = w, h, theme, label, mobile
        self.body, self.defs, self.css, self.glyphs, self.ids = [], [], [], {}, 0
        self.words = []  # (text, x0, y0, x1, y1, size, colour) for the checks

    # -- basics
    def color(self, c):
        if c is None: return "none"
        return c if c.startswith(("#", "url(", "none")) else self.t[c]

    def uid(self, p="u"):
        self.ids += 1
        return f"{p}{self.ids}"

    def add(self, raw):
        """Raw SVG, for anything the helpers do not cover."""
        self.body.append(raw); return self

    def style(self, css):
        if css not in self.css: self.css.append(css)
        return self

    def _attrs(self, kw):
        return "".join(f' {k.rstrip("_").replace("_", "-")}="{escape(n(v) if isinstance(v, float) else str(v))}"' for k, v in kw.items() if v is not None)

    def path(self, data, fill=None, stroke=None, width=1.5, close=False, **kw):
        """data: path string, or a list of (x, y)."""
        if not isinstance(data, str): data = d(data, close)
        s = f' stroke="{self.color(stroke)}" stroke-width="{n(width)}"' if stroke else ""
        return self.add(f'<path d="{data}" fill="{self.color(fill)}"{s}{self._attrs(kw)}/>')

    def line(self, x1, y1, x2, y2, stroke="line", width=1.5, **kw): return self.path(f"M{n(x1)} {n(y1)}L{n(x2)} {n(y2)}", None, stroke, width, **kw)

    def circle(self, x, y, r, fill="main", stroke=None, width=1.5, **kw):
        s = f' stroke="{self.color(stroke)}" stroke-width="{n(width)}"' if stroke else ""
        return self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{self.color(fill)}"{s}{self._attrs(kw)}/>')

    def rect(self, x, y, w, h, fill="panel", r=0, stroke=None, width=1.5, **kw):
        s = f' stroke="{self.color(stroke)}" stroke-width="{n(width)}"' if stroke else ""
        return self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}" fill="{self.color(fill)}"{s}{self._attrs(kw)}/>')

    def group(self, **kw):
        """with s.group(class_="a", transform="translate(4 4)"): ..."""
        sheet, attrs = self, self._attrs(kw)
        class G:
            def __enter__(_): sheet.add(f"<g{attrs}>"); return sheet
            def __exit__(_, *a): sheet.add("</g>")
        return G()

    # -- type
    def face(self, font): return self.t.fonts.get(font, font)

    def text(self, s, x, y, size=15, fill="ink", font="body", anchor="start", track=0, limit=None, on=None, **kw):
        """Draw one line, baseline at y. on: the colour under it, for the contrast check. limit: shrink to fit this width, or fail if it gets unreadable. Returns its width."""
        face = self.face(font)
        if limit: size = ty.fit(s, size, face, limit, 11)
        w = ty.width(s, size, face, track); x0 = x - {"start": 0, "middle": w / 2, "end": w}[anchor]
        k, pos, out = size / 1000, 0, []
        for ch in s:
            f, adv, path = ty.glyph(ch, face)
            if path:
                key = (f, ch)
                if key not in self.glyphs: self.glyphs[key] = f"g{len(self.glyphs)}"; self.defs.append(f'<path id="{self.glyphs[key]}" d="{path}"/>')
                out.append(f'<use href="#{self.glyphs[key]}"' + (f' x="{n(pos)}"' if pos else "") + "/>")
            pos += adv + track / k
        self.words.append((s, x0, y - size * .74, x0 + w, y + size * .2, size, self.color(fill), "transform" in kw, self.color(on) if on else None))
        self.add(f'<g fill="{self.color(fill)}" transform="translate({n(x0)} {n(y)}) scale({k:.4g})"{self._attrs({a: b for a, b in kw.items() if a != "transform"})}>{"".join(out)}</g>')
        return w

    def para(self, s, x, y, limit, size=15, fill="dim", font="body", leading=1.5, anchor="start"):
        """Wrapped text. Returns the y of the next free baseline."""
        for ln in ty.wrap(s, size, self.face(font), limit):
            self.text(ln, x, y, size, fill, font, anchor); y += size * leading
        return y

    def width(self, s, size, font="body"): return ty.width(s, size, self.face(font))

    # -- motion: every animation ends in the finished picture, and stops for reduced motion
    def rise(self, i=0, step=.12):
        """class + delay attributes for a short entrance: s.group(**s.rise(2))"""
        self.style("@keyframes rise{from{opacity:0;transform:translateY(7px)}}.rise{animation:rise .5s ease-out backwards}")
        return {"class_": "rise", "style": f"animation-delay:{.1 + i * step:.2f}s"}

    def trace(self, seconds=3, delay=0):
        """attributes that make a stroke draw itself: s.path(p, stroke="main", **s.trace())"""
        self.style("@keyframes trace{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}.trace{stroke-dasharray:1;animation:trace 3s ease-in-out backwards}")
        return {"class_": "trace", "pathLength": 1, "style": f"animation-duration:{seconds}s;animation-delay:{delay}s"}

    # -- out
    def svg(self):
        label = escape(self.label, quote=True)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n(self.w)} {n(self.h)}" width="{n(self.w)}" height="{n(self.h)}" role="img" aria-label="{label}">'
                f'<title>{label}</title><style>{"".join(self.css)}{STILL}</style><defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>')

    def problems(self):
        """Text outside the sheet, too small, too faint, or on top of other text."""
        from .color import contrast
        out, ws = [], self.words
        for s, x0, y0, x1, y1, size, col, moved, on in ws:
            if size < 11: out.append(f"{s!r} is {size:.1f}px, below 11")
            if moved: continue
            if x0 < -.5 or y0 < -.5 or x1 > self.w + .5 or y1 > self.h + .5: out.append(f"{s!r} leaves the sheet ({x0:.0f},{y0:.0f} to {x1:.0f},{y1:.0f} in {self.w}x{self.h})")
            if (contrast(col, on) if on else max(contrast(col, c) for c in (self.t.bg, self.t.panel, self.t.main, self.t.glow))) < 4.5: out.append(f"{s!r} is too faint")
        for i, a in enumerate(ws):
            for b in ws[i + 1:]:
                if not (a[7] or b[7]) and min(a[3], b[3]) - max(a[1], b[1]) > 1 and min(a[4], b[4]) - max(a[2], b[2]) > 2: out.append(f"{a[0]!r} overlaps {b[0]!r}")
        return out


def render(draw, name, themes, size, out="art", label="", mobile=None, budget=300):
    """Call draw(sheet) once per version and write the files. Returns the <picture> tag for the README.

    draw: a function that takes a Sheet. It can read s.mobile to change the layout.
    size: (width, height); mobile: (width, height) for phones, or None.
    """
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    if not label: raise ValueError(f"{name}: label is required. It is the alt text, for people who cannot see the picture.")
    bad = []
    for mode, th in themes.items():
        for wh, tail in ((size, ""), (mobile, "-mobile")):
            if not wh: continue
            s = Sheet(*wh, th, label, bool(tail)); draw(s)
            f = out / f"{name}{tail}-{mode}.svg"; f.write_text(s.svg(), encoding="utf-8")
            bad += [f"{f.name}: {p}" for p in s.problems()]
            if (kb := f.stat().st_size / 1024) > budget: bad.append(f"{f.name}: {kb:.0f} KB, budget is {budget}")
    print(f"{name}: " + ("ok" if not bad else "FIX\n  " + "\n  ".join(dict.fromkeys(bad))))
    return picture(name, label, size[0], out.as_posix(), bool(mobile))


def picture(name, label, width, out="art", mobile=False, link=None):
    """The tag that shows the right version by theme and screen."""
    src = [f'    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="{out}/{name}-mobile-dark.svg">',
           f'    <source media="(max-width: 600px)" srcset="{out}/{name}-mobile-light.svg">'] if mobile else []
    src.append(f'    <source media="(prefers-color-scheme: dark)" srcset="{out}/{name}-dark.svg">')
    tag = "\n".join(["<picture>", *src, f'    <img src="{out}/{name}-light.svg" width="{n(width)}" alt="{escape(label, quote=True)}">', "</picture>"])
    return f'<a href="{escape(link)}">\n{tag}\n</a>' if link else tag
