"""Small honest charts. Each one takes (sheet, box, data, ...) with box = (x, y, w, h), and returns the y where it ends.

Bars start at zero, values are written next to the marks, one colour carries the message. Bad data raises ValueError."""
import math
from datetime import date, timedelta
from . import type as ty
from .color import mix
from .svg import n as _n

QUIET = "ramp2"  # marks that are context, not the message


def _thin(s): return "ramp3" if s.t.mode == "dark" else QUIET  # lines and dots need more contrast than bars on dark


# -- shared helpers, also used by parts.py
def sizes(s):
    """(text size, small text size): larger on phones, where the picture is scaled down."""
    return (15, 13) if s.mobile else (14, 12.5)


def num(v):
    """12400 -> 12,400 and 0.4213 -> 0.421. Pass fmt= to a chart for other languages."""
    if isinstance(v, int) or float(v).is_integer(): return f"{int(v):,}"
    return f"{v:,.1f}".rstrip("0").rstrip(".") if abs(v) >= 10 else f"{v:.3g}"


def say(v, unit="", fmt=None):
    if fmt: return fmt(v)
    return num(v) + (unit if unit[:1] in ("", "%", "°", "×") else f" {unit}")


def broken(s, text, size, limit, font="body", most=2):
    """(size, lines) that really fit: wraps, then shrinks a little, then splits words that are too long."""
    face, text = s.face(font), str(text)
    small = max(11, size - 1.5)
    for k in (size, small):
        ls = ty.wrap(text, k, face, limit)
        if len(ls) <= most and all(ty.width(l, k, face) <= limit for l in ls): return k, ls
    words = []
    for w in text.split():
        while ty.width(w, small, face) > limit and len(w) > 4:
            fits = [i for i in range(3, len(w) - 1) if ty.width(w[:i] + "-", small, face) <= limit]
            if not fits: break
            cut = max([i for i in fits if _syllable(w, i)] or fits)  # before a consonant and a vowel: right in most languages
            words.append(w[:cut] + "-"); w = w[cut:]
        words.append(w)
    ls = ty.wrap(" ".join(words), small, face, limit)
    if len(ls) > most or any(ty.width(l, small, face) > limit for l in ls):
        raise ValueError(f"{text!r} does not fit in {most} line(s) of {limit:.0f}px. Shorten it or give it more room.")
    return small, ls


def _syllable(w, i):
    v = "aeiouyäöüıâàáéèêëíìîóòôúùûæøåœ"; a, b, c = w[i - 1:i + 2].lower()
    return b not in v and b.isalpha() and c in v and a + b not in ("ch", "ck", "ph", "th", "sh")


def block(s, text, x, y, limit, size, fill="ink", font="body", anchor="start", most=2, middle=False, leading=1.35):
    """Draw wrapped text whose top (or middle) is at y. Returns the y below it."""
    k, ls = broken(s, text, size, limit, font, most)
    if middle: y -= len(ls) * k * leading / 2
    for i, l in enumerate(ls): s.text(l, x, y + k * leading * (i + .5) + k * .35, k, fill, font, anchor)
    return y + len(ls) * k * leading


def spread(want, size, lo, hi, gap=0):
    """Centres as close as possible to `want` (in order) that do not overlap and stay in lo..hi."""
    if not want: return []
    off = [0]
    for a, b in zip(size, size[1:]): off.append(off[-1] + (a + b) / 2 + gap)
    first, last = lo + size[0] / 2, hi - size[-1] / 2 - off[-1]
    if last < first - .01: raise ValueError(f"{len(want)} items need {sum(size) + gap * (len(size) - 1):.0f}px, but there are {hi - lo:.0f}px. Use fewer items or a larger box.")
    pools = []
    for w, o in zip(want, off):
        pools.append([w - o, 1])
        while len(pools) > 1 and pools[-2][0] > pools[-1][0]:
            v, k = pools.pop(); pools[-1] = [(pools[-1][0] * pools[-1][1] + v * k) / (pools[-1][1] + k), pools[-1][1] + k]
    z = [min(max(v, first), last) for v, k in pools for _ in range(k)]
    return [a + o for a, o in zip(z, off)]


def head(s, box, title="", source="", most=1e9):
    """Title above, source below. Returns the box that is left, at most `most` high, so that the source stays near the drawing."""
    x, y, w, h = box; T, S = sizes(s)
    if title: y2 = block(s, title, x, y, w, T + 2, "ink", "bold") + 14; h -= y2 - y; y = y2
    if source:
        k, ls = broken(s, source, S, w, most=3); h = min(h, most + len(ls) * k * 1.4 + 14)
        for i, l in enumerate(ls): s.text(l, x, y + h - 4 - (len(ls) - 1 - i) * k * 1.4, k, "dim")
        h -= len(ls) * k * 1.4 + 14
    if h < 12: raise ValueError(f"no room left for the drawing: the box is {box[2]:.0f}x{box[3]:.0f}px. Make it taller.")
    return x, y, w, min(h, most)


def ticks(lo, hi, count=4):
    """Round axis values that cover lo..hi."""
    if hi <= lo: hi = lo + (abs(lo) or 1)
    raw = (hi - lo) / count; p = 10 ** math.floor(math.log10(raw))
    step = next(m * p for m in (1, 2, 2.5, 5, 10) if m * p >= raw * .999)
    a = math.floor(lo / step + 1e-9)
    out = [round(a * step, 10)]
    while out[-1] < hi - step * 1e-6: out.append(round((a + len(out)) * step, 10))
    return out


def _pairs(data, most, what, width=2, positive=True):
    """Checked rows from a dict or a list of tuples."""
    rows = [(k, *v) if isinstance(v, (tuple, list)) else (k, v) for k, v in data.items()] if isinstance(data, dict) else [tuple(r) for r in data]
    if not rows: raise ValueError(f"{what}: no data. Leave the chart out instead of drawing an empty one.")
    if len(rows) > most: raise ValueError(f"{what}: {len(rows)} rows, readable up to {most}. Show the top ones and add the rest up, or use a Markdown table.")
    for r in rows:
        if len(r) != width: raise ValueError(f"{what}: each row needs {width} values, got {r!r}")
        for v in r[1:]:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v): raise ValueError(f"{what}: {r[0]!r} has {v!r}, which is not a number. Leave out what was not measured.")
            if positive and v < 0: raise ValueError(f"{what}: {r[0]!r} is negative ({v}). This chart starts at zero; use slope() or lines().")
    if len({r[0] for r in rows}) < len(rows): raise ValueError(f"{what}: two rows have the same label")
    return rows


