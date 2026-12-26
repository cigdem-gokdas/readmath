"""Shapes from formulas. Part 1 is geometry (points in, points out), part 2 is SDF sculpting, part 3 draws on a Sheet.

box is always (x, y, w, h) in pixels. Every seed can be a number or a string, so a username gives its own picture.
draw_* functions return anchors, [(x, y, text_anchor)], one per value and in the same order, so labels can follow the data.
"""
import math, random
from collections import Counter, defaultdict
from functools import lru_cache
from . import type as ty
from .color import mix
from .svg import d, n, smooth

TAU, GOLDEN = math.tau, math.pi * (3 - math.sqrt(5))


# ---------------------------------------------------------------- 1. geometry
def lerp(a, b, t): return a + (b - a) * t
def clamp(v, a=0., b=1.): return a if v < a else b if v > b else v


def fit(lines, box, keep=True):
    """Scale a list of points, or a list of polylines, into a box. keep: hold the aspect ratio."""
    many = bool(lines) and not isinstance(lines[0][0], (int, float))
    ls = lines if many else [lines]
    xs, ys = [p[0] for l in ls for p in l], [p[1] for l in ls for p in l]
    x, y, w, h = box; x0, y0 = min(xs), min(ys); dx, dy = max(xs) - x0 or 1e-9, max(ys) - y0 or 1e-9
    kx, ky = w / dx, h / dy
    if keep: kx = ky = min(kx, ky)
    ox, oy = x + (w - dx * kx) / 2, y + (h - dy * ky) / 2
    out = [[(ox + (p[0] - x0) * kx, oy + (p[1] - y0) * ky) for p in l] for l in ls]
    return out if many else out[0]


def simplify(p, tol=.25):
    """Drop points that lie within tol of the line through their neighbours (Ramer, Douglas, Peucker)."""
    if len(p) < 3: return list(p)
    keep, stack = {0, len(p) - 1}, [(0, len(p) - 1)]
    while stack:
        a, b = stack.pop(); (x0, y0), (x1, y1) = p[a], p[b]; dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
        far, at = tol, None
        for i in range(a + 1, b):
            q = abs((p[i][0] - x0) * dy - (p[i][1] - y0) * dx) / L if L > 1e-9 else math.hypot(p[i][0] - x0, p[i][1] - y0)
            if q > far: far, at = q, i
        if at: keep.add(at); stack += [(a, at), (at, b)]
    return [p[i] for i in sorted(keep)]


def parametric(f, a, b, steps=400):
    """Points f(t) = (x, y) for t from a to b."""
    return [tuple(f(a + (b - a) * i / steps)) for i in range(steps + 1)]


def polar(f, cx=0, cy=0, r=1, a=0, b=TAU, steps=400):
    """Points at radius r * f(angle) around (cx, cy)."""
    return parametric(lambda t: (cx + r * f(t) * math.cos(t), cy + r * f(t) * math.sin(t)), a, b, steps)


def rose(k, cx=0, cy=0, r=1, steps=720):
    """r = cos(k a). Odd k gives k petals, even k gives 2k."""
    return polar(lambda a: math.cos(k * a), cx, cy, r, 0, TAU, steps)


def maurer(k, step, cx=0, cy=0, r=1):
    """Maurer rose: 361 points of r = sin(k a), taken every `step` degrees and joined by straight lines."""
    return [(cx + r * math.sin(k * a) * math.cos(a), cy + r * math.sin(k * a) * math.sin(a)) for a in (math.radians(i * step) for i in range(361))]


def petal(cx, cy, length, angle, half, fullness=.6, steps=28):
    """One petal of a rose: r = length * cos(pi a / 2 half) ^ fullness, pointing at `angle`."""
    f = lambda i: (-1 + 2 * i / steps)
    return [(cx + length * c * math.cos(angle + half * u), cy + length * c * math.sin(angle + half * u))
            for u in map(f, range(steps + 1)) for c in [max(0, math.cos(math.pi / 2 * u)) ** fullness]]


def superformula(m, n1, n2, n3, cx=0, cy=0, r=1, turn=0, steps=360):
    """Gielis: r = (|cos(m a/4)|^n2 + |sin(m a/4)|^n3) ^ (-1/n1), scaled so the widest point is r."""
    q = [(abs(math.cos(m * a / 4)) ** n2 + abs(math.sin(m * a / 4)) ** n3) ** (-1 / n1) for a in (TAU * i / steps for i in range(steps))]
    k = r / max(q)
    return [(cx + k * v * math.cos(TAU * i / steps + turn), cy + k * v * math.sin(TAU * i / steps + turn)) for i, v in enumerate(q)]


def lissajous(a, b, phase, box, steps=600):
    """x = sin(a t + phase), y = sin(b t)."""
    x, y, w, h = box
    return parametric(lambda t: (x + w / 2 * (1 + math.sin(a * t + phase)), y + h / 2 * (1 + math.sin(b * t))), 0, TAU, steps)


def harmonograph(seed, box, turns=26, steps=2600):
    """Two pendulums per axis: x = sum of A sin(f t + p) e^(-c t). Frequencies sit close to small whole numbers."""
    R = random.Random(seed); fx, fy = R.choice([(2, 3), (3, 2), (1, 2), (3, 4), (2, 1), (4, 3), (3, 5)])
    pen = [(f + R.uniform(-.012, .012), R.uniform(0, TAU), R.uniform(.006, .014), amp) for f, amp in ((fx, 1), (fy, R.uniform(.25, .6)), (fy, 1), (fx, R.uniform(.25, .6)))]
    at = lambda t, ps: sum(A * math.sin(f * t + p) * math.exp(-c * t) for f, p, c, A in ps)
    return fit(parametric(lambda t: (at(t, pen[:2]), at(t, pen[2:])), 0, TAU * turns, steps), box)


def spirograph(R, r, pen, cx=0, cy=0, size=1, outside=False, steps=None):
    """A circle r rolling inside R (hypotrochoid) or outside it (epitrochoid). R and r are whole numbers, so the curve closes."""
    turns = r // math.gcd(R, r); q, sg = (R + r, -1) if outside else (R - r, 1); k = size / (abs(q) + pen)
    return parametric(lambda t: (cx + k * (q * math.cos(t) + sg * pen * math.cos(q / r * t)), cy + k * (q * math.sin(t) - pen * math.sin(q / r * t))),
                      0, TAU * turns, steps or min(2400, 120 * turns))


def phyllotaxis(count, cx=0, cy=0, r=1, angle=GOLDEN):
    """Sunflower seeds: seed i sits at angle i * 137.5 degrees and radius r * sqrt(i / count)."""
    return [(cx + q * math.cos(i * angle), cy + q * math.sin(i * angle)) for i in range(count) for q in [r * math.sqrt((i + .5) / count)]]