def _picked(highlight, names, what):
    hot = set() if highlight is None else {highlight} if isinstance(highlight, str) else set(highlight)
    if hot - set(names): raise ValueError(f"{what}: highlight {sorted(hot - set(names))} is not in the data")
    return hot


def _above(s, w, labels):
    """Labels go above the marks when they are long on a phone. Returns (yes or no, least and best row height)."""
    up = s.mobile and max(s.width(l, sizes(s)[0]) for l in labels) > w * .34
    return (up, 44, 54) if up else (up, 24, 38)


def _rows(s, box, labels, what):
    """Row geometry shared by bars and dots: labels at the side, or above the marks when they are long on a phone."""
    x, y, w, h = box; T, _ = sizes(s)
    longest = max(s.width(l, T) for l in labels); above, need, best = _above(s, w, labels); row = min(h / len(labels), best)
    if row < need: raise ValueError(f"{what}: {len(labels)} rows need {need * len(labels)}px of height, there are {h:.0f}px")
    col = 0 if above else min(longest, w * .38) + 16
    for i, l in enumerate(labels):
        if above: s.text(l, x, y + i * row + T, T, "ink", limit=w)
        else: block(s, l, x, y + (i + .5) * row, col - 16, T, "ink", middle=True, most=2 if row > 34 else 1)
    return x + col, w - col, row, [y + i * row + (T + 16 if above else row / 2) for i in range(len(labels))]


def _bar(x, y, w, h, r=2):
    r = min(r, w, h / 2)
    return f"M{_n(x)} {_n(y)}h{_n(w - r)}q{_n(r)} 0 {_n(r)} {_n(r)}v{_n(h - 2 * r)}q0 {_n(r)} -{_n(r)} {_n(r)}h-{_n(w - r)}z"


# -- comparing amounts
def bars(s, box, data, unit="", title="", source="", highlight=None, sort=True, fmt=None):
    """Horizontal bars. data: {label: value} or [(label, value)]. Up to 14 rows."""
    rows = _pairs(data, 14, "bars"); hot = _picked(highlight, [r[0] for r in rows], "bars")
    if sort: rows.sort(key=lambda r: -r[1])
    T, S = sizes(s); up, _, best = _above(s, box[2], [r[0] for r in rows]); box = head(s, box, title, source, best * len(rows))
    x, w, row, ys = _rows(s, box, [r[0] for r in rows], "bars")
    vals = [say(r[1], unit, fmt) for r in rows]; top = max(r[1] for r in rows) or 1
    room = w - max(s.width(v, T, "bold") for v in vals) - 10
    if room < 40: raise ValueError("bars: no room for the bars. Shorten the labels or widen the box.")
    t = min(12, row * .4)
    for (l, v), txt, y in zip(rows, vals, ys):
        on = not hot or l in hot; L = v / top * room
        if L > 0: s.path(_bar(x, y - t / 2, max(L, 1), t), "main" if on else QUIET)
        s.text(txt, x + L + 10, y + T * .35, T, "ink" if on else "dim", "bold" if l in hot else "body")
    for a, b in ([(y, y) for y in ys] if up else [(ys[0], ys[-1])]): s.line(x, a - t / 2 - (3 if up else 5), x, b + t / 2 + (3 if up else 5), "dim", 1)
    return box[1] + row * len(rows)


def columns(s, box, data, unit="", title="", source="", highlight=None, fmt=None):
    """Vertical bars for things with an order, such as months or versions. The order is kept. Up to 31."""
    rows = _pairs(data, 31, "columns"); hot = _picked(highlight, [r[0] for r in rows], "columns")
    T, S = sizes(s); x, y, w, h = head(s, box, title, source)
    k = len(rows); step = min(w / k, 96); t = min(step * .62, 44); xs = [x + step * (i + .5) for i in range(k)]
    vals = [say(r[1], unit, fmt) for r in rows]; top = max(r[1] for r in rows) or 1
    show = set(range(k)) if max(s.width(v, S) for v in vals) <= step - 6 else {max(range(k), key=lambda i: rows[i][1]), k - 1} | {i for i, r in enumerate(rows) if r[0] in hot}
    two = {}
    if max(s.width(w_, S) for r in rows for w_ in str(r[0]).split()) <= step - 8: two = {i: ty.wrap(str(r[0]), S, s.face("body"), step - 8) for i, r in enumerate(rows)}
    under = max((len(v) for v in two.values()), default=1); base = y + h - under * S * 1.35 - 8; room = base - y - S - 8
    if room < 30 or under > 3: raise ValueError("columns: not enough height. Make the box taller or use bars().")
    s.line(x, base, x + step * k, base, "dim", 1)
    last = -1e9
    for i, ((l, v), cx) in enumerate(zip(rows, xs)):
        on = not hot or l in hot; H = v / top * room
        if H > 0: s.path(f"M{_n(cx - t / 2)} {_n(base)}v-{_n(max(H - 2, .5))}q0 -2 2 -2h{_n(t - 4)}q2 0 2 2v{_n(max(H - 2, .5))}z", "main" if on else QUIET)
        if i in show:
            half = s.width(vals[i], S) / 2; at = min(max(cx, x + half), x + w - half)
            if at - half > last + 4: s.text(vals[i], at, base - H - 7, S, "ink" if on else "dim", "bold" if l in hot else "body", "middle"); last = at + half
    if two:
        for i, ls in two.items():
            for j, q in enumerate(ls): s.text(q, xs[i], base + S * 1.35 * (j + 1) + 4, S, "ink" if rows[i][0] in hot else "dim", anchor="middle")
    else: _xlabels(s, xs, [str(r[0]) for r in rows], base + S * 1.35 + 4, S, x, x + w)
    return y + h


def _xlabels(s, xs, labels, y, size, lo, hi):
    """As many labels as fit without touching, always with the last one."""
    for step in range(1, len(xs) + 1):
        put = []
        for i in range(len(xs) - 1, -1, -step):
            w = s.width(labels[i], size); put.append((min(max(xs[i] - w / 2, lo), hi - w), w, labels[i]))
        if all(b[0] + b[1] + 12 <= a[0] for a, b in zip(put, put[1:])): break
    for a, w, l in put: s.text(l, a, y, size, "dim")


def dots(s, box, data, names=None, unit="", title="", source="", highlight=None, sort=True, fmt=None, zero=True):
    """One dot per row: [(label, value)]. Or before and after: [(label, before, after)] with names=("Before", "After"). Up to 14 rows."""
    raw = list(data.items()) if isinstance(data, dict) else list(data)
    two = bool(raw) and (len(raw[0]) == 3 or isinstance(raw[0][1], (tuple, list)))
    rows = _pairs(data, 14, "dots", 3 if two else 2, positive=zero); hot = _picked(highlight, [r[0] for r in rows], "dots")
    if two and not names: raise ValueError("dots: say what the two dots are, for example names=('v1.0', 'v2.0')")
    if sort: rows.sort(key=lambda r: -r[-1])
    T, S = sizes(s); x0, y0, w0, h0 = head(s, box, title, source, _above(s, box[2], [r[0] for r in rows])[2] * len(rows) + 26 * two)
    if two:
        s.circle(x0 + 5, y0 + 7, 3.8, None, "dim", 1.5); a = x0 + 16 + s.text(names[0], x0 + 16, y0 + 7 + S * .35, S, "dim") + 22
        s.circle(a + 5, y0 + 7, 4.6, "main"); s.text(names[1], a + 16, y0 + 7 + S * .35, S, "ink"); y0 += 26; h0 -= 26
    x, w, row, ys = _rows(s, (x0, y0, w0, h0), [r[0] for r in rows], "dots")
    every = [v for r in rows for v in r[1:]]; lo, hi = (0 if zero else min(every)), max(every)
    if hi == lo: hi = lo + 1
    pad = max(s.width(say(v, unit, fmt), T) for v in every) + 14; left = x + (pad if two else 8); room = x + w - pad - left
    if room < 40: raise ValueError("dots: no room for the dots. Shorten the labels or widen the box.")
    at = lambda v: left + (v - lo) / (hi - lo) * room
    for r, y in zip(rows, ys):
        on = not hot or r[0] in hot; c = "main" if on else QUIET; ink = "ink" if on else "dim"
        s.line(x, y, x + w, y, "line", 1)
        if two:
            a, b = at(r[1]), at(r[2]); side = 1 if b >= a else -1
            if abs(b - a) > 9: s.line(a + side * 4, y, b, y, c, 2)
            s.circle(a, y, 3.8, "bg", "dim", 1.5); s.circle(b, y, 5, c)
            for v, p, d, col in ((r[1], a, -side, "dim"), (r[2], b, side, ink)):
                t = say(v, unit, fmt); tw = s.width(t, T); tx = p + 11 if d > 0 else p - 11 - tw
                s.rect(tx - 3, y - 8, tw + 6, 16, "bg"); s.text(t, tx, y + T * .35, T, col)
        else:
            t = say(r[1], unit, fmt); p = at(r[1]); s.circle(p, y, 5, c); s.rect(p + 8, y - 8, s.width(t, T) + 6, 16, "bg"); s.text(t, p + 11, y + T * .35, T, ink)
    return y0 + row * len(rows)