def fermat_spiral(turns, cx=0, cy=0, r=1, steps=500):
    """r = sqrt(a), both arms, one continuous line through the centre."""
    arm = polar(lambda a: math.sqrt(a / (TAU * turns)), cx, cy, r, 0, TAU * turns, steps // 2)
    return [(2 * cx - x, 2 * cy - y) for x, y in reversed(arm)] + arm[1:]


def log_spiral(turns, growth, cx=0, cy=0, r=1, turn=0, steps=300):
    """r = e^(growth a), scaled so the end is at radius r. growth .306 is the golden spiral."""
    end = TAU * turns
    return [(cx + (x - cx) * math.cos(turn) - (y - cy) * math.sin(turn), cy + (x - cx) * math.sin(turn) + (y - cy) * math.cos(turn))
            for x, y in polar(lambda a: math.exp(growth * (a - end)), cx, cy, r, 0, end, steps)]


def butterfly(box, turns=6, steps=1500):
    """Temple Fay: r = e^sin(a) - 2 cos(4a) + sin((2a - pi) / 24)^5."""
    f = lambda a: math.exp(math.sin(a)) - 2 * math.cos(4 * a) + math.sin((2 * a - math.pi) / 24) ** 5
    return fit([(x, -y) for x, y in polar(f, 0, 0, 1, 0, TAU * turns, steps)], box)


def _stitch(links):
    """Join pairs of keys into chains. Returns [(keys, closed)]."""
    near = defaultdict(list)
    for i, (a, b) in enumerate(links): near[a].append((i, b)); near[b].append((i, a))
    used, out = set(), []
    for start in [k for k in near if len(near[k]) == 1] + list(near):
        while True:
            chain, k = [start], start
            while True:
                nxt = next(((i, b) for i, b in near[k] if i not in used), None)
                if not nxt: break
                used.add(nxt[0]); k = nxt[1]; chain.append(k)
            if len(chain) < 2: break
            closed = chain[0] == chain[-1] and len(chain) > 2
            out.append((chain[:-1] if closed else chain, closed))
    return out


def contour(f, box, levels, nx=80, ny=60, closed=False):
    """Marching squares. Lines where f(x, y) equals each level: {level: [(points, is_closed)]}. f gets pixel coordinates.

    closed: also follow the box edge, so each level is a fillable region where f >= level (use fill_rule="evenodd").
    """
    x, y, w, h = box
    xs, ys = [x + w * i / nx for i in range(nx + 1)], [y + h * j / ny for j in range(ny + 1)]
    g = [[f(a, b) for a in xs] for b in ys]
    if closed:
        low = min(map(min, g)) - 1e6; xs, ys = [x] + xs + [x + w], [y] + ys + [y + h]
        g = [[low] * len(xs)] + [[low] + r + [low] for r in g] + [[low] * len(xs)]
    out = {}
    for lv in levels:
        links, pos = [], {}
        def cut(i, j, down):
            a, b = g[j][i], g[j + 1][i] if down else g[j][i + 1]; t = clamp((lv - a) / (b - a)); key = (i, j, down)
            pos[key] = (xs[i], lerp(ys[j], ys[j + 1], t)) if down else (lerp(xs[i], xs[i + 1], t), ys[j])
            return key
        for j in range(len(ys) - 1):
            up, lo = g[j], g[j + 1]
            for i in range(len(xs) - 1):
                c = (up[i] >= lv) | (up[i + 1] >= lv) << 1 | (lo[i + 1] >= lv) << 2 | (lo[i] >= lv) << 3
                if c in (0, 15): continue
                T, R, B, L = (i, j, 0), (i + 1, j, 1), (i, j + 1, 0), (i, j, 1)
                if c in (5, 10): pairs = [(L, T), (R, B)] if (c == 5) != ((up[i] + up[i + 1] + lo[i] + lo[i + 1]) / 4 >= lv) else [(T, R), (B, L)]
                else: pairs = [{1: (L, T), 14: (L, T), 2: (T, R), 13: (T, R), 4: (R, B), 11: (R, B), 8: (B, L), 7: (B, L), 3: (L, R), 12: (L, R), 6: (T, B), 9: (T, B)}[c]]
                links += [(cut(*a), cut(*b)) for a, b in pairs]
        out[lv] = [([pos[k] for k in ch], cl) for ch, cl in _stitch(links)]
    return out


def noise(seed=0):
    """Smooth value noise: returns f(x, y) in 0..1. Random lattice values, blended with 3t^2 - 2t^3."""
    R = random.Random(seed); v = [R.random() for _ in range(256)]; p = list(range(256)); R.shuffle(p)
    def f(x, y):
        i, j = math.floor(x), math.floor(y); u, w = x - i, y - j; u, w = u * u * (3 - 2 * u), w * w * (3 - 2 * w)
        at = lambda a, b: v[p[(p[a & 255] + b) & 255]]
        return lerp(lerp(at(i, j), at(i + 1, j), u), lerp(at(i, j + 1), at(i + 1, j + 1), u), w)
    return f


def flow(box, angle, gap=9, step=3, longest=260, shortest=24, seed=0):
    """Streamlines of a direction field, evenly spaced. angle(x, y) gives radians. A line stops when it comes near another."""
    x0, y0, w, h = box; taken, cell = {}, gap * .62
    key = lambda x, y: (int((x - x0) / cell), int((y - y0) / cell))
    def free(x, y, me):
        i, j = key(x, y)
        return all((x - a) ** 2 + (y - b) ** 2 > (gap * .8) ** 2 or who == me for di in (-1, 0, 1, -2, 2) for dj in (-1, 0, 1, -2, 2) for a, b, who in taken.get((i + di, j + dj), ()))
    R = random.Random(seed); starts = [(x0 + (i + .5) * gap, y0 + (j + .5) * gap) for i in range(int(w / gap)) for j in range(int(h / gap))]; R.shuffle(starts)
    out = []
    for me, (sx, sy) in enumerate(starts):
        if not free(sx, sy, me): continue
        halves = []
        for sign in (1, -1):
            x, y, half = sx, sy, []
            while len(half) * step < longest / 2:
                a = angle(x, y); x += sign * step * math.cos(a); y += sign * step * math.sin(a)
                if not (x0 <= x <= x0 + w and y0 <= y <= y0 + h and free(x, y, me)): break
                half.append((x, y))
            halves.append(half)
        line = halves[1][::-1] + [(sx, sy)] + halves[0]
        if len(line) * step < shortest: continue
        for x, y in line: taken.setdefault(key(x, y), []).append((x, y, me))
        out.append(line)
    return out


ATTRACTORS = {  # name: (map, a, b, c, d)
    "clifford": ("clifford", -1.4, 1.6, 1.0, .7), "veil": ("clifford", 1.7, 1.7, .6, 1.2), "wing": ("clifford", -1.7, 1.3, -.1, -1.21),
    "dejong": ("dejong", 1.4, -2.3, 2.4, -2.1), "shell": ("dejong", -2.7, -.09, -.86, -2.2), "smoke": ("dejong", 2.01, -2.53, 1.61, -.33)}


def attractor(name, box, cell=3, iterations=160000):
    """Strange attractor as density. clifford: x' = sin(a y) + c cos(a x), y' = sin(b x) + d cos(b y).
    dejong: x' = sin(a y) - cos(b x), y' = sin(c x) - cos(d y). Returns [(x, y, density 0..1)] on a grid of `cell` px."""
    kind, a, b, c, e = ATTRACTORS[name] if isinstance(name, str) else name
    sin, cos, x, y, pts = math.sin, math.cos, .1, .1, []
    for _ in range(iterations):
        x, y = (sin(a * y) + c * cos(a * x), sin(b * x) + e * cos(b * y)) if kind == "clifford" else (sin(a * y) - cos(b * x), sin(c * x) - cos(e * y))
        pts.append((x, y))
    X, Y, w, h = box; hits = Counter((min(int((px - X) / cell), int(w / cell) - 1), min(int((py - Y) / cell), int(h / cell) - 1)) for px, py in fit(pts[50:], box)); top = math.log1p(max(hits.values()))
    return [(X + i * cell + cell / 2, Y + j * cell + cell / 2, math.log1p(v) / top) for (i, j), v in sorted(hits.items(), key=lambda q: q[0][::-1])]


def lorenz(box, steps=5200, dt=.007, yaw=.0):
    """dx = 10(y - x), dy = x(28 - z) - y, dz = xy - 8z/3, seen from the side."""
    x, y, z, out = .1, .5, 20., []
    for i in range(steps + 400):
        x, y, z = x + dt * 10 * (y - x), y + dt * (x * (28 - z) - y), z + dt * (x * y - 8 / 3 * z)
        if i >= 400: out.append((x * math.cos(yaw) + y * math.sin(yaw), -z))
    return fit(out, box)


LSYSTEMS = {  # name: (axiom, rules, degrees, first heading)
    "plant": ("X", {"X": "F-[[X]+X]+F[+FX]-X", "F": "FF"}, 23, -78), "bush": ("F", {"F": "FF+[+F-F-F]-[-F+F+F]"}, 22.5, -90),
    "dragon": ("F", {"F": "F+G", "G": "F-G"}, 90, 0), "hilbert": ("A", {"A": "+BF-AFA-FB+", "B": "-AF+BFB+FA-"}, 90, 0),
    "koch": ("F--F--F", {"F": "F+F--F+F"}, 60, 0), "gosper": ("F", {"F": "F-G--G+F++FF+G-", "G": "+F-GG--G-F++F+G"}, 60, 0)}


def lsystem(name, depth, box=None, jitter=0, seed=0):
    """Rewrite a string `depth` times, then walk it: F G draw, + - turn, [ ] branch. Returns [(points, branch level)]."""
    word, rules, deg, head = LSYSTEMS[name] if isinstance(name, str) else name
    for _ in range(depth): word = "".join(rules.get(c, c) for c in word)
    R = random.Random(seed); x = y = 0.; a = math.radians(head); stack, out, cur, lv = [], [], [(0., 0.)], 0
    for c in word:
        if c in "FG": x += math.cos(a); y += math.sin(a); cur.append((x, y))
        elif c in "+-": a += (1 if c == "+" else -1) * math.radians(deg * (1 + R.uniform(-jitter, jitter)))
        elif c == "[": stack.append((x, y, a, cur, lv)); cur = [(x, y)]; lv += 1
        elif c == "]":
            if len(cur) > 1: out.append((cur, lv))
            x, y, a, cur, lv = stack.pop()
    if len(cur) > 1: out.append((cur, lv))
    if box: out = list(zip(fit([p for p, _ in out], box), [l for _, l in out]))
    return out


def tree(tips, box, seed=0, stagger=0.):
    """A branching plant with exactly `tips` ends, evenly spaced from left to right under an arc. Limbs are quadratic Bezier curves.
    stagger: every second end sits this many pixels lower, which leaves room for labels. Returns (limbs [(points, tips carried)], ends [(x, y, angle)])."""
    R = random.Random(seed); x, y, w, h = box; gap = w / tips; limbs, ends = [], [None] * tips
    at = [(x + gap * (i + .5 + R.uniform(-.1, .1)), y + h * .2 * abs(2 * (i + .5) / tips - 1) ** 2 + stagger * (i % 2)) for i in range(tips)]
    def grow(px, py, lo, hi):
        k = hi - lo; mx = sum(p[0] for p in at[lo:hi]) / k; low = max(p[1] for p in at[lo:hi]); up = 1 - .68 * (k / tips) ** .75
        cx, cy = at[lo] if k == 1 else (lerp(x + w / 2, mx, .9), y + h - up * (y + h - low)); q = (lerp(px, cx, .75), lerp(py, cy, .35))
        limbs.append(([tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip((px, py), q, (cx, cy))) for t in (i / 6 for i in range(7))], k))
        if k == 1: ends[lo] = (cx, cy, math.atan2(cy - q[1], cx - q[0])); return
        mid = lo + max(1, min(k - 1, round(k * R.uniform(.4, .6)))); grow(cx, cy, lo, mid); grow(cx, cy, mid, hi)
    grow(x + w * (.5 + R.uniform(-.06, .06)), y + h, 0, tips); return limbs, ends


def pack(values, box, gap=3):
    """Circles with area proportional to value, packed around the centre. Returns [(x, y, r)] in the order of the values."""
    order = sorted(range(len(values)), key=lambda i: -values[i]); rs = [math.sqrt(max(v, 1e-9)) for v in values]
    pad = gap * math.sqrt(sum(r * r for r in rs)) / min(box[2:]); put = []; X0 = Y0 = X1 = Y1 = 0
    for i in order:
        r = rs[i] + pad
        spots = [(q[0] + (q[2] + r) * math.cos(TAU * k / 24), q[1] + (q[2] + r) * math.sin(TAU * k / 24)) for q in put for k in range(24)] or [(0, 0)]
        for a in range(len(put)):
            for b in range(a + 1, len(put)):
                (x0, y0, r0), (x1, y1, r1) = put[a], put[b]; D = math.hypot(x1 - x0, y1 - y0); A, B = r0 + r, r1 + r
                if D > A + B: continue
                u = (A * A - B * B + D * D) / (2 * D); v = math.sqrt(max(0, A * A - u * u)); ex, ey = (x1 - x0) / D, (y1 - y0) / D
                spots += [(x0 + u * ex - s * v * ey, y0 + u * ey + s * v * ex) for s in (1, -1)]
        size = lambda p: max((max(X1, p[0] + r) - min(X0, p[0] - r)) / box[2], (max(Y1, p[1] + r) - min(Y0, p[1] - r)) / box[3])
        spots.sort(key=lambda p: (round(size(p), 4), p[0] ** 2 + p[1] ** 2))  # first the spot that keeps the whole picture smallest in this box
        x, y = next(p for p in spots if all(math.hypot(p[0] - q[0], p[1] - q[1]) >= q[2] + r - 1e-6 for q in put)); put.append((x, y, r))
        X0, Y0, X1, Y1 = min(X0, x - r), min(Y0, y - r), max(X1, x + r), max(Y1, y + r)
    x0, y0 = min(x - r for x, y, r in put), min(y - r for x, y, r in put); w, h = max(x + r for x, y, r in put) - x0, max(y + r for x, y, r in put) - y0
    k = min(box[2] / w, box[3] / h); ox, oy = box[0] + (box[2] - w * k) / 2, box[1] + (box[3] - h * k) / 2; out = [None] * len(values)
    for i, (x, y, r) in zip(order, put): out[i] = (ox + (x - x0) * k, oy + (y - y0) * k, (r - pad) * k)
    return out


def _area(p):
    """Signed area and centroid of a polygon."""
    A = cx = cy = 0
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]): c = x0 * y1 - x1 * y0; A += c; cx += (x0 + x1) * c; cy += (y0 + y1) * c
    return (A / 2, cx / (3 * A), cy / (3 * A)) if abs(A) > 1e-9 else (0, *p[0])


def _clip(p, a, b, c):
    """Keep the part of a convex polygon where a x + b y <= c."""
    out = []
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        s, t = a * x0 + b * y0 - c, a * x1 + b * y1 - c
        if s <= 0: out.append((x0, y0))
        if (s < 0) != (t < 0) and s != t: q = s / (s - t); out.append((x0 + (x1 - x0) * q, y0 + (y1 - y0) * q))
    return out


def voronoi(values, box, seed=0, rounds=70, frame=None):
    """Voronoi cells whose areas are proportional to the values (a power diagram, relaxed). Equal values give a plain relaxed Voronoi.
    frame: a convex outline to fill instead of the box. Returns one polygon per value."""
    x, y, w, h = box; frame = frame or [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]; R = random.Random(seed)
    full = abs(_area(frame)[0]); share = [v / sum(values) * full for v in values]
    at = [(x + w * R.uniform(.2, .8), y + h * R.uniform(.2, .8)) for _ in values]; wt = [0.] * len(at); cells = []
    for step in range(rounds):
        cells = []
        for i, (px, py) in enumerate(at):
            c = frame
            for j, (qx, qy) in enumerate(at):
                if i != j and c: c = _clip(c, 2 * (qx - px), 2 * (qy - py), qx * qx + qy * qy - px * px - py * py + wt[i] - wt[j])
            cells.append(c)
        if step == rounds - 1: break
        for i, c in enumerate(cells):
            if len(c) < 3: wt[i] += share[i] * .5; at[i] = (lerp(at[i][0], x + w / 2, .1), lerp(at[i][1], y + h / 2, .1)); continue
            A, cx, cy = _area(c); at[i] = (cx, cy); wt[i] += (share[i] - abs(A)) * .35
        lo = min(wt); wt = [q - lo for q in wt]
    return cells


def truchet(box, cols, rows, bits=None, seed=0, steps=5):
    """Smith's quarter-circle tiles joined into long lines. bits: 0 or 1 per tile, row by row. Returns [(points, closed)]."""
    x, y, w, h = box; R = random.Random(seed); u, v = w / cols, h / rows; links, mid = [], {}
    for j in range(rows):
        for i in range(cols):
            T, Rr, B, L = (2 * i + 1, 2 * j), (2 * i + 2, 2 * j + 1), (2 * i + 1, 2 * j + 2), (2 * i, 2 * j + 1)
            on = bits[(j * cols + i) % len(bits)] if bits else R.random() < .5
            for a, b, (cx, cy) in (((T, L, (i, j)), (B, Rr, (i + 1, j + 1))) if on else ((T, Rr, (i + 1, j)), (B, L, (i, j + 1)))):
                a0, a1 = (math.atan2(p[1] / 2 - cy, p[0] / 2 - cx) for p in (a, b)); a1 += TAU * round((a0 - a1) / TAU)
                arc = [(x + u * (cx + .5 * math.cos(q)), y + v * (cy + .5 * math.sin(q))) for q in (lerp(a0, a1, t / steps) for t in range(steps + 1))]
                mid[a, b], mid[b, a] = arc, arc[::-1]; links.append((a, b))
    return [([p for a, b in zip(ch, ch[1:] + ch[:1] if cl else ch[1:]) for p in mid[a, b][:-1]] + ([] if cl else [mid[ch[-2], ch[-1]][-1]]), cl) for ch, cl in _stitch(links)]


def view3d(p, yaw=.6, pitch=.5, far=6):
    """Turn a 3D point and project it with perspective. Returns (x, y, depth); larger depth is nearer."""
    x, y, z = p; x, z = x * math.cos(yaw) - z * math.sin(yaw), x * math.sin(yaw) + z * math.cos(yaw)
    y, z = y * math.cos(pitch) - z * math.sin(pitch), y * math.sin(pitch) + z * math.cos(pitch); k = far / (far - z) if far else 1
    return x * k, -y * k, z


def surface(f, nu, nv, box, yaw=.6, pitch=.5, far=6, light=(-.45, .65, .62), cull=False):
    """Patches of f(u, v) = (x, y, z), u and v in 0..1, sorted far to near: [(four points, light 0..1, depth 0..1)]."""
    P = [[view3d(f(i / nu, j / nv), yaw, pitch, far) for j in range(nv + 1)] for i in range(nu + 1)]
    flat = fit([p[:2] for r in P for p in r], box); L = math.hypot(*light) if len(light) == 2 else math.sqrt(sum(q * q for q in light)); out = []
    zs = [p[2] for r in P for p in r]; z0, dz = min(zs), max(zs) - min(zs) or 1; at = lambda i, j: flat[i * (nv + 1) + j]
    for i in range(nu):
        for j in range(nv):
            a, b, c, e = P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]
            p, q = [c[k] - a[k] for k in range(3)], [e[k] - b[k] for k in range(3)]
            m = (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]); s = math.sqrt(sum(k * k for k in m)) or 1
            if cull and m[2] * cull < 0: continue
            if m[2] < 0: s = -s
            lit = clamp((m[0] * light[0] - m[1] * light[1] + m[2] * light[2]) / s / L)
            out.append(([at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], lit, ((a[2] + b[2] + c[2] + e[2]) / 4 - z0) / dz))
    return sorted(out, key=lambda q: q[2])


def tube(curve, radius, side=None):
    """A tube around a closed 3D curve c(t), t in 0..1, as a surface function for surface(). side(t): a vector that is never along the
    curve; it keeps the skin from twisting. Default: the direction of curvature."""
    unit = lambda v: [q / (math.sqrt(sum(k * k for k in v)) or 1) for q in v]
    cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    @lru_cache(None)
    def frame(u):
        c, e, b = curve(u), curve(u + 1e-3), curve(u - 1e-3); T = unit([p - q for p, q in zip(e, b)])
        N = unit(cross(T, unit(cross(side(u) if side else [p + q - 2 * r for p, q, r in zip(e, b, c)], T)))); return c, N, cross(T, N)
    def f(u, v):
        c, N, B = frame(u); a = TAU * v
        return tuple(c[k] + radius * (math.cos(a) * N[k] + math.sin(a) * B[k]) for k in range(3))
    return f


def torus_knot(p=2, q=3, tube_radius=.42):
    """The curve that winds p times around the axis and q times through the hole: r = 2 + cos(q a), z = sin(q a)."""
    out = lambda t: (math.cos(q * TAU * t) * math.cos(p * TAU * t), math.cos(q * TAU * t) * math.sin(p * TAU * t), math.sin(q * TAU * t))  # away from the core circle
    return tube(lambda t: tuple(a + b for a, b in zip(out(t), (2 * math.cos(p * TAU * t), 2 * math.sin(p * TAU * t), 0))), tube_radius, out)


def torus(u, v, r=.42):
    """x = (1 + r cos v) cos u, z = (1 + r cos v) sin u, y = r sin v."""
    a, b = TAU * u, TAU * v; return (1 + r * math.cos(b)) * math.cos(a), r * math.sin(b), (1 + r * math.cos(b)) * math.sin(a)


def mobius(u, v, width=.9):
    """A strip with half a twist: s = width (v - 1/2), x = (1 + s cos(u/2)) cos u ..."""
    a, s = TAU * u, width * (v - .5); return (1 + s * math.cos(a / 2)) * math.cos(a), s * math.sin(a / 2), (1 + s * math.cos(a / 2)) * math.sin(a)