def share(s, box, data, title="", source="", other=None, fmt=None):
    """Parts of a whole as one bar, largest first. Up to 6 parts; other="Other" folds the smallest ones together."""
    rows = sorted(_pairs(data, 200 if other else 6, "share"), key=lambda r: -r[1]); total = sum(r[1] for r in rows)
    if total <= 0: raise ValueError("share: the parts add up to zero")
    if len(rows) > 6: rows = rows[:5] + [(other, sum(r[1] for r in rows[5:]))]
    exact = [r[1] / total * 100 for r in rows]; pct = [int(e) for e in exact]  # rounded so that the sum is 100
    for i in sorted(range(len(rows)), key=lambda i: pct[i] - exact[i])[:100 - sum(pct)]: pct[i] += 1
    T, S = sizes(s); x, y, w, h = head(s, box, title, source); t = 22; tones = ["ramp5", "ramp4", "ramp3", "ramp2", "ramp1", "line"]
    txt = [fmt(p) if fmt else ("<1%" if p == 0 and e > 0 else f"{p}%") for p, e in zip(pct, exact)]
    free = w - 2 * (len(rows) - 1); ws = [e / 100 * free for e in exact]; cx = x; xs = []
    for i, L in enumerate(ws):
        if L > .2: s.rect(cx, y, L, t, tones[i])
        xs.append(cx); cx += L + 2
    if all(max(s.width(r[0], T), s.width(v, T, "bold")) <= L - 12 for r, v, L in zip(rows, txt, ws)):  # every label fits under its part
        for r, v, a in zip(rows, txt, xs):
            s.line(a + .5, y + t, a + .5, y + t + 38, "line", 1); s.text(v, a + 8, y + t + 18, T, "ink", "bold"); s.text(r[0], a + 8, y + t + 36, T, "dim")
        end = y + t + 42
    else:
        cols = max(1, min(len(rows), int(w // (max(s.width(r[0], T) + s.width(v, T, "bold") for r, v in zip(rows, txt)) + 44)))); cw = w / cols; lead = T * 1.75
        for i, (r, v) in enumerate(zip(rows, txt)):
            a, b = x + i % cols * cw, y + t + 24 + i // cols * lead
            s.rect(a, b - 9, 10, 10, tones[i]); q = s.text(v, a + 18, b, T, "ink", "bold"); s.text(r[0], a + 26 + q, b, T, "dim", limit=cw - q - 30)
        end = y + t + 24 + (len(rows) - 1) // cols * lead + 6
    if end > y + h + 1: raise ValueError(f"share: needs {end - y:.0f}px of height, there are {h:.0f}px")
    return end


def radial(s, box, data, full=None, unit="", title="", source="", highlight=None, sort=True, fmt=None):
    """Bars bent into rings; three quarters of a turn is `full`. For 2 to 6 values of one scale. bars() reads more exactly."""
    rows = _pairs(data, 6, "radial"); hot = _picked(highlight, [r[0] for r in rows], "radial")
    if sort: rows.sort(key=lambda r: -r[1])
    full = full or max(r[1] for r in rows) or 1
    if max(r[1] for r in rows) > full: raise ValueError(f"radial: a value is larger than full={full}")
    T, S = sizes(s); x, y, w, h = head(s, box, title, source); vals = [say(r[1], unit, fmt) for r in rows]
    lw = max(s.width(r[0], S) + s.width(v, S, "bold") + 8 for r, v in zip(rows, vals)) + 12
    R = min(h / 2, w / 2 if lw <= w / 2 else w - lw); pitch = min(R * .7 / len(rows), 26)
    if pitch < S * 1.15: raise ValueError(f"radial: the rings are too thin for their labels. Make the box larger, or use bars().")
    left = max(lw, R); cx, cy = x + (w - left - R) / 2 + left, y + R; t = pitch * .5
    for i, ((l, v), txt) in enumerate(zip(rows, vals)):
        r, on = R - pitch * (i + .5), not hot or l in hot
        def arc(a, r=r): q = math.radians(a - 90); return f"M{_n(cx)} {_n(cy - r)}A{_n(r)} {_n(r)} 0 {int(a > 180)} 1 {_n(cx + r * math.cos(q))} {_n(cy + r * math.sin(q))}"
        s.path(arc(270), None, "line", 1)
        if v > 0: s.path(arc(max(270 * v / full, .5)), None, "main" if on else QUIET, t)
        vw = s.width(txt, S, "bold"); b = cy - r + S * .35
        s.text(txt, cx - 10, b, S, "ink" if on else "dim", "bold", "end"); s.text(l, cx - 18 - vw, b, S, "dim", anchor="end")
    s.line(cx, cy - R + pitch * .5 - t / 2 - 3, cx, cy - R + pitch * (len(rows) - .5) + t / 2 + 3, "dim", 1)
    return y + 2 * R


# -- change
def lines(s, box, series, x=None, unit="", title="", source="", highlight=None, area=False, zero=False, fmt=None, trace=False):
    """Values over time. series: [values] or {name: [values]}; None is a gap. x: one label per value.

    Up to 4 series, or 7 when highlight= names the one that matters. area=True (one series) always starts at zero."""
    if not isinstance(series, dict): series = {"": list(series)}
    if not series or not any(v is not None for vs in series.values() for v in vs): raise ValueError("lines: no data. Leave the chart out instead of drawing an empty one.")
    hot = _picked(highlight, series, "lines"); most = 7 if hot else 4; k = len(next(iter(series.values())))
    if len(series) > most: raise ValueError(f"lines: {len(series)} series, readable up to {most}. Highlight one, or draw several small charts.")
    if any(len(v) != k for v in series.values()) or (x is not None and len(x) != k): raise ValueError("lines: every series, and x, need the same number of values. Use None for a gap.")
    if k < 2: raise ValueError("lines: one point is not a line. Write the number instead.")
    if area and len(series) > 1: raise ValueError("lines: area is for one series, because areas hide each other")
    T, S = sizes(s); bx, y, w, h = head(s, box, title, source); f = lambda v: say(v, unit, fmt)
    vs = [v for q in series.values() for v in q if v is not None]
    tk = ticks(min(0, *vs) if zero or area or min(vs) < .4 * max(vs) else min(vs), max(vs), 4 if h > 150 else 2)
    tone = {m: ("main" if m in hot else _thin(s)) if hot else c for m, c in zip(series, ["main", "pop", "dim", "dim"] + [QUIET] * 3)}
    ends = {m: max(i for i, v in enumerate(q) if v is not None) for m, q in series.items() if any(v is not None for v in q)}
    named = [m for m in ends if m]; nw = max((s.width(m, T, "bold" if m in hot else "body") for m in named), default=0); vw = max(s.width(f(series[m][e]), T, "bold") for m, e in ends.items())
    pile = bool(named) and nw + vw + 24 > w * .34; key = pile and (max(nw, vw) > w * .3 or len(named) * T * 2.7 > h - 40)  # name over value, or a key
    cold = [m for m in series if m not in hot]; dash = {m: ([None, "6 4", "2 4", "10 4 2 4", "1 3", "14 4"][cold.index(m)] if m in cold else None) if hot and key else "6 4" if i == 3 and not hot else None for i, m in enumerate(series)}
    if key:
        a = bx; y0 = y
        for m in named:
            q = s.width(m, S)
            if a > bx and a + q + 24 > bx + w: a = bx; y += S * 1.6
            s.line(a, y + 7, a + 16, y + 7, tone[m], 2.5, stroke_dasharray=dash[m]); s.text(m, a + 23, y + 7 + S * .35, S, "ink", limit=w - 24); a += q + 44
        y += 28; h -= y - y0
    tw = max(s.width(num(t), S) for t in tk) + 12.1; go = 20 if len(named) > 1 else 12; right = go + 1 + (vw if key or not named else max(vw, nw) if pile else vw + nw + 10)
    L, W, top, base = bx + tw, w - tw - right, y + 8, y + h - (S * 1.35 + 10 if x else S * .6)
    if W < 80 or base - top < 40: raise ValueError(f"lines: the plot would be {W:.0f}x{base - top:.0f}px. Make the box larger.")
    X = lambda i: L + i / (k - 1) * W
    Y = lambda v: base - (v - tk[0]) / (tk[-1] - tk[0]) * (base - top)
    for t in tk:
        s.line(L, Y(t), L + W, Y(t), "dim" if t == 0 else "line", 1); s.text(num(t), L - 12, Y(t) + S * .35, S, "dim", anchor="end")
    order = sorted(ends, key=lambda m: m in hot)
    for m in order:
        runs, cur = [], []
        for i, v in enumerate(series[m]):
            if v is None: runs.append(cur); cur = []
            else: cur.append((X(i), Y(v)))
        for r in [r for r in runs + [cur] if r]:
            if area: s.path([(r[0][0], Y(0)), *r, (r[-1][0], Y(0))], "ramp0", close=True)
            if len(r) == 1: s.circle(*r[0], 2.5, tone[m])
            else: s.path(r, None, tone[m], 2.5 if m in hot or len(series) == 1 else 2, stroke_linejoin="round", stroke_linecap="round", stroke_dasharray=dash[m], **(s.trace(1.6) if trace and (m in hot or len(series) == 1) else {}))
        e = ends[m]; s.circle(X(e), Y(series[m][e]), 4, tone[m], "bg", 1.5)
    seq = sorted(ends, key=lambda m: Y(series[m][ends[m]])); at = spread([Y(series[m][ends[m]]) for m in seq], [T * (2.9 if pile and not key else 1.35)] * len(seq), top - T * 1.4, base + T * (1.4 if pile and not key else .6))
    for m, c in zip(seq, at):
        b, on, e = c + T * .35, not hot or m in hot, ends[m]
        if abs(c - Y(series[m][e])) > 3: s.line(X(e) + 4, Y(series[m][e]), L + W + go - 3, c, tone[m], 1)
        if pile and not key: b += T * .6; s.text(m, L + W + go, b - T * 1.15, T, "ink" if on else "dim", "bold" if m in hot else "body")
        s.text(f(series[m][e]), L + W + go, b, T, "ink" if on else "dim", "bold")
        if m and not pile: s.text(m, L + W + go + 10 + vw, b, T, "ink" if on else "dim", "bold" if m in hot else "body")
    if x: _xlabels(s, [X(i) for i in range(k)], [str(v) for v in x], base + S * 1.35 + 6, S, L - tw, L + W + right)
    return y + h


def spark(s, box, values, color="main", zero=False, end=True):
    """A line the size of a word, for shape only. Write the number next to it yourself."""
    vs = [v for v in values if v is not None]; x, y, w, h = box
    if len(vs) < 2 or len(vs) < len(values): raise ValueError("spark: needs at least two values and no gaps")
    lo, hi = min(vs + [0] if zero else vs), max(vs); r = 3 if end else 1; span = (hi - lo) or 1
    p = [(x + r + i / (len(vs) - 1) * (w - 2 * r), y + h - r - ((v - lo) / span if hi > lo else .5) * (h - 2 * r)) for i, v in enumerate(vs)]
    s.path(p, None, color, 1.5, stroke_linejoin="round", stroke_linecap="round")
    if end: s.circle(*p[-1], r, color)
    return y + h


def slope(s, box, data, names, unit="", title="", source="", highlight=None, fmt=None):
    """Two moments, one line per thing: [(label, before, after)]. Shows rank changes. Up to 8. The scale is not cut to zero."""
    rows = _pairs(data, 8, "slope", 3, positive=False); hot = _picked(highlight, [r[0] for r in rows], "slope")
    T, S = sizes(s); x, y, w, h = head(s, box, title, source); f = lambda v: say(v, unit, fmt)
    lv = max(s.width(f(r[1]), T) for r in rows) + 14; rv = max(s.width(f(r[2]), T, "bold") for r in rows); nm = max(s.width(r[0], T, "bold" if r[0] in hot else "body") for r in rows)
    nm = min(nm, w * .42); a, b = x + lv, x + w - rv - nm - 26
    if b - a < 60: raise ValueError("slope: no room for the lines. Shorten the labels or widen the box.")
    s.text(names[0], a, y + S, S, "dim", anchor="end" if s.width(names[0], S) <= lv else "start"); s.text(names[1], b, y + S, S, "dim", limit=x + w - b)
    if s.width(names[0], S) > lv and a + s.width(names[0], S) + 12 > b: raise ValueError("slope: shorten the two names")
    top, bot = y + S + 20, y + h - T * .8; vs = [v for r in rows for v in r[1:]]; lo, hi = min(vs), max(vs); Y = lambda v: (top + bot) / 2 if hi == lo else bot - (v - lo) / (hi - lo) * (bot - top)
    s.line(a, top - 8, a, bot + 6, "line", 1); s.line(b, top - 8, b, bot + 6, "line", 1)
    for r in sorted(rows, key=lambda r: r[0] in hot):
        c = "main" if not hot or r[0] in hot else _thin(s)
        s.line(a, Y(r[1]), b, Y(r[2]), c, 2.5 if r[0] in hot else 1.75); s.circle(a, Y(r[1]), 3.5, c, "bg", 1.5); s.circle(b, Y(r[2]), 3.5, c, "bg", 1.5)
    for j in (1, 2):
        seq = sorted(rows, key=lambda r: (Y(r[j]), Y(r[2]))); seen = {}
        for r, c in zip(seq, spread([Y(r[j]) for r in seq], [T * 1.3] * len(seq), top - T, y + h)):
            col = "ink" if not hot or r[0] in hot else "dim"
            if j == 1: s.text(f(r[1]), a - 12, c + T * .35, T, col, anchor="end")
            else: s.text(f(r[2]), b + 12, c + T * .35, T, col, "bold"); s.text(r[0], b + 22 + rv, c + T * .35, T, col, "bold" if r[0] in hot else "body", limit=nm + 2)
    return y + h


# -- time
def _day(v):
    """A date, or "2024", "2024-03", "2024-03-05"."""
    if isinstance(v, date): return v
    try: p = [int(q) for q in str(v).split("-")]; return date(*(p + [1, 1])[:3])
    except (ValueError, TypeError): raise ValueError(f"not a date: {v!r}. Write 2024, 2024-03 or 2024-03-05.") from None


def calendar(s, box, days, title="", source="", months="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), weekdays=("Mon", "Wed", "Fri"), fmt=None):
    """One square per day. days: {"2025-03-05": 4}. Days that are missing between the first and the last count as 0. Up to 371 days."""
    got = {_day(k): v for k, v in days.items()}; T, S = sizes(s)
    if not got: raise ValueError("calendar: no days")
    if any(v is None or v < 0 for v in got.values()): raise ValueError("calendar: counts cannot be negative or None")
    a, z = min(got), max(got); start = a - timedelta(a.weekday()); weeks = (z - start).days // 7 + 1
    if (z - a).days > 370: raise ValueError(f"calendar: {(z - a).days + 1} days, readable up to 371. Show the last year.")
    x, y, w, h = head(s, box, title, source); lab = max(s.width(d, S) for d in weekdays) + 10 if weekdays else 0
    for bands in range(1, 5):
        per = math.ceil(weeks / bands); c = min((w - lab) / per, 17)
        if c >= 10.5: break
    c = min(c, (h - 34 - bands * 22) / bands / 7)
    if c < 8: raise ValueError(f"calendar: squares would be {max(c, 0):.0f}px. Give it at least {34 + bands * (22 + 7 * 10)}px of height.")
    pos = sorted(v for v in got.values() if v > 0); cuts = sorted({pos[int(q * (len(pos) - 1))] for q in (.25, .5, .75, 1)}) if pos else []
    tone = [mix(s.t.panel, s.t.line, .35), *{1: ["ramp5"], 2: ["ramp2", "ramp5"], 3: ["ramp2", "ramp3", "ramp5"], 4: ["ramp1", "ramp2", "ramp4", "ramp6"], 0: []}[len(cuts)]]
    cells, g = {}, c - max(2, c * .18); by = lambda b: y + b * (7 * c + 22) + 20
    d = a
    while d <= z:
        i = (d - start).days // 7; v = got.get(d, 0); lv = 0 if v == 0 else 1 + next(j for j, q in enumerate(cuts) if v <= q)
        cells.setdefault(lv, []).append(f"M{_n(x + lab + i % per * c)} {_n(by(i // per) + d.weekday() * c)}h{_n(g)}v{_n(g)}h-{_n(g)}z"); d += timedelta(1)
    for lv, p in sorted(cells.items()): s.path("".join(p), tone[lv])
    ends = [-1e9] * bands
    for i in range(weeks):
        first = [start + timedelta(7 * i + j) for j in range(7)]; m = next((q for q in first if q.day == 1), a if i == 0 and a.day < 15 else None)
        b, px = i // per, x + lab + i % per * c
        if m and a <= m <= z and px > ends[b] and px + s.width(months[m.month - 1], S) <= x + w: ends[b] = px + s.text(months[m.month - 1], px, by(b) - 7, S, "dim") + 8
    for b in range(bands):
        for j, t in enumerate(weekdays or ()):
            if c * 2 >= S: s.text(t, x, by(b) + (j * 2 + .5) * c - 1 + S * .35, S, "dim")
    ky, kx, f = by(bands - 1) + 7 * c + 18, x + lab, fmt or num
    for lv in range(len(cuts) + 1):  # the key gives exact ranges, so it needs no words
        lo = 0 if lv == 0 else 1 if lv == 1 else cuts[lv - 2] + 1; hi = 0 if lv == 0 else cuts[lv - 1]
        t = f(hi) if lo >= hi else f"{f(lo)}–{f(hi)}"
        s.rect(kx, ky - 5, 10, 10, tone[lv]); kx += 16 + s.text(t, kx + 16, ky + S * .35, S, "dim") + 16
    return ky + 8


def timeline(s, box, events, title="", source="", highlight=None, fmt=None, vertical=None):
    """Dated events at their true distance: [(date, label)] or [(date, label, note)]. Vertical on phones. Up to 14."""
    ev = [(*e, "")[:3] for e in events]
    if not ev: raise ValueError("timeline: no events")
    if len(ev) > 14: raise ValueError(f"timeline: {len(ev)} events, readable up to 14. Keep the ones a visitor needs.")
    hot = _picked(highlight, [e[1] for e in ev], "timeline"); ev.sort(key=lambda e: _day(e[0])); T, S = sizes(s); x, y, w, h = head(s, box, title, source)
    ts = [_day(e[0]).toordinal() for e in ev]; span = (ts[-1] - ts[0]) or 1; when = [fmt(e[0]) if fmt else str(e[0]) for e in ev]
    def dot(px, py, e): on = e[1] in hot; s.circle(px, py, 5 if on else 4, "main" if on or not hot else "bg", None if on or not hot else "dim", 1.5)
    if not (s.mobile if vertical is None else vertical):
        for bw in (170, 140, 115):  # flags on stems, in lanes above and below the axis
            put, xs = [], [x + 5 + (t - ts[0]) / span * (w - 10) for t in ts]
            for e, px, wh in zip(ev, xs, when):
                try: k, ls = broken(s, e[1], T, bw, "bold", 2); nk, nl = broken(s, e[2], S, bw, most=3) if e[2] else (S, [])
                except ValueError: break
                tw = max([s.width(wh, S)] + [s.width(l, k, "bold") for l in ls] + [s.width(l, nk) for l in nl]); H = S * 1.4 + (len(ls) * k + len(nl) * nk) * 1.35; spot = None
                for lane in range(3):
                    for up in (True, False):
                        for d in (1, -1):
                            a, b = (px, px + 9 + tw) if d > 0 else (px - 9 - tw, px)
                            if a < x or b > x + w or spot: continue
                            if all(q["up"] != up or not ((q["lane"] == lane and a < q["b"] + 14 and b > q["a"] - 14) or (q["lane"] < lane and q["a"] - 8 < px < q["b"] + 8) or (q["lane"] > lane and a - 8 < q["x"] < b + 8)) for q in put):
                                spot = dict(up=up, lane=lane, a=a, b=b, x=px, d=d, H=H, k=k, ls=ls, nk=nk, nl=nl, when=wh, e=e)
                if not spot: break
                put.append(spot)
            if len(put) < len(ev): continue
            H = max(q["H"] for q in put); ups, dns = (max((q["lane"] + 1 for q in put if q["up"] is u), default=0) for u in (True, False)); need = (ups + dns) * (H + 14) + 24
            if need > h: continue
            ax = y + ups * (H + 14) + 12; s.line(x, ax, x + w, ax, "dim", 1)
            for yr in range(_day(ev[0][0]).year + 1, _day(ev[-1][0]).year + 1): px = x + 5 + (date(yr, 1, 1).toordinal() - ts[0]) / span * (w - 10); s.line(px, ax - 3, px, ax + 3, "dim", 1)
            for q in put:
                top = ax - 14 - q["lane"] * (H + 14) - q["H"] if q["up"] else ax + 14 + q["lane"] * (H + 14)
                s.line(q["x"], ax, q["x"], top if q["up"] else top + q["H"], "line", 1); tx, an = q["x"] + 9 * q["d"], "start" if q["d"] > 0 else "end"
                s.text(q["when"], tx, top + S, S, "dim", anchor=an); yy = top + S * 1.4
                for ls, k, col, fo in ((q["ls"], q["k"], "ink", "bold"), (q["nl"], q["nk"], "dim", "body")):
                    for l in ls: s.text(l, tx, yy + k * 1.02, k, col, fo, an); yy += k * 1.35
                dot(q["x"], ax, q["e"])
            return y + need
        if vertical is False: raise ValueError(f"timeline: the labels do not fit in {w:.0f}x{h:.0f}px without touching. Make it taller, use fewer events, or vertical=True.")
    dw = max(s.width(t, S) for t in when) + 14; lx = x + dw + 24; size = []
    for e in ev:
        k, ls = broken(s, e[1], T, x + w - lx, "bold", 2); nk, nl = broken(s, e[2], S, x + w - lx, most=4) if e[2] else (S, []); size.append((len(ls) * k + len(nl) * nk) * 1.35 + 14)
    if sum(size) > h + 1: raise ValueError(f"timeline: needs {sum(size):.0f}px of height, there are {h:.0f}px")
    lo, hi = y + size[0] / 2, y + h - size[-1] / 2; at = spread([lo + (t - ts[0]) / span * (hi - lo) for t in ts], size, y, y + h); tops = [c - q / 2 + 9 for c, q in zip(at, size)]
    s.line(x + dw + 4, tops[0], x + dw + 4, tops[-1], "line", 1)
    for e, t, wh in zip(ev, tops, when):
        s.text(wh, x, t + S * .35, S, "dim"); dot(x + dw + 4, t, e); q = block(s, e[1], lx, t - T * .68, x + w - lx, T, "ink", "bold")
        if e[2]: block(s, e[2], lx, q, x + w - lx, S, "dim", most=4)
    return at[-1] + size[-1] / 2


# -- relations and distribution
def scatter(s, box, points, xname, yname, title="", source="", highlight=None, logx=False, logy=False, fmt=None):
    """[(x, y)] or [(x, y, label)]. xname and yname include the unit. Up to 400 points, 20 labels."""
    pts = [(*p, "")[:3] for p in points]
    if not pts: raise ValueError("scatter: no points")
    if len(pts) > 400: raise ValueError(f"scatter: {len(pts)} points, readable up to 400. Draw a sample and say so in the source line.")
    if sum(bool(p[2]) for p in pts) > 20: raise ValueError("scatter: more than 20 labels. Label the points you talk about and leave the others empty.")
    if any((logx and p[0] <= 0) or (logy and p[1] <= 0) for p in pts): raise ValueError("scatter: a log axis cannot show zero or less")
    hot = _picked(highlight, [p[2] for p in pts], "scatter"); T, S = sizes(s); x, y, w, h = head(s, box, title, source); f = fmt or num
    def axis(vs, log, count):
        if not log: t = ticks(0 if 0 <= min(vs) < .4 * max(vs) else min(vs), max(vs), count); return t, lambda v: (v - t[0]) / (t[-1] - t[0])
        a, b = math.floor(math.log10(min(vs))), math.ceil(math.log10(max(vs))); b = max(b, a + 1); return [10 ** i for i in range(a, b + 1)], lambda v: (math.log10(v) - a) / (b - a)
    tx, fx = axis([p[0] for p in pts], logx, 3 if s.mobile else 5); ty_, fy = axis([p[1] for p in pts], logy, 4)
    s.text(yname, x, y + S, S, "dim", limit=w); y0 = y + S + 18; L = x + max(s.width(f(t), S) for t in ty_) + 12.1; R = x + w - 10; B = y + h - S * 3.2 - 6
    if R - L < 100 or B - y0 < 60: raise ValueError("scatter: the box is too small")
    X, Y = lambda v: L + fx(v) * (R - L), lambda v: B - fy(v) * (B - y0)
    for t in ty_: s.line(L, Y(t), R, Y(t), "line", 1); s.text(f(t), L - 12, Y(t) + S * .35, S, "dim", anchor="end")
    s.line(L, B, R, B, "dim", 1); _xlabels(s, [X(t) for t in tx], [f(t) for t in tx], B + S * 1.35 + 5, S, L - 10, x + w); s.text(xname, x + w, B + S * 2.8 + 5, S, "dim", anchor="end", limit=w)
    r = 5 if len(pts) < 40 else 3; taken = [(X(p[0]) - r, Y(p[1]) - r, X(p[0]) + r, Y(p[1]) + r) for p in pts]; miss = []
    for p in sorted(pts, key=lambda p: p[2] in hot): s.circle(X(p[0]), Y(p[1]), r, "main" if not hot or p[2] in hot else _thin(s), "bg", 1)
    for p in sorted((p for p in pts if p[2]), key=lambda p: p[2] not in hot):
        px, py, tw, g = X(p[0]), Y(p[1]), s.width(p[2], S), r + 5
        for a, c in ((px + g, py), (px - g - tw, py), (px - tw / 2, py - g - 6), (px - tw / 2, py + g + 6), (px + g - 2, py - 11), (px + g - 2, py + 11), (px - g - tw + 2, py - 11), (px - g - tw + 2, py + 11)):
            b = (a - 2, c - S * .55, a + tw + 2, c + S * .55)
            if b[0] >= L and b[2] <= x + w and b[1] >= y0 - 8 and b[3] <= B and not any(b[0] < q[2] and b[2] > q[0] and b[1] < q[3] and b[3] > q[1] for q in taken): break
        else: miss.append(p[2]); continue
        taken.append(b); s.rect(b[0], b[1], b[2] - b[0], b[3] - b[1], "bg"); s.text(p[2], a, c + S * .35, S, "ink" if not hot or p[2] in hot else "dim", "bold" if p[2] in hot else "body")
    if miss: raise ValueError(f"scatter: no free place for the labels {miss}. Leave them empty or make the box larger.")
    return y + h


def histogram(s, box, values, unit="", title="", source="", bins=None, median=None, fmt=None):
    """How often each size occurs. At least 8 values. median="median" marks the middle value with that word."""
    vs = sorted(values); T, S = sizes(s)
    if len(vs) < 8: raise ValueError(f"histogram: {len(vs)} values are too few to show a shape. Use dots().")
    if bins and bins > 40: raise ValueError("histogram: up to 40 bins")
    q = lambda p: vs[int(p * (len(vs) - 1))]; width = 2 * (q(.75) - q(.25)) / len(vs) ** (1 / 3)  # Freedman-Diaconis
    edges = ticks(vs[0], vs[-1], bins or min(24 if s.mobile else 36, max(5, math.ceil((vs[-1] - vs[0]) / width) if width else 8))); step = edges[1] - edges[0]; cnt = [0] * (len(edges) - 1)
    for v in vs: cnt[min(int((v - edges[0]) / step + 1e-9), len(cnt) - 1)] += 1
    x, y, w, h = head(s, box, title, source); tk = ticks(0, max(cnt), 3); tk = [t for t in tk if t == int(t)]; f = lambda v: say(v, "", fmt)
    L = x + max(s.width(num(t), S) for t in tk) + 12.1; top, base = y + (S + 18 if median else 8), y + h - S * 1.35 - 8; W = x + w - L; bw = W / len(cnt)
    if base - top < 40: raise ValueError("histogram: not enough height")
    Y = lambda c: base - c / tk[-1] * (base - top)
    for t in tk: s.line(L, Y(t), x + w, Y(t), "dim" if t == 0 else "line", 1); s.text(num(t), L - 12, Y(t) + S * .35, S, "dim", anchor="end")
    for i, c in enumerate(cnt):
        if c: s.rect(L + i * bw + .75, Y(c), bw - 1.5, base - Y(c), "main" if not median else "ramp3")
    m = (vs[len(vs) // 2] + vs[(len(vs) - 1) // 2]) / 2
    if median:
        mx = L + (m - edges[0]) / (edges[-1] - edges[0]) * W; t = f"{median} {say(m, unit, fmt)}"; tw = s.width(t, S, "bold"); s.line(mx, top - 12, mx, base, "ink", 1.5)
        s.text(t, min(max(mx - tw / 2, L), x + w - tw), y + S, S, "ink", "bold")
    lab = [f(e) for e in edges]; lab[-1] = say(edges[-1], unit, fmt)
    _xlabels(s, [L + i * bw for i in range(len(edges))], lab, base + S * 1.35 + 5, S, L - 6, x + w)
    return y + h


# -- features
def check(s, x, y, size=12, color="main", width=2):
    """A drawn check mark centred on x, y."""
    k = size / 12; s.path([(x - 5 * k, y + .3 * k), (x - 1.6 * k, y + 3.8 * k), (x + 5 * k, y - 3.8 * k)], None, color, width, stroke_linecap="round", stroke_linejoin="round")


def matrix(s, box, cols, rows, title="", source="", highlight=None):
    """What supports what. rows: [(label, [cell, ...])]. Cells: True (check), False (short dash), "half" (open ring), or short text.

    Up to 6 columns (4 on phones) and 16 rows. Explain the ring in `source` when you use it."""
    if not rows or not cols: raise ValueError("matrix: needs rows and columns")
    if len(cols) > (4 if s.mobile else 6) or len(rows) > 16: raise ValueError(f"matrix: {len(cols)}x{len(rows)} is too large to read here (6x16, on phones 4x16). Use a Markdown table.")
    for l, c in rows:
        if len(c) != len(cols): raise ValueError(f"matrix: {l!r} has {len(c)} cells for {len(cols)} columns")
        if None in c: raise ValueError(f"matrix: {l!r} has an unknown cell. Find out, or leave the row out.")
    hot = _picked(highlight, cols, "matrix"); T, S = sizes(s); x, y, w, h = box; k = len(cols)
    longest = max(s.width(r[0], T) for r in rows); above = s.mobile and longest > w * .42; first = 0 if above else min(longest + 24, w * .46); cw = min((w - first) / k, 150)
    if not above: first = w - cw * k
    hd = [broken(s, c, S, cw - 12, "bold" if c in hot else "body", 3) for c in cols]; hh = max(len(l) for _, l in hd) * S * 1.35 + 12; x, y, w, h = head(s, box, title, source, hh + len(rows) * (60 if above else 40))
    row = min((h - hh) / len(rows), 60 if above else 40); need = 50 if above else 28
    if row < need: raise ValueError(f"matrix: needs {need * len(rows) + hh:.0f}px of height, there are {h:.0f}px")
    cx = [x + first + (i + .5) * cw for i in range(k)]
    for c, px in zip(cols, cx):
        if c in hot and not above: s.rect(px - cw / 2, y - 6, cw, hh + row * len(rows) + 6, "panel")
    for (sz, ls), c, px in zip(hd, cols, cx):
        for i, l in enumerate(ls): s.text(l, px, y + hh - 12 - (len(ls) - 1 - i) * S * 1.35, sz, "ink" if c in hot else "dim", "bold" if c in hot else "body", "middle")
    s.line(x, y + hh, x + w, y + hh, "dim", 1)
    for i, (l, cells) in enumerate(rows):
        t = y + hh + i * row; m = t + (row - 15 if above else row / 2)
        if i: s.line(x, t, x + w, t, "line", 1)
        if above: s.text(l, x, t + T + 5, T, "ink", limit=w)
        else: block(s, l, x, m, first - 16, T, "ink", middle=True, most=2 if row > 34 else 1)
        for c, px, name in zip(cells, cx, cols):
            if c is True: check(s, px, m, 12, "main" if name in hot or not hot else "dim")
            elif c is False: s.line(px - 4, m, px + 4, m, "ramp2", 1.5)
            elif c == "half": s.circle(px, m, 4.5, None, "dim", 1.5)
            else: s.text(str(c), px, m + S * .35, S, "ink", "bold" if name in hot else "body", "middle", limit=cw - 8)
    return y + hh + row * len(rows)