def epicycles(points, circles=24, samples=256):
    """Fourier series of a closed outline: c_k = mean of z(t) e^(-2 pi i k t). Returns (centre, [(turns, radius, phase)] large first)."""
    p = list(points) + [points[0]]; L = [0.]
    for a, b in zip(p, p[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    z, j = [], 0
    for i in range(samples):
        t = L[-1] * i / samples
        while L[j + 1] < t: j += 1
        q = (t - L[j]) / (L[j + 1] - L[j] or 1); z.append(complex(lerp(p[j][0], p[j + 1][0], q), lerp(p[j][1], p[j + 1][1], q)))
    half = min(samples // 2 - 1, max(circles, 20))
    c = {k: sum(v * complex(math.cos(TAU * k * i / samples), -math.sin(TAU * k * i / samples)) for i, v in enumerate(z)) / samples for k in range(-half, half + 1)}
    arms = sorted(((k, abs(v), math.atan2(v.imag, v.real)) for k, v in c.items() if k), key=lambda a: -a[1])[:circles]
    return (c[0].real, c[0].imag), arms


def epicycle_path(centre, arms, steps=400):
    """The outline that a set of epicycles draws in one turn."""
    return [(centre[0] + sum(r * math.cos(k * t + a) for k, r, a in arms), centre[1] + sum(r * math.sin(k * t + a) for k, r, a in arms)) for t in (TAU * i / steps for i in range(steps))]


def hyperbolic(p=7, q=3, cx=0, cy=0, r=1, smallest=.012, most=700):
    """Tiling {p, q} of the Poincare disk, made by reflecting one polygon in its own sides. Needs (p-2)(q-2) > 4.
    Returns [(corner points, side arcs [(radius, sweep)], depth)] from the centre outward."""
    if (p - 2) * (q - 2) <= 4: raise ValueError(f"{{{p},{q}}} does not fit in the hyperbolic plane: (p-2)(q-2) must be above 4")
    v = math.sqrt(math.cos(math.pi / p + math.pi / q) / math.cos(math.pi / p - math.pi / q))
    first = [(v * math.cos(TAU * (i + .5) / p - math.pi / 2), v * math.sin(TAU * (i + .5) / p - math.pi / 2)) for i in range(p)]
    def side(a, b):
        det = a[0] * b[1] - a[1] * b[0]
        if abs(det) < 1e-9: return None
        m, k = (a[0] ** 2 + a[1] ** 2 + 1) / 2, (b[0] ** 2 + b[1] ** 2 + 1) / 2; x, y = (m * b[1] - k * a[1]) / det, (k * a[0] - m * b[0]) / det
        return x, y, x * x + y * y - 1
    def flip(z, a, b):
        c = side(a, b)
        if not c: t = 2 * (z[0] * a[0] + z[1] * a[1]) / (a[0] ** 2 + a[1] ** 2); return t * a[0] - z[0], t * a[1] - z[1]
        s = c[2] / ((z[0] - c[0]) ** 2 + (z[1] - c[1]) ** 2); return c[0] + s * (z[0] - c[0]), c[1] + s * (z[1] - c[1])
    mid = lambda t: (sum(x for x, _ in t) / p, sum(y for _, y in t) / p)
    seen, queue, i = {(0, 0)}, [(first, 0)], 0
    while i < len(queue) and len(queue) < most:
        t, dep = queue[i]; i += 1
        for a, b in zip(t, t[1:] + t[:1]):
            u = [flip(z, a, b) for z in t]; m = mid(u); key = (round(m[0], 3), round(m[1], 3))
            if key in seen or max(math.dist(m, z) for z in u) < smallest: continue
            seen.add(key); queue.append((u, dep + 1))
    out = []
    for t, dep in queue:
        arcs = []
        for a, b in zip(t, t[1:] + t[:1]):
            c = side(a, b); arcs.append((math.sqrt(c[2]) * r, int((a[0] - c[0]) * (b[1] - c[1]) - (a[1] - c[1]) * (b[0] - c[0]) > 0)) if c else (0, 0))
        out.append(([(cx + r * x, cy + r * y) for x, y in t], arcs, dep))
    return out


def random_walk(steps, seed=0, pull=.02):
    """Brownian line: v' = v (1 - pull) + a normal step. pull draws it back to zero."""
    R, v, out = random.Random(seed), 0., []
    for _ in range(steps): v = v * (1 - pull) + R.gauss(0, 1); out.append(v)
    return out


def force_layout(count, links, box, seed=0, rounds=300, weights=None):
    """Fruchterman and Reingold: nodes push with k^2/d, links pull with d^2/k. Returns [(x, y)]."""
    R = random.Random(seed); asp = box[2] / box[3]; at = [[R.uniform(-1, 1) * asp, R.uniform(-1, 1)] for _ in range(count)]
    k = 1.5 * math.sqrt(asp / max(1, count)); weights = weights or [1] * count
    for step in range(rounds):
        mv = [[-p[0] * .35 / asp, -p[1] * .35 * asp] for p in at]
        for i in range(count):
            for j in range(i):
                dx, dy = at[i][0] - at[j][0], at[i][1] - at[j][1]; q = k * k * math.sqrt(weights[i] * weights[j]) / (dx * dx + dy * dy + 1e-4)
                mv[i][0] += dx * q; mv[i][1] += dy * q; mv[j][0] -= dx * q; mv[j][1] -= dy * q
        for i, j in links:
            dx, dy = at[i][0] - at[j][0], at[i][1] - at[j][1]; q = math.hypot(dx, dy) / k
            mv[i][0] -= dx * q; mv[i][1] -= dy * q; mv[j][0] += dx * q; mv[j][1] += dy * q
        heat = .12 * (1 - step / rounds) + .002
        for p, m in zip(at, mv): L = math.hypot(*m) or 1; s = min(L, heat) / L; p[0] += m[0] * s; p[1] += m[1] * s
    return fit([tuple(p) for p in at], box, keep=False)


def automaton(rule=30, cols=61, rows=30, start=None):
    """Wolfram's one-dimensional automaton: the next cell is bit (4 left + 2 self + right) of `rule`.
    start: None for one cell, a list of bits, or a text, whose bytes become the first row."""
    if isinstance(start, str): b = "".join(f"{c:08b}" for c in start.encode()); row = [0] * cols; o = max(0, (cols - len(b)) // 2); row[o:o + len(b)] = map(int, b); row = row[:cols]
    elif start: row = [int(bool(start[i % len(start)])) for i in range(cols)]
    else: row = [int(i == cols // 2) for i in range(cols)]
    out = [row]
    for _ in range(rows - 1): row = [rule >> (4 * row[i - 1] + 2 * row[i] + row[(i + 1) % cols]) & 1 for i in range(cols)]; out.append(row)
    return out


# ---------------------------------------------------------------- 2. sculpting with signed distance functions
class SDF:
    """A shape as a function: distance to its edge, negative inside. Space is -1..1 with y pointing up.

    a | b joins, a - b cuts, a & b keeps the overlap. Every method returns a new shape.
    """
    __slots__ = ("f",)
    def __init__(self, f): self.f = f
    def __call__(self, x, y): return self.f(x, y)
    def __or__(self, o): a, b = self.f, o.f; return SDF(lambda x, y: min(a(x, y), b(x, y)))
    def __and__(self, o): a, b = self.f, o.f; return SDF(lambda x, y: max(a(x, y), b(x, y)))
    def __sub__(self, o): a, b = self.f, o.f; return SDF(lambda x, y: max(a(x, y), -b(x, y)))

    def blend(self, o, k=.1):
        """Join with a soft fillet of size k (polynomial smooth minimum)."""
        a, b = self.f, o.f
        def f(x, y): p, q = a(x, y), b(x, y); h = max(k - abs(p - q), 0) / k; return min(p, q) - h * h * k / 4
        return SDF(f)

    def move(self, dx, dy): a = self.f; return SDF(lambda x, y: a(x - dx, y - dy))
    def turn(self, deg):
        """Rotate counter-clockwise around the origin."""
        a, c, s = self.f, math.cos(math.radians(deg)), math.sin(math.radians(deg)); return SDF(lambda x, y: a(c * x + s * y, c * y - s * x))
    def scale(self, k): a = self.f; return SDF(lambda x, y: a(x / k, y / k) * k)
    def mirror(self): a = self.f; return SDF(lambda x, y: a(abs(x), y))  # draw the right half, get both
    def grow(self, r): a = self.f; return SDF(lambda x, y: a(x, y) - r)
    def shell(self, w): a = self.f; return SDF(lambda x, y: abs(a(x, y)) - w / 2)  # only the outline, w thick
    def radial(self, count):
        """Repeat a shape that points up `count` times around the origin."""
        a, q = self.f, TAU / count
        def f(x, y): t = math.atan2(x, y); t -= q * round(t / q); r = math.hypot(x, y); return a(r * math.sin(t), r * math.cos(t))
        return SDF(f)


def circle(r, x=0, y=0): h = math.hypot; return SDF(lambda a, b: h(a - x, b - y) - r)


def ellipse(rx, ry, x=0, y=0):
    """Close to a true distance: k1 (k1 - 1) / k2, with k1 = |p / r| and k2 = |p / r^2|."""
    def f(a, b):
        a -= x; b -= y; k = math.hypot(a / rx, b / ry)
        return k * (k - 1) / (math.hypot(a / rx / rx, b / ry / ry) or 1) if k > 1e-6 else -min(rx, ry)
    return SDF(f)


def box(w, h, x=0, y=0, r=0):
    """A w by h rectangle centred on (x, y) with corner radius r."""
    def f(a, b): p, q = abs(a - x) - w / 2 + r, abs(b - y) - h / 2 + r; return math.hypot(max(p, 0), max(q, 0)) + min(max(p, q), 0) - r
    return SDF(f)


def segment(ax, ay, bx, by, w=.05, w2=None):
    """A round-ended stroke from a to b, w wide at a and w2 wide at b."""
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy or 1e-9; w2 = w if w2 is None else w2
    def f(x, y): t = ((x - ax) * dx + (y - ay) * dy) / L; t = 0 if t < 0 else 1 if t > 1 else t; return math.hypot(x - ax - t * dx, y - ay - t * dy) - (w + (w2 - w) * t) / 2
    return SDF(f)


def polygon(pts, r=0):
    """Any closed outline. r rounds the corners outward."""
    E = [(ax, ay, bx - ax, by - ay, ((bx - ax) ** 2 + (by - ay) ** 2) or 1e-9) for (ax, ay), (bx, by) in zip(pts, list(pts[1:]) + [pts[0]])]
    def f(x, y):
        best, inside = 1e9, False
        for ax, ay, dx, dy, L in E:
            px, py = x - ax, y - ay; t = (px * dx + py * dy) / L; t = 0 if t < 0 else 1 if t > 1 else t
            qx, qy = px - t * dx, py - t * dy; best = min(best, qx * qx + qy * qy)
            if (ay > y) != (ay + dy > y) and px < dx * py / dy: inside = not inside
        return (-1 if inside else 1) * math.sqrt(best) - r
    return SDF(f)


def bezier(p0, p1, p2, w=.05, w2=None, parts=9):
    """A stroke along a quadratic Bezier curve, tapering from w to w2. For tails, stems, steam, cables."""
    w2 = w if w2 is None else w2; at = lambda t: tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(p0, p1, p2))
    segs = [segment(*at(i / parts), *at((i + 1) / parts), lerp(w, w2, i / parts), lerp(w, w2, (i + 1) / parts)).f for i in range(parts)]
    return SDF(lambda x, y: min(s(x, y) for s in segs))


def leaf(length, width, x=0, y=0):
    """A petal pointing up from (x, y): the overlap of two circles (a vesica)."""
    h, w = length / 2, width / 2; R = (h * h + w * w) / (2 * w); o = R - w; return (circle(R, o, h) & circle(R, -o, h)).move(x, y)


def half(deg, off=0):
    """Everything on one side of a line. deg is the direction that is kept out: 90 keeps what is below y = off."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return SDF(lambda x, y: x * c + y * s - off)


def land(line, x0=-3, x1=3, steps=240):
    """Everything below y = line(x). The heights are stored once, so rough noise is cheap to print."""
    k = steps / (x1 - x0); H = [line(x0 + i / k) for i in range(steps + 2)]
    def f(x, y): q = clamp((x - x0) * k, 0, steps); i = int(q); return (y - H[i] - (H[i + 1] - H[i]) * (q - i)) * .7
    return SDF(f)


class Scene:
    """Layers from back to front. Call it with (x, y): (shade 0..1, colour index), or None for empty space.

    Add with .put(shape, colour, depth=.3, shade=None): the shape is lit as a soft relief, `depth` is how far the rounding reaches in.
    shade: a number is a flat amount of ink, 0..1 (eyes, screens, stars). A function of (x, y) is light, 0..1 (rock, snow, patterns), and is
    turned into ink the right way round for the page. Keep every part thicker than about 3% of the view, or it falls between the samples.
    gap: empty space kept around each layer, so parts stay apart in one colour. Set gap=0 on a layer to turn it off there.
    """
    def __init__(self, view=(-1, -1, 1, 1), gap=.03, light=(-.5, .62, .6)):
        L = math.sqrt(sum(v * v for v in light)); self.view, self.gap, self.light, self.layers, self.mode, self.areas = view, gap, tuple(v / L for v in light), [], "dark", []

    def put(self, shape, colour=0, depth=.3, shade=None, gap=None):
        self.layers.append((shape, colour, depth, shade, self.gap if gap is None else gap)); return self

    def on(self, mode):
        """The same scene for a light page (shadows carry the ink) or a dark page (light carries the ink)."""
        s = Scene(self.view, self.gap, self.light); s.layers, s.areas, s.mode = self.layers, self.areas, mode; return s

    def _area(self, shape, gap, m=20):
        """The rectangle a shape lives in, from a coarse look at its distances. Open-ended where it reaches the edge of the view."""
        a, b, c, e = self.view; p, q = (c - a) * .15, (e - b) * .15; a, b, c, e = a - p, b - q, c + p, e + q; u, w = (c - a) / m, (e - b) / m; near = .95 * math.hypot(u, w) + gap
        on = [(i, j) for i in range(m) for j in range(m) if shape.f(a + (i + .5) * u, b + (j + .5) * w) < near]
        if not on: return 9., 9., -9., -9.
        i0, i1, j0, j1 = min(i for i, _ in on), max(i for i, _ in on), min(j for _, j in on), max(j for _, j in on)
        return -99. if i0 == 0 else a + i0 * u, -99. if j0 == 0 else b + j0 * w, 99. if i1 == m - 1 else a + (i1 + 1) * u, 99. if j1 == m - 1 else b + (j1 + 1) * w

    def __call__(self, x, y):
        while len(self.areas) < len(self.layers): q = self.layers[len(self.areas)]; self.areas.append(self._area(q[0], q[4]))
        for (shape, colour, depth, shade, gap), (x0, y0, x1, y1) in zip(reversed(self.layers), reversed(self.areas)):
            if not (x0 <= x <= x1 and y0 <= y <= y1): continue
            v = shape.f(x, y)
            if v > gap: continue
            if v > 0: return None
            if callable(shade): q = clamp(shade(x, y)); return (q if self.mode == "dark" or q < 0 else 1 - .82 * q), colour
            if shade is not None: return shade, colour
            t = 1 - min(1, -v / depth); e = 4e-3; gx, gy = shape.f(x + e, y) - v, shape.f(x, y + e) - v; g = math.hypot(gx, gy) or 1; a, b, c = self.light
            lit = clamp((gx * a + gy * b) / g * t + math.sqrt(1 - t * t) * c); lit = lit * lit * (3 - 2 * lit)
            return (.24 + .76 * lit if self.mode == "dark" else .97 - .73 * lit), colour
        return None


# -- printing a field: the same f(x, y) as characters, dots, lines or marks
INKS = (("ramp2", "ramp3", "ramp4", "ramp5", "ramp6"), ("glow",), ("ink",), ("ramp1", "ramp2", "ramp3"), ("pop",), ("dim",))
RAMP, SHAPES = " .:-=+*#%@", " .,'`:;-_~^\"/\\|()<>[]!LJ7*+=#%&@"


def _ink(s, colors, c, v):
    q = colors[c % len(colors)]; q = (q,) if isinstance(q, str) else q; return s.color(q[min(len(q) - 1, int(clamp(v) * len(q)))])


def _place(f, bx, mode="dark"):
    """Pixels to field space, whole view inside the box, y up. A wide box shows more of the scene at the sides."""
    f = f.on(mode) if hasattr(f, "on") else f; x0, y0, x1, y1 = getattr(f, "view", (-1, -1, 1, 1)); x, y, w, h = bx
    k = min(w / (x1 - x0), h / (y1 - y0)); cx, cy, mx, my = x + w / 2, y + h / 2, (x0 + x1) / 2, (y0 + y1) / 2
    return lambda a, b: f(mx + (a - cx) / k, my - (b - cy) / k)


@lru_cache(None)
def _coverage(ch, face, lead):
    """How much ink a character puts in each sixth of its cell (2 across, 3 down), found by an even-odd test on its outline."""
    import re
    path = ty.glyph(ch, face)[2]
    if not path: return (0.,) * 6
    lines, cur, x, y, sx, sy = [], [], 0., 0., 0., 0.
    for c, args in re.findall(r"([a-zA-Z])([^a-zA-Z]*)", path):
        v, i = [float(q) for q in re.findall(r"-?\d*\.?\d+", args)], 0; rel = c.islower(); C = c.upper()
        if C == "Z": x, y = sx, sy; continue
        while i < len(v):
            if C == "H": x = v[i] + x * rel; i += 1; cur.append((x, y)); continue
            if C == "V": y = v[i] + y * rel; i += 1; cur.append((x, y)); continue
            k = {"M": 2, "L": 2, "T": 2, "Q": 4, "S": 4, "C": 6}[C]; p = [(v[i + j] + x * rel, v[i + j + 1] + y * rel) for j in range(0, k, 2)]; i += k
            if C == "M": cur = [p[0]]; lines.append(cur); sx, sy = p[0]; C = "L"
            elif len(p) == 1: cur.append(p[0])
            else:
                pts = [(x, y), *p]; m = len(pts) - 1
                for t in (.25, .5, .75, 1): cur.append(tuple(sum(math.comb(m, j) * (1 - t) ** (m - j) * t ** j * q[a] for j, q in enumerate(pts)) for a in (0, 1)))
            x, y = p[-1]
    E = [(a, b) for l in lines for a, b in zip(l, l[1:] + l[:1]) if a[1] != b[1]]; out = [0] * 6
    for j in range(15):
        yy = (-.78 + (j + .5) / 15 * lead) * 1000; xs = sorted(a[0] + (yy - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) for a, b in E if (a[1] > yy) != (b[1] > yy))
        for i in range(10): out[j // 5 * 2 + i // 5] += sum(q < (i + .5) * 60 for q in xs) % 2
    return tuple(v / 25 for v in out)


def ascii_field(f, cols, rows, ramp=RAMP, shapes=SHAPES, face="jetbrains-mono-700", lead=1.):
    """Any f(x, y) -> (shade 0..1, colour index) or None, printed as rows of (character, colour index, shade) or None.
    f gets cell coordinates: x in 0..cols, y in 0..rows, y down.

    Inside a shape the character is the one whose real ink is closest to the shade. On an edge it is the one whose ink sits in the same
    places as the shape (six samples per cell against six areas of the glyph), so outlines stay sharp. shapes="" turns that off.
    """
    tone = sorted((sum(_coverage(c, face, lead)) / 6, c) for c in dict.fromkeys(ramp)); top = tone[-1][0]
    edge = [(tuple(min(1, v / top / 1.15) for v in _coverage(c, face, lead)), c) for c in dict.fromkeys(shapes)]; out = []; memo = {}
    for j in range(rows):
        row = []
        for i in range(cols):
            q = [f(i + .25 + .5 * a, j + (b + .5) / 3) for b in range(3) for a in range(2)]; hit = [v for v in q if v]
            if not hit: row.append(None); continue
            c = Counter(v[1] for v in hit).most_common(1)[0][0]; v = tuple(round(clamp(k[0]), 1) if k else 0. for k in q); mean = sum(k[0] for k in hit) / len(hit)
            if len(hit) == 6 or not edge: key = round(sum(v) / 6, 2); ch = memo.get(key) or memo.setdefault(key, min(tone, key=lambda t: abs(t[0] / top - key))[1])
            else:
                want = tuple(min(1, .35 + k) if k else 0 for k in v)
                ch = memo.get(want) or memo.setdefault(want, min(edge, key=lambda e: sum((p - r) ** 2 for p, r in zip(e[0], want)))[1])
            row.append(None if ch == " " else (ch, c, mean))
        out.append(row)
    return out


def ascii_text(rows):
    """The rows of ascii_field as plain text, for a code block or a terminal."""
    return "\n".join("".join(c[0] if c else " " for c in r).rstrip() for r in rows)


def _runs(s, frames, face):
    """Rows of cells to <use> markup. Characters are shared, then the commonest neighbours are merged into pairs, again and again, to keep the file small."""
    ids, size = {}, {}
    for ch in sorted({c[0] for fr in frames for c in fr.values()}):
        f, _, path = ty.glyph(ch, face)
        if (f, ch) not in s.glyphs: s.glyphs[f, ch] = f"g{len(s.glyphs)}"; s.defs.append(f'<path id="{s.glyphs[f, ch]}" d="{path}"/>')
        ids[ch] = s.glyphs[f, ch]; size[ids[ch]] = 1
    runs = []
    for k, fr in enumerate(frames):
        last = None
        for (j, i), (ch, col) in sorted(fr.items()):
            if last and last[:2] == (j, i - 1) and last[2] == col: runs[-1][4].append(ids[ch])
            else: runs.append((k, j, i, col, [ids[ch]]))
            last = (j, i, col)
    for _ in range(60):
        pairs = Counter(p for r in runs for p in zip(r[4], r[4][1:]))
        if not pairs or pairs.most_common(1)[0][1] < 6: break
        a, b = min((-c, p) for p, c in pairs.items())[1]; new = s.uid("p"); size[new] = size[a] + size[b]
        s.defs.append(f'<g id="{new}"><use href="#{a}"/><use href="#{b}" x="{600 * size[a]}"/></g>')
        for r in runs:
            t, q, i = r[4], [], 0
            while i < len(t):
                if i + 1 < len(t) and t[i] == a and t[i + 1] == b: q.append(new); i += 2
                else: q.append(t[i]); i += 1
            t[:] = q
    out = [defaultdict(lambda: defaultdict(list)) for _ in frames]
    for k, j, i, col, toks in runs:
        for t in toks: out[k][j][col].append(f'<use href="#{t}"' + (f' x="{600 * i}"' if i else "") + "/>"); i += size[t]
    return [{j: "".join(f'<g fill="{c}">{"".join(u)}</g>' for c, u in cols.items()) for j, cols in fr.items()} for fr in out]


def draw_ascii(s, f, box, cols=72, colors=INKS, ramp=RAMP, shapes=SHAPES, face="jetbrains-mono-700", lead=1., animate=False):
    """Print a Scene, or any field, as coloured characters. animate: rows appear from the top, like a slow terminal."""
    return draw_morph(s, lambda t: f, box, 1, cols, colors, ramp, shapes, face, lead, rows_in=animate)


def draw_morph(s, make, box, frames=7, cols=56, colors=INKS, ramp=RAMP, shapes=SHAPES, face="jetbrains-mono-700", lead=1., step=.16, rows_in=False):
    """A short film in characters: make(t) returns the scene at t = 0..1. It plays once and stops on make(1).
    A cell that stays the same over several frames is stored once, so 7 frames cost about as much as 3."""
    x, y, w, h = box; size = w / cols / .6; rows = max(1, int(h / size / lead + .01)); top = y + (h - rows * size * lead) / 2; film = []
    for k in range(frames):
        g = _place(make(k / (frames - 1) if frames > 1 else 1), box, s.t.mode)
        rs = ascii_field(lambda a, b: g(x + a * w / cols, top + b * size * lead), cols, rows, ramp, shapes, face, lead)
        film.append({(j, i): (c[0], _ink(s, colors, c[1], c[2])) for j, r in enumerate(rs) for i, c in enumerate(r) if c})
    spans = defaultdict(dict)
    for k, fr in enumerate(film):
        for at, c in fr.items():
            if k and film[k - 1].get(at) == c: continue
            e = k
            while e + 1 < frames and film[e + 1].get(at) == c: e += 1
            spans[k, e][at] = c
    if frames > 1: s.style("@keyframes on{from,to{opacity:1}}@keyframes off{from,to{opacity:0}}")
    if rows_in: s.style("@keyframes off{from,to{opacity:0}}")
    keys = sorted(spans); k = size / 1000
    s.add(f'<g transform="translate({n(x)} {n(top + .78 * size)}) scale({k:.5g})">')
    for (a, e), rs in zip(keys, _runs(s, [spans[q] for q in keys], face)):
        st = "" if (a, e) == (0, frames - 1) else f' style="animation:off {a * step:.2f}s"' if e == frames - 1 else f' opacity="0" style="animation:on {(e - a + 1) * step:.2f}s {a * step:.2f}s"'
        s.add(f"<g{st}>" + "".join(f'<g transform="translate(0 {round(1000 * lead * j)})"' + (f' style="animation:off {.03 * j + .02:.2f}s"' if rows_in else "") + f">{r}</g>" for j, r in sorted(rs.items())) + "</g>")
    s.add("</g>"); return []


def dots(s, pts, steps=10, **kw):
    """Many dots, few bytes: [(x, y, radius, colour)]. Dots of one size and colour are one path of zero-length round strokes."""
    pts = [p for p in pts if p[2] > .15]
    if not pts: return
    big = max(p[2] for p in pts); g = defaultdict(list)
    for x, y, r, c in pts: g[s.color(c), max(1, round(r / big * steps))].append((round(x, 1), round(y, 1)))
    with s.group(fill="none", stroke_linecap="round", **kw):
        for (c, q), ps in g.items():
            px = py = 0; out = []
            for x, y in ps: a, b = n(x - px), n(y - py); out.append(f"m{a}" + (b if b[0] == "-" else " " + b) + "h0"); px, py = x, y
            s.add(f'<path stroke="{c}" stroke-width="{2 * big * q / steps:.3g}" d="M0 0{"".join(out)}"/>')


def draw_halftone(s, f, box, cell=6, angle=30, colors=INKS, fill=.62, paper="bg", animate=False):
    """Print a field as dots on a turned grid: radius = cell * fill * sqrt(shade), so the inked area follows the shade."""
    x, y, w, h = box; g = _place(_solids(s, f, box, colors, paper), box, s.t.mode); c, z = math.cos(math.radians(angle)), math.sin(math.radians(angle)); m = int(math.hypot(w, h) / cell / 2) + 1; out = []
    for j in range(-m, m + 1):
        for i in range(-m, m + 1):
            a, b = (i + .5 * (j % 2)) * cell, j * cell * .866; px, py = x + w / 2 + a * c - b * z, y + h / 2 + a * z + b * c
            if not (x + cell / 2 <= px <= x + w - cell / 2 and y + cell / 2 <= py <= y + h - cell / 2): continue
            v = g(px, py)
            if v and v[0] > .02: out.append((px, py, cell * fill * math.sqrt(clamp(v[0])), _ink(s, colors, v[1], v[0])))
    dots(s, out, **(s.rise(0) if animate else {})); return []


def draw_hatch(s, f, box, gap=5, angle=-35, turn=40, colors=INKS, paper="bg", animate=False):
    """Print a field as an engraving: parallel strokes that swell with the shade. Each colour index is cut `turn` degrees apart."""
    x, y, w, h = box; g = _place(_solids(s, f, box, colors, paper), box, s.t.mode); m = math.hypot(w, h) / 2; k = 2.; seen = {}; parts = defaultdict(list)
    def look(a, b):
        v = g(a, b) if x <= a <= x + w and y <= b <= y + h else None; return v if v and v[0] >= 0 else None
    for j in range(int(h / 6)):
        for i in range(int(w / 6)):
            v = look(x + 6 * i, y + 6 * j)
            if v: seen[v[1]] = 1
    for ci in sorted(seen):
        t = math.radians(angle + turn * ci); c, z = math.cos(t), math.sin(t)
        for j in range(-int(m / gap), int(m / gap) + 1):
            run, o = [], j * gap
            for i in range(-int(m / k), int(m / k) + 2):
                u = i * k; px, py = x + w / 2 + u * c - o * z, y + h / 2 + u * z + o * c; v = look(px, py)
                if v and v[1] == ci: run.append((u, max(.35, gap * .47 * clamp(v[0]) ** 1.25), v[0])); continue
                if len(run) > 2:
                    for a in range(0, len(run) - 1, 24):
                        q = run[a:a + 25]
                        if len(q) < 2: continue
                        up, lo = simplify([(p, -r) for p, r, _ in q], .12), simplify([(p, r) for p, r, _ in q], .12)
                        pts = [(x + w / 2 + p * c - (o + r) * z, y + h / 2 + p * z + (o + r) * c) for p, r in up + lo[::-1]]
                        parts[_ink(s, colors, ci, sum(e[2] for e in q) / len(q))].append(d(pts, True))
                run = []
    with s.group(**(s.rise(0) if animate else {})):
        for c, p in parts.items(): s.path("".join(p), c)
    return []


def draw_stipple(s, f, box, dot=1.5, spacing=(2.6, 11), colors=INKS, seed=0, paper="bg", animate=False):
    """Print a field as hand-placed points. Distance between points falls from spacing[1] to spacing[0] as the shade rises (Poisson disc)."""
    x, y, w, h = box; g = _place(_solids(s, f, box, colors, paper), box, s.t.mode); R = random.Random(seed); a, b = spacing; q = a / 1.42; grid, out = {}, []
    for _ in range(int(w * h / a / a * 3.2)):
        px, py = R.uniform(x + 2, x + w - 2), R.uniform(y + 2, y + h - 2); i, j = int(px / q), int(py / q)
        if (i, j) in grid: continue
        v = g(px, py)
        if not v or v[0] < 0: continue
        r = lerp(b, a, clamp(v[0]) ** .5); m = int(r / q) + 1
        if any((o[0] - px) ** 2 + (o[1] - py) ** 2 < r * r for u in range(i - m, i + m + 1) for t in range(j - m, j + m + 1) for o in grid.get((u, t), ())): continue
        grid.setdefault((i, j), []).append((px, py)); out.append((px, py, dot * (.7 + .5 * v[0]), _ink(s, colors, v[1], v[0])))
    dots(s, sorted(out, key=lambda p: (int(p[1] / 20), p[0])), 4, **(s.rise(0) if animate else {})); return []


def draw_relief(s, scene, box, rings=6, step=.055, colors=INKS, paper="bg", width=1.3, animate=False):
    """Print a Scene as a contour map: each layer is cut out of paper, its rings are lines of equal distance to its edge."""
    for i, (shape, colour, depth, shade, gap) in enumerate(scene.layers):
        q = colors[colour % len(colors)]; q = (q,) if isinstance(q, str) else q
        if _flat(shade): s.path(_edge(scene, i, box), mix(s.color(paper), s.color(q[-1]), clamp(shade)), fill_rule="evenodd"); continue
        lv = [-step * j * (1 + .18 * j) for j in range(rings)]; ps = _edge(scene, i, box, lv)
        if max(map(abs, scene.areas[i])) == 99: s.path(ps[0], paper, fill_rule="evenodd"); ps = _edge(scene, i, box, lv, closed=False)  # do not trace the side of the box
        for j, p in enumerate(ps):
            if p: s.path(p, None if j or max(map(abs, scene.areas[i])) == 99 else paper, q[max(0, len(q) - 1 - j * len(q) // rings)], width * (1 if j else 1.5), fill_rule="evenodd", stroke_linejoin="round", **(s.trace(1.6, .1 * j) if animate else {}))
    return []


def _flat(shade): return shade is not None and not callable(shade)


def _edge(scene, i, box, levels=None, grow=0., closed=True):
    """Outlines of layer i in pixels, as path data: one string, or one per level."""
    if len(scene.areas) < len(scene.layers): scene(99, 99)
    shape, (a, b, c, e) = scene.layers[i][0], scene.areas[i]; v = scene.view; x, y, w, h = box; k = min(w / (v[2] - v[0]), h / (v[3] - v[1])); X, Y = x + w / 2 - k * (v[0] + v[2]) / 2, y + h / 2 + k * (v[1] + v[3]) / 2
    x0, x1, y0, y1 = max(x, X + k * a - 1), min(x + w, X + k * c + 1), max(y, Y - k * e - 1), min(y + h, Y - k * b + 1); lv = [grow] if levels is None else levels
    if x1 - x0 < .5 or y1 - y0 < .5: return "" if levels is None else [""] * len(lv)
    cell = clamp(max(x1 - x0, y1 - y0) / 44, .8, 5.); f = shape.f
    got = contour(lambda p, q: -f((p - X) / k, (Y - q) / k), (x0, y0, x1 - x0, y1 - y0), [-q for q in lv], int((x1 - x0) / cell) + 2, int((y1 - y0) / cell) + 2, closed)
    out = ["".join(d(simplify(l, .12), c) for l, c in ls) for ls in got.values()]; return out[0] if levels is None else out


def _solids(s, f, box, colors, paper):
    """Before dots or strokes: print the flat parts of a Scene as clean shapes, and cut paper around whatever lies on top of them.
    Returns the field of what is left to print."""
    if not isinstance(f, Scene) or not any(_flat(q[3]) for q in f.layers): return f
    under = False
    for i, (_, colour, _, shade, gap) in enumerate(f.layers):
        if under: s.path(_edge(f, i, box, grow=gap), paper, fill_rule="evenodd")
        if _flat(shade): under = True; q = colors[colour % len(colors)]; s.path(_edge(f, i, box), mix(s.color(paper), s.color(q if isinstance(q, str) else q[-1]), clamp(shade)), fill_rule="evenodd")
    g = Scene(f.view, f.gap, f.light); g.areas = f.areas; g.layers = [(a, b, c, -1. if _flat(e) else e, z) for a, b, c, e, z in f.layers]; return g


# ---------------------------------------------------------------- 3. motifs
def tone(s, t):
    """The colour ramp as one smooth scale: 0 is close to the page, 1 is strongest."""
    t = clamp(t) * 6; i = min(5, int(t)); return mix(s.t.ramp[i], s.t.ramp[i + 1], round((t - i) * 6) / 6)


def _mid(box): x, y, w, h = box; return x + w / 2, y + h / 2, min(w, h) / 2
def _norm(v): m = max(v) if len(v) else 1; return [max(0, q) / (m or 1) for q in v]
def _side(a): c = math.cos(a); return "middle" if abs(c) < .35 else "start" if c > 0 else "end"


def draw_rose(s, box, values=None, accent=0, k=6, step=71, smallest=.28, animate=False):
    """values: one petal each, length = value. Without values: a Maurer rose, r = sin(k a) joined every `step` degrees.
    accent: index of the petal in the accent colour, or None. Anchors sit just outside each petal tip."""
    cx, cy, R = _mid(box)
    if not values:
        s.path(maurer(k, step, cx, cy, R), None, "ramp3", .7, **(s.trace(5) if animate else {}))
        s.path(smooth(polar(lambda a: math.sin(k * a), cx, cy, R, 0, TAU, 60 * k)), None, "main", 2.2, stroke_linejoin="round"); return []
    m = len(values); out = []; half = min(math.pi / m * 1.18, .62)
    for i in sorted(range(m), key=lambda i: -values[i]):
        v = lerp(smallest, 1, _norm(values)[i]); a = TAU * i / m - math.pi / 2; hot = i == accent
        with s.group(**(s.rise(i, .08) if animate else {})):
            for j in range(6):
                q = 1 - j * .15; c = "glow" if hot else tone(s, .1 + .15 * j)
                s.path(smooth(petal(cx, cy, R * v * q, a, half * (1 - .07 * j), .62, 14)), c if not hot else mix(s.t.bg, s.t.glow, .42 + .116 * j), "bg" if not j else None, 2.5)
    dots(s, [(x, y, R * .017, "bg") for x, y in phyllotaxis(34, cx, cy, R * .13)])
    for i, v in enumerate(_norm(values)): a = TAU * i / m - math.pi / 2; q = R * lerp(smallest, 1, v) + 12; out.append((cx + q * math.cos(a), cy + q * math.sin(a) + 5 + 5 * math.sin(a), _side(a)))
    return out


def draw_superformula(s, box, m=6, sharp=.9, layers=11, twist=.5, animate=False):
    """A family of superformula outlines from the centre out. m: number of points (projects, years, teams)."""
    cx, cy, R = _mid(box)
    for j in range(layers):
        t = 1 - j / layers; e = 2 + 3.4 * sharp * t; p = superformula(m, lerp(9, 1.9, t ** .6), e, e, cx, cy, R * t, twist * (1 - t) - math.pi / 2, 40 * m if m > 5 else 240)
        s.path(simplify(p, .15), tone(s, .05 + .1 * (1 - t)) if j < layers - 1 else "glow", tone(s, .25 + .7 * (1 - t)) if j < layers - 1 else None, 1.4, True, stroke_linejoin="round", **(s.rise(j, .06) if animate else {}))
    return []


def draw_lissajous(s, box, a=3, b=4, strands=16, spread=.55, animate=False):
    """x = sin(a t + phase), y = sin(b t), with the phase sliding. a and b can be two real numbers, such as years and languages."""
    for i in range(strands):
        t = i / max(1, strands - 1); last = i == strands - 1
        s.path(smooth(lissajous(a, b, .35 + spread * t, box, 26 * max(a, b)), tension=.5), None, "glow" if last else tone(s, .1 + .75 * t), 2.4 if last else 1.1, **(s.trace(3) if animate and last else {}))
    return []


def draw_harmonograph(s, box, seed="readmath", turns=26, animate=False):
    """One long decaying pendulum line. seed: a username, so everyone gets their own."""
    p = harmonograph(seed, box, turns); k = 7; q = len(p) // k
    for i in range(k): s.path(p[i * q:(i + 1) * q + 1], None, "glow" if i == k - 1 else tone(s, .2 + .75 * i / k), lerp(.8, 1.3, i / k), stroke_linejoin="round", **(s.trace(1, i) if animate else {}))
    return []


def draw_spirograph(s, box, R=21, r=8, pens=(7, 5.4, 3.6, 1.6), outside=False, animate=False):
    """The same rolling circle with several pen holes. R / r sets the number of lobes: R divided by gcd(R, r)."""
    cx, cy, size = _mid(box); full = (R + r if outside else R - r) + max(pens)
    for i, pen in enumerate(pens):
        k = ((R + r if outside else R - r) + pen) / full; last = i == len(pens) - 1
        s.path(smooth(spirograph(R, r, pen, cx, cy, size * k, outside, 34 * r)), None, "glow" if last else tone(s, .35 + .18 * i), 2 if last else 1.4, **(s.trace(3, .3 * i) if animate else {}))
    return []


def draw_seeds(s, box, values, groups=None, colors=None, dot=.92, animate=False):
    """Sunflower: seed i is value i (a day, a commit, a file), oldest in the centre, size = value. groups: a number per seed, for colour."""
    cx, cy, R = _mid(box); m = len(values); r = R * .86 / math.sqrt(m) * dot; v = _norm(values); R -= r; P = phyllotaxis(m, cx, cy, R); top = sorted(v)[-max(1, m // 40)]
    paint = lambda i: (colors or ["ramp5", "glow", "ramp3", "hue2", "hue3"])[groups[i] % len(colors or "abcde")] if groups else "glow" if v[i] >= top and v[i] > 0 else tone(s, .2 + .75 * v[i])
    dots(s, [(x, y, r * lerp(.34, 1, v[i] ** .6), paint(i)) for i, (x, y) in enumerate(P)], 12, **(s.rise(0) if animate else {}))
    return [(x, y, "middle") for x, y in P]


def draw_spiral(s, box, values, period=52, inner=.34, animate=False):
    """A long series wound up, `period` values per turn, so the same season lines up. Bar length = value. Starts at 12 o'clock, inside."""
    cx, cy, R = _mid(box); m = len(values); turns = m / period; pitch = R * (1 - inner) / (turns + .5); v = _norm(values); g = defaultdict(list); out = []
    for i in range(m):
        a = TAU * i / period - math.pi / 2; r = R * inner + pitch * (i / period); c, z = math.cos(a), math.sin(a); L = pitch * .82 * max(.06, v[i])
        g["glow" if v[i] == 1 else tone(s, .22 + .16 * int(v[i] * 4.99))].append(f"M{n(cx + r * c)} {n(cy + r * z)}L{n(cx + (r + L) * c)} {n(cy + (r + L) * z)}"); out.append((cx + (r + L) * c, cy + (r + L) * z, _side(a)))
    w = min(pitch * .5, TAU * R * inner / period * .78)
    with s.group(**(s.rise(0) if animate else {})):
        for c, p in g.items(): s.path("".join(p), None, c, w, stroke_linecap="round")
    return out


def draw_shell(s, box, values, growth=.18, animate=False):
    """Nautilus: chambers of a logarithmic spiral r = e^(growth a). One chamber per value, colour strength = value, newest is largest."""
    m = len(values); per = 13; a1 = TAU * m / per; v = _norm(values); P = lambda a, k=1.: (k * math.exp(growth * a) * math.cos(a), -k * math.exp(growth * a) * math.sin(a)); lo = math.exp(-growth * TAU); cells = []
    for i in range(m):
        b0, b1 = a1 - TAU * (i + 1) / per, a1 - TAU * i / per; arc = lambda k, a, b: [P(a + (b - a) * t / 12, k) for t in range(13)]
        wall = lambda a, back: [(lambda k, q: P(a + .42 * math.sin(math.pi * q), k))(lerp(lo, 1, q), q) for q in ([1 - t / 20 for t in range(21)] if back else [t / 20 for t in range(21)])]
        cells.append(arc(1, b0, b1) + wall(b1, True)[1:] + arc(lo, b1, b0)[1:] + wall(b0, False)[1:-1])
    ps = fit(cells, box); out = []
    for i, p in enumerate(ps): s.path(p, "glow" if i == 0 else tone(s, .12 + .72 * v[m - 1 - i]), "bg", 1.8, True, stroke_linejoin="round", **(s.rise(m - 1 - i, .04) if animate else {})); out.append((sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p), "middle"))
    return out[::-1]


def draw_butterfly(s, box, echoes=5, animate=False):
    """Temple Fay's butterfly curve, with smaller echoes behind it."""
    x, y, w, h = box
    for i in range(echoes):
        q = lerp(.55, 1, i / max(1, echoes - 1)); last = i == echoes - 1
        s.path(smooth(butterfly((x + w * (1 - q) / 2, y + h * (1 - q) * .62, w * q, h * q), 2 if not last else 6, 160 if not last else 520)), None, tone(s, .15 + .12 * i) if not last else "main", 1.1 if not last else 1.5, **(s.trace(4) if last and animate else {}))
    return []


def _clip_box(s, box, r):
    x, y, w, h = box; cid = s.uid("clip"); s.defs.append(f'<clipPath id="{cid}"><rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{r}"/></clipPath>'); return cid


def draw_waves(s, box, sources, wavelength=46, bands=6, r=14):
    """Ripples from several sources meeting: f = sum of w cos(2 pi dist / wavelength) / sqrt(1 + dist). sources: [(x, y, weight)], x and y in 0..1."""
    x, y, w, h = box; S = [(x + a * w, y + b * h, c) for a, b, c in sources]; k = TAU / wavelength
    f = lambda px, py: sum(c * math.cos(k * q) / math.sqrt(1 + q / wavelength / 2) for a, b, c in S for q in [math.hypot(px - a, py - b)])
    top = sum(c for _, _, c in S) * .62; lv = [lerp(-top, top, i / bands) for i in range(1, bands)]; cid = _clip_box(s, box, r)
    with s.group(clip_path=f"url(#{cid})"):
        s.rect(x, y, w, h, "ramp0")
        for i, (_, ls) in enumerate(contour(f, box, lv, int(w / 4), int(h / 4), True).items()): s.path("".join(d(simplify(p, .2), True) for p, _ in ls), tone(s, .08 + .8 * ((i + 1) / bands) ** 1.3), fill_rule="evenodd")
        for a, b, _ in S: s.circle(a, b, 4.5, "glow")
    return [(a, b - 12, "middle") for a, b, _ in S]


def draw_terrain(s, box, peaks, seed=0, levels=13, rough=.16, r=14, animate=False):
    """A contour map. peaks: [(x, y, height)], x and y in 0..1; height is the value (stars, commits), drawn on a square-root scale. Anchors sit above the summits."""
    x, y, w, h = box; N = noise(seed); top = max(p[2] for p in peaks); u = min(w, h); P = [(x + a * w, y + b * h, (c / top) ** .5, u * lerp(.09, .2, (c / top) ** .5)) for a, b, c in peaks]
    f = lambda a, b: max(0, sum(c * math.exp(-((a - p) ** 2 + (b - q) ** 2) / (2 * r * r)) for p, q, c, r in P) + rough * (N(a / u * 4.5, b / u * 4.5) - .5) * 1.6)
    lv = [.07 + .93 * (i / levels) for i in range(levels)]
    cid = _clip_box(s, box, r)
    with s.group(clip_path=f"url(#{cid})"):
        s.rect(x, y, w, h, tone(s, .02))
        for i, (_, ls) in enumerate(contour(f, box, lv, int(w / 5), int(h / 5), True).items()): s.path("".join(d(simplify(p, .22), True) for p, _ in ls), tone(s, .04 + .3 * i / levels), fill_rule="evenodd")
        for i, (_, ls) in enumerate(contour(f, box, lv, int(w / 5), int(h / 5)).items()):
            if ls: s.path("".join(d(simplify(p, .22), c) for p, c in ls), None, tone(s, .3 + .65 * i / levels), 2 if i % 4 == 3 else .9, stroke_linejoin="round", **(s.trace(2.4, .07 * i) if animate else {}))
    for p, q, c, _ in P: s.path(f"M{n(p)} {n(q - 6)}l5.5 9.5h-11z", "glow", "bg", 1.5)
    return [(p, q - 14, "middle") for p, q, _, _ in P]


def draw_flow(s, box, seed="readmath", gap=9, scale=.0065, swirl=1.6, width=2.6, animate=False):
    """Streamlines through value noise: angle = swirl * 2 pi * noise(x, y). seed: a username. Long lines are strong, a few are accent."""
    N = noise(seed); R = random.Random(seed); ls = sorted(flow(box, lambda x, y: swirl * TAU * N(x * scale, y * scale), gap, 4, 280, 26, seed), key=len); g = defaultdict(list)
    for i, l in enumerate(ls): g["glow" if R.random() < .05 and i > len(ls) * .5 else tone(s, .15 + .8 * N(l[0][0] * scale * 2 + 50, l[0][1] * scale * 2))].append(smooth(l[::4] + ([l[-1]] if (len(l) - 1) % 4 else [])))
    for i, (c, p) in enumerate(sorted(g.items(), key=lambda q: len(q[1]))):
        s.path("".join(p), None, c, width, stroke_linecap="round", **(s.rise(i, .05) if animate else {}))
    return []


def draw_attractor(s, box, name="clifford", cell=3, animate=False):
    """A strange attractor as a cloud of dots, dot size and colour = how often the orbit passes. name: see ATTRACTORS, or (map, a, b, c, d)."""
    dots(s, [(x, y, cell * lerp(.18, .56, v), "glow" if v > .86 else tone(s, .12 + 1.0 * v)) for x, y, v in attractor(name, box, cell)], 7, **(s.rise(0) if animate else {})); return []


def draw_lorenz(s, box, animate=False):
    """The Lorenz system, one orbit, older parts fainter."""
    p = lorenz(box); k = 8; q = len(p) // k
    for i in range(k): s.path(simplify(p[i * q:(i + 1) * q + 1], .12), None, "glow" if i == k - 1 else tone(s, .15 + .75 * i / k), 1.1 if i < k - 1 else 1.6, stroke_linejoin="round", **(s.trace(1.2, .8 * i) if animate else {}))
    return []


def draw_plant(s, box, values, accent=None, seed=4, animate=False):
    """A plant with one flower per value, size = value. accent: index in the accent colour (default the largest). Anchors at the flowers."""
    m = len(values); x, y, w, h = box; v = _norm(values); big = min(w * .62 / m, min(w, h) * .13); accent = v.index(max(v)) if accent is None else accent
    limbs, ends = tree(m, (x, y + big + 18, w, h - big - 18), seed, 2 * big + 20 if m > 4 else 0)
    for p, k in sorted(limbs, key=lambda q: -q[1]): s.path(smooth(p), None, tone(s, .38 + .4 * (k / m) ** .5), 1.5 + 1.25 * math.sqrt(k), stroke_linecap="round", **(s.trace(1, .5 * (1 - k / m)) if animate else {}))
    for (p, k), sd in zip(limbs, [1, -1] * len(limbs)):
        if k < m and k > 0: (a, b), (c, e) = p[2], p[3]; t = math.atan2(e - b, c - a) + sd * .9; s.path(smooth(petal(a, b, big * .8, t, .5, .7, 8)), tone(s, .4), **(s.rise(6, .12) if animate else {}))
    for i, (a, b, t) in enumerate(ends):
        r = big * lerp(.45, 1, v[i] ** .5); hot = i == accent; c = 5 + i % 3
        with s.group(**(s.rise(8 + i, .06) if animate else {})):
            for j in range(c): s.path(smooth(petal(a, b, r, t + TAU * j / c, math.pi / c * .98, .5, 8)), "glow" if hot else tone(s, .62 + .3 * v[i]), "bg", 1.1)
            s.circle(a, b, r * .24, "bg" if hot else "glow")
    return [(a, b - big * lerp(.45, 1, v[i] ** .5) - 5, "middle") for i, (a, b, _) in enumerate(ends)]


def draw_curve(s, box, name="hilbert", depth=4, share=1., width=None, animate=False):
    """A space-filling line from an L-system (hilbert, dragon, gosper), or a branching one (plant, bush). share: how much is drawn strong, so it is a progress bar."""
    ls = lsystem(name, depth, box); P = [p for l, _ in ls for p in l] if len(ls) > 1 else ls[0][0]; st = math.dist(P[0], P[1]); w = width or max(1, st * .42); at = clamp(share) * (len(P) - 1); i = int(at)
    if len(ls) > 1:
        for l, lv in ls: s.path(simplify(l, .2), None, tone(s, .95 - .14 * lv), max(.8, 3 - .5 * lv), stroke_linecap="round", **(s.trace(2, .2 * lv) if animate else {}))
        return []
    r = lambda p: _rounded(p, st * .5 if name in ("hilbert", "dragon") else st * .38)
    if share < 1: s.path(r(P[i:]), None, tone(s, .16), w, stroke_linecap="round", stroke_linejoin="round")
    k = 8 if not animate else 1; m = max(1, i // k)
    for j in range(k):
        a, b = j * m, (j + 1) * m if j < k - 1 else i; q = P[a:b + 1]; half = lambda u, v: ((u[0] + v[0]) / 2, (u[1] + v[1]) / 2)
        if j and len(q) > 1: q = [half(P[a], P[a + 1])] + q[1:]
        if j < k - 1: q = q + [half(P[b], P[b + 1])]
        if len(q) > 1: s.path(r(q), None, tone(s, .4 + .55 * j / k) if k > 1 else "main", w, stroke_linecap="round", stroke_linejoin="round", **(s.trace(4) if animate else {}))
    if share < 1: s.circle(*P[i], w * 1.05, "glow")
    return [(*P[i], "middle")]


def draw_koch(s, box, rings=5, depth=4, animate=False):
    """Koch snowflakes inside each other: each is 1 / sqrt(3) the size of the last and turned by 30 degrees, so its tips touch the notches."""
    cx, cy, R = _mid(box); p = lsystem("koch", depth)[0][0][:-1]; mx, my = (sum(q[k] for q in p) / len(p) for k in (0, 1)); far = max(math.dist(q, (mx, my)) for q in p)
    for j in range(rings):
        k = R / far * 3 ** (-j / 2); a = math.pi / 6 * j; c, z = k * math.cos(a), k * math.sin(a)
        s.path(simplify([(cx + (x - mx) * c - (y - my) * z, cy + (x - mx) * z + (y - my) * c) for x, y in p], .3), "glow" if j == rings - 1 else tone(s, .1 + .8 * j / rings), close=True, **(s.rise(j) if animate else {}))
    return []


def _rounded(p, r):
    """A polyline with its corners cut to quadratic curves of size r."""
    out = [f"M{n(p[0][0])} {n(p[0][1])}"]
    for a, b, c in zip(p, p[1:], p[2:]):
        if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) < 1e-6: continue
        q, t = min(.5, r / (math.dist(a, b) or 1)), min(.5, r / (math.dist(b, c) or 1))
        out.append(f"L{n(lerp(b[0], a[0], q))} {n(lerp(b[1], a[1], q))}Q{n(b[0])} {n(b[1])} {n(lerp(b[0], c[0], t))} {n(lerp(b[1], c[1], t))}")
    return "".join(out) + f"L{n(p[-1][0])} {n(p[-1][1])}"


def draw_pack(s, box, values, labels=None, notes=None, accent=0, animate=False):
    """Bubbles with area = value (languages by share). A label is drawn inside when it fits; otherwise use the returned anchor."""
    C = pack(values, box, 5); v = _norm(values); face = s.face("bold")
    for i, (x, y, r) in enumerate(C):
        hot = i == accent; base = s.color("glow") if hot else tone(s, .1 + .45 * v[i] ** .5)
        with s.group(**(s.rise(i, .07) if animate else {})):
            s.circle(x, y, r, base)
            if labels:
                from .color import contrast
                size = max(12, min(24, r * .36)); ink = max(("#ffffff", "#0d1117"), key=lambda c: contrast(c, base)); w = ty.width(labels[i], size, face)
                size *= min(1, r * 1.65 / w)
                if size >= 11:
                    g = s.words[:]; s.text(labels[i], x, y + size * (.0 if notes and r > 30 else .35), size, ink, "bold", "middle")
                    if notes and r > 30: s.text(notes[i], x, y + size * 1.05, max(11, size * .7), ink, "body", "middle")
                    s.words = g
    return [(x, y + r + 14, "middle") for x, y, r in C]


def draw_voronoi(s, box, values, labels=None, notes=None, accent=0, seed=3, gap=5, round_=12, animate=False):
    """Cells with area = value, like a treemap with character. gap: space between cells. Labels are drawn where they fit."""
    from .color import contrast
    P = voronoi(values, box, seed); v = _norm(values); out = []; face = s.face("bold")
    for i, p in enumerate(P):
        if len(p) < 3: out.append((box[0], box[1], "start")); continue
        A, cx, cy = _area(p); A = abs(A); c = s.color("glow") if i == accent else tone(s, .1 + .5 * v[i] ** .6); q = _shrink(p, gap / 2)
        with s.group(**(s.rise(i, .06) if animate else {})):
            s.path(_rounded_poly(q, round_), c)
            if labels:
                ink = max(("#ffffff", "#0d1117"), key=lambda k: contrast(k, c)); g = s.words[:]
                for two in ((1, 0) if notes else (0,)):  # name and note, or the name alone, at the roomiest place in the cell
                    size, lx, ly = _spot(q, cx, cy, ty.width(labels[i], 1, face), min(24, 9 + math.sqrt(A) * .085), two)
                    if size < 11: continue
                    s.text(labels[i], lx, ly + (0 if two else size * .35), size, ink, "bold", "middle")
                    if two: s.text(notes[i], lx, ly + size * .95, max(11, size * .68), ink, "body", "middle")
                    break
                s.words = g
        out.append((cx, cy, "middle"))
    return out


def _reach(p, x, y):
    """How far a line of text centred on (x, y) can go to either side inside a convex polygon."""
    xs = [a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) for a, b in zip(p, p[1:] + p[:1]) if (a[1] > y) != (b[1] > y)]
    return min(x - min(xs), max(xs) - x) if xs else 0


def _spot(p, cx, cy, wide, size, two):
    """Where text of width `wide` per pixel of size fits best inside a convex polygon: (size, x, y). The centre wins when it is good enough."""
    x0, x1, y0, y1 = (f(q[k] for q in p) for k in (0, 1) for f in (min, max)); best = (0, cx, cy)
    for a, b in [(cx, cy)] + [(lerp(x0, x1, i / 12), lerp(y0, y1, j / 12)) for i in range(1, 12) for j in range(1, 12)]:
        z = min(size, (2 * min(_reach(p, a, b + k * size) for k in ((-.8, .4, 1.1) if two else (-.45, .45))) - 10) / wide)
        if z > best[0] + .01: best = (z, a, b)
        if best[0] >= min(size, 13): break
    return best


def _shrink(p, g):
    """Move every side of a convex polygon inward by g."""
    sg = 1 if _area(p)[0] > 0 else -1; q = p
    for a, b in zip(p, p[1:] + p[:1]):
        L = math.dist(a, b)
        if L > 1e-6: nx, ny = sg * (b[1] - a[1]) / L, -sg * (b[0] - a[0]) / L; q = _clip(q, nx, ny, nx * a[0] + ny * a[1] - g) or q
    return q


def _rounded_poly(p, r):
    p = [a for a, b in zip(p, p[1:] + p[:1]) if math.dist(a, b) > .5]; m = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(p[-1:], p[:1])]
    return _rounded(m + p + m, r) + "z"


def draw_truchet(s, box, cols=20, rows=6, values=None, seed="readmath", width=.34, animate=False):
    """Quarter-circle tiles. values: one per tile, row by row (days, weeks); above the median turns the tile. Closed loops are filled, long lines are strong."""
    if values: mid = sorted(values)[len(values) // 2]; values = [int(v > mid) for v in values]
    L = truchet(box, cols, rows, values, seed); w = min(box[2] / cols, box[3] / rows) * width; big = max(len(p) for p, _ in L)
    for i, (p, c) in enumerate(sorted(L, key=lambda q: len(q[0]))):
        hot = c and len(p) <= 21; col = "glow" if hot else tone(s, .18 + .75 * (len(p) / big) ** .5)
        s.path(smooth(p, c), None, col, w, **(s.trace(2.5, .02 * i) if animate else {}))
    return []


def draw_surface(s, box, f=torus, nu=60, nv=24, yaw=.6, pitch=.6, solid=True, cull=False, animate=False):
    """Any f(u, v) = (x, y, z). solid: lit patches. Not solid: a wire net with hidden lines, stronger near the viewer."""
    Q = surface(f, nu, nv, box, yaw, pitch, cull=cull); dark = s.t.mode == "dark"; last, run = None, []
    def flush():
        if run: s.add(f'<path d="{"".join(run)}"' + (f' color="{last}"' if solid else f' stroke="{last}"') + "/>"); run.clear()
    with s.group(stroke_width=.6 if solid else 1, stroke_linejoin="round", fill="currentColor" if solid else s.t.bg, stroke="currentColor" if solid else None, **(s.rise(0) if animate else {})):
        for p, lit, z in Q:
            c = tone(s, round((.12 + .88 * lit if dark else 1 - .86 * lit) * 32) / 32) if solid else tone(s, .12 + .13 * int(6.99 * z ** 1.4))
            if c != last: flush(); last = c
            run.append(d(p, True))
            if not solid: flush()
        flush()
    return []


def draw_knot(s, box, p=2, q=3, thick=.46, yaw=.35, pitch=.45, animate=False):
    """A torus knot as a lit tube. p and q must share no factor: (2, 3) is the trefoil."""
    if math.gcd(p, q) != 1: raise ValueError(f"torus knot ({p}, {q}): p and q must share no factor")
    return draw_surface(s, box, torus_knot(p, q, thick), 56 * max(p, q) if max(p, q) < 4 else 200, 14, yaw, pitch, cull=1, animate=animate)


def draw_landscape(s, box, rows, height=.6, yaw=.42, pitch=.7, animate=False):
    """A table of numbers as a lit surface, rows[week][day]. Values are blended between points, peaks are true."""
    R, C = len(rows), len(rows[0]); top = max(map(max, rows)) or 1; e = lambda t: t * t * (3 - 2 * t); L = max(R, C)
    def f(u, v):
        a, b = u * (R - 1), v * (C - 1); i, j = min(R - 2, int(a + 1e-9)), min(C - 2, int(b + 1e-9)); p, q = e(clamp(a - i)), e(clamp(b - j))
        z = lerp(lerp(rows[i][j], rows[i + 1][j], p), lerp(rows[i][j + 1], rows[i + 1][j + 1], p), q) / top
        return (u - .5) * 2 * R / L, z * height, (v - .5) * 2 * C / L * max(1, .42 * L / C)
    k = max(1, min(3, 90 // R)); return draw_surface(s, box, f, (R - 1) * k, (C - 1) * max(k, min(4, 24 // C)), yaw, pitch, solid=False, animate=animate)


def draw_epicycles(s, box, outline, circles=40, show=7, seconds=9, animate=False):
    """Turning circles that redraw an outline (Fourier). outline: closed points, for example from contour() of an SDF.
    At rest: the finished line and its largest circles. animate: the arms really turn, once, and the line follows the pen."""
    p = fit(outline, box); (cx, cy), arms = epicycles(p, circles); P = epicycle_path((cx, cy), arms, 480); s.path(d(simplify(P, .12), True), tone(s, .08)); css = ""
    if animate:
        L = [0.]
        for a, b in zip(P, P[1:] + P[:1]): L.append(L[-1] + math.dist(a, b))
        key = s.uid("pen"); s.style(f"@keyframes {key}{{" + "".join(f"{100 * i / 480:.4g}%{{stroke-dashoffset:{1 - L[i] / L[-1]:.4f}}}" for i in range(0, 481, 8)) + "}@keyframes arm{to{transform:rotate(calc(var(--k)*360deg))}}")
        css = f"animation:{key} {seconds}s linear backwards"
    s.path(d(simplify(P, .12), True), None, "main", 2.6, stroke_linejoin="round", **({"pathLength": 1, "stroke_dasharray": 1, "style": css} if animate else {}))
    s.add(f'<g transform="translate({n(cx)} {n(cy)})">'); was = depth = 0
    for i, (k, r, a) in enumerate(arms[:show] if not animate else arms[:max(show, 14)]):
        spin = f' style="--k:{k - was};animation:arm {seconds}s linear"' if animate else ""; x, y = r * math.cos(a), r * math.sin(a); was = k; depth += 1
        s.add(f"<g{spin}>")
        if r > 1.5: s.circle(0, 0, r, None, tone(s, .5), 1).line(0, 0, x, y, tone(s, .85), 1.3)
        s.add(f'<g transform="translate({x:.2f} {y:.2f})">')
    s.circle(0, 0, 4, "glow"); s.add("</g></g>" * depth + "</g>"); return []


def draw_hyperbolic(s, box, p=7, q=3, values=None, animate=False):
    """Regular tiles {p, q} on the Poincare disk. values: one per tile from the centre out, colour strength = value."""
    cx, cy, R = _mid(box); T = hyperbolic(p, q, cx, cy, R, .02); v = _norm(values) if values else None; out = []; deep = max(t[2] for t in T); g = defaultdict(list)
    s.circle(cx, cy, R, tone(s, .04))
    for i, (pts, arcs, dep) in enumerate(T):
        c = ("glow" if v[i] == 1 else tone(s, .1 + .85 * v[i])) if v and i < len(v) else tone(s, .06) if v else "glow" if not dep else tone(s, .92 - .8 * dep / deep)
        g[dep, c].append(f"M{pts[0][0]:.1f} {pts[0][1]:.1f}" + "".join(f"A{r:.1f} {r:.1f} 0 0 {sw} {n(b[0])} {n(b[1])}" if 0 < r < 4e3 else f"L{n(b[0])} {n(b[1])}" for (r, sw), b in zip(arcs, pts[1:] + pts[:1])))
        out.append((sum(a for a, _ in pts) / p, sum(b for _, b in pts) / p, "middle"))
    for (dep, c), ps in g.items(): s.path("".join(ps), c, "bg", max(.5, 2.6 - .5 * dep), **(s.rise(dep, .15) if animate else {}))
    return out


def draw_ridges(s, box, rows=None, count=26, seed="readmath", height=4.5, accent=None, animate=False):
    """Stacked lines (the pulsar chart). rows: one list of numbers per line, for example 52 weeks of 7 days or one line per repository.
    height: tallest peak in line spacings. accent: index of the accent line (default the one with the highest peak). Anchors at the left end of each line."""
    x, y, w, h = box
    if not rows:
        N = noise(seed); m = 90; env = lambda t: math.exp(-((t - .5) / .17) ** 2)
        rows = [[.03 * N(i * .7, j * 5.1) + env(i / m + .1 * (N(j * .4, 9) - .5)) * (.12 + N(i * .2, j * 7.3) ** 1.6 + .3 * N(i * .55, j * 3.1)) for i in range(m + 1)] for j in range(count)]
    top = max(map(max, rows)) or 1; k = len(rows); gap = h / (k + height - 1); accent = max(range(k), key=lambda j: max(rows[j])) if accent is None else accent; out = []
    for j, r in enumerate(rows):
        base = y + gap * (height + j); pts = [(x + w * i / (len(r) - 1), base - v / top * gap * height) for i, v in enumerate(r)]; p = smooth(pts); hot = j == accent
        with s.group(**(s.rise(j, .04) if animate else {})):
            s.path(p, "bg", "glow" if hot else tone(s, .3 + .65 * j / k), 2.2 if hot else 1.5, stroke_linejoin="round")
        out.append((x - 10, base + 4, "end"))
    return out


def draw_graph(s, box, nodes, links, values=None, accent=0, seed=2, size=15, animate=False):
    """A small network. nodes: names; links: [(i, j)]; values: node size. Names are drawn under or over the node, whichever is free."""
    x, y, w, h = box; m = len(nodes); v = _norm(values) if values else [.5] * m; r = [lerp(6, 20, q ** .5) for q in v]
    P = force_layout(m, links, (x + 50, y + 26, w - 100, h - 60), seed, weights=[.7 + q for q in v]); put = [(a - q, b - q, a + q, b + q) for (a, b), q in zip(P, r)]; deg = Counter(k for l in links for k in l)
    for i, j in links:
        (a, b), (c, e) = P[i], P[j]; mx, my = (a + c) / 2 - (e - b) * .12, (b + e) / 2 + (c - a) * .12
        s.path(f"M{n(a)} {n(b)}Q{n(mx)} {n(my)} {n(c)} {n(e)}", None, "glow" if accent in (i, j) else tone(s, .3), 1.8 if accent in (i, j) else 1.4, **(s.trace(1.2, .1) if animate else {}))
        put += [(px - 3, py - 3, px + 3, py + 3) for t in (q / 24 for q in range(25)) for px, py in [((1 - t) ** 2 * a + 2 * t * (1 - t) * mx + t * t * c, (1 - t) ** 2 * b + 2 * t * (1 - t) * my + t * t * e)]]
    for i in sorted(range(m), key=lambda i: -r[i]):
        a, b = P[i]; tw = s.width(nodes[i], size, "body") / 2; best = None
        with s.group(**(s.rise(i, .06) if animate else {})): s.circle(a, b, r[i] + 3, "bg").circle(a, b, r[i], "glow" if i == accent else tone(s, .45 + .4 * v[i])).circle(a, b, r[i] * .36, "bg")
        for lx, ly in ((a, b + r[i] + size + 1), (a, b - r[i] - 7), (a + r[i] + 7 + tw, b + 5), (a - r[i] - 7 - tw, b + 5)):
            q = (lx - tw - 2, ly - size * .8, lx + tw + 2, ly + size * .25); hits = sum(max(0, min(q[2], z[2]) - max(q[0], z[0])) * max(0, min(q[3], z[3]) - max(q[1], z[1])) for z in put) + 900 * (q[0] < 0 or q[2] > s.w or q[1] < 0 or q[3] > s.h)
            if best is None or hits < best[0]: best = (hits, lx, ly, q)
        put.append(best[3]); s.text(nodes[i], best[1], best[2], size, "ink", "body", "middle")
    return [(a, b, "middle") for a, b in P]


def draw_automaton(s, box, rule=30, cols=None, rows=40, start=None, gap=.14, animate=False):
    """Cellular automaton, one row per step. start: a text such as a repository name becomes the first row. Rows fade from accent to quiet."""
    x, y, w, h = box; u = h / rows; cols = cols or int(w / u); u = min(u, w / cols); x += (w - u * cols) / 2; g = automaton(rule, cols, rows, start)
    for j, r in enumerate(g):
        p, i = [], 0
        while i < cols:
            e = i
            while e < cols and r[e]: e += 1
            if e > i: p.append(f"M{n(x + u * (i + .5))} {n(y + u * (j + .5))}h{n(max(.01, u * (e - i - 1)))}"); i = e
            else: i += 1
        if p: s.path("".join(p), None, "glow" if j == 0 else tone(s, .95 - .75 * j / rows), u * (1 - gap), stroke_linecap="round", **({"style": f"animation:off {.05 * j:.2f}s"} if animate else {}))
    if animate: s.style("@keyframes off{from,to{opacity:0}}")
    return []
