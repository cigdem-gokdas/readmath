"""Small pastel objects and architecture drawings made of them: a phone, a cloud, a database, and arrows between. No boxes, no background."""
import math

# (base, light), readable on white and on GitHub's dark page
CORAL, SAFFRON, TEAL, GREEN = ("#e58c86", "#ffc9c1"), ("#eeb04a", "#ffe0a0"), ("#6fb7bd", "#bfe6e6"), ("#7dbb95", "#c6ebd1")
SKIN, INK, PAPER = ("#eab690", "#ffe3cb"), ("#4a3f3d", "#75655f"), ("#e6d3ac", "#fff6df")
BROWN, WOOD, STEEL, SKY = ("#8a5f49", "#c39a7f"), ("#c79a6b", "#ecc9a0"), ("#93a0ab", "#d3dbe1"), ("#7fb4da", "#c5e2f6")
PETAL = ("#b49af5", "#c9b2ff")
KINDS = tuple("phone browser laptop cloud spark data photo shield gauge card chat ear sound face statue scissors brush bones cube ruler book rules gear coin medal house flower".split())


def say(s, words, x, y, size, colour="ink", *a, **k): return s.text(words, x, y, size, colour, *a, on=s.t.bg, **k)


def thing(s, kind, x, y, k=1.):
    """A small pastel object around (x, y), about 60 px wide."""
    R = lambda a, b, w, h, c, r=4: s.rect(x + a * k, y + b * k, w * k, h * k, c, r * k)
    O = lambda a, b, r, c: s.circle(x + a * k, y + b * k, r * k, c)
    P = lambda pts, c, **o: s.path([(x + a * k, y + b * k) for a, b in pts], c, close=True, **o)
    E_ = lambda a, b, u, v, c: s.path([(a + u * math.cos(i * math.pi / 24), b + v * math.sin(i * math.pi / 24)) for i in range(48)], c, close=True)
    L = lambda pts, c, w=3: s.path([(x + a * k, y + b * k) for a, b in pts], None, c, w * k, stroke_linecap="round", stroke_linejoin="round")
    co, sa, te, gr, sk, ink, pa, wo, st, sy = (q for q in (CORAL, SAFFRON, TEAL, GREEN, SKIN, INK, PAPER, WOOD, STEEL, SKY)); d = ink[0]
    def cloud(c): [O(a, b, r, c) for a, b, r in ((-14, 6, 13), (2, -4, 17), (17, 7, 12))]; R(-16, 4, 34, 15, c, 7)
    if kind == "phone": R(-17, -30, 34, 60, d, 8); R(-14, -25, 28, 47, co[1], 4); R(-10, -20, 20, 13, co[0], 3); R(-10, -3, 20, 4, pa[1], 2); R(-10, 5, 13, 4, pa[1], 2); O(0, 26, 1.8, pa[1])
    elif kind == "browser": R(-31, -23, 62, 46, sy[0], 6); R(-28, -13, 56, 33, pa[1], 3); [O(-25 + 7 * i, -18, 2.2, pa[1]) for i in range(3)]; R(-22, -7, 20, 21, sy[1], 3); R(3, -6, 20, 4, st[0], 2); R(3, 2, 14, 4, st[1], 2)
    elif kind == "laptop": R(-24, -22, 48, 33, d, 5); R(-21, -19, 42, 27, te[1], 3); P([(-24, 13), (24, 13), (31, 21), (-31, 21)], st[0]); L([(-6, -11), (-12, -5.5), (-6, 0)], te[0]); L([(6, -11), (12, -5.5), (6, 0)], te[0])
    elif kind == "cloud": cloud(sy[1]); R(-8, 0, 20, 5, sy[0], 2.5); R(-8, 8, 13, 5, sy[0], 2.5)
    elif kind == "spark": P([(0, -30), (6, -7), (28, 0), (6, 7), (0, 30), (-6, 7), (-28, 0), (-6, -7)], sa[1]); P([(0, -16), (4, -4), (15, 0), (4, 4), (0, 16), (-4, 4), (-15, 0), (-4, -4)], sa[0]); P([(22, -28), (24, -21), (31, -19), (24, -17), (22, -10), (20, -17), (13, -19), (20, -21)], co[1])
    elif kind == "data":
        for i, c in enumerate((gr[0], gr[1], gr[0])):
            b = 14 - i * 15; R(-23, b - 7, 46, 14, c, 6); O(-14, b, 1.9, pa[1])
        E_(x, y - 22 * k, 22 * k, 5 * k, gr[1])
    elif kind == "photo": R(-27, -23, 54, 46, pa[1], 5); R(-23, -19, 46, 38, sy[1], 3); O(11, -9, 5.5, sa[1]); P([(-23, 17), (-8, -4), (4, 9), (11, 2), (23, 15), (23, 19), (-23, 19)], gr[0])
    elif kind == "shield": P([(0, -30), (24, -21), (22, 6), (0, 30), (-22, 6), (-24, -21)], te[0], stroke_linejoin="round"); P([(0, -23), (17, -16), (16, 4), (0, 22), (-16, 4), (-17, -16)], te[1]); L([(-8, 0), (-2, 7), (9, -8)], te[0], 4)
    elif kind == "gauge": O(0, 2, 27, sa[1]); O(0, 2, 20, pa[1]); L([(0, 2), (9, -9)], co[0], 4); O(0, 2, 4, d); [O(15 * math.cos(q), 2 - 15 * math.sin(q), 1.8, sa[0]) for q in (0, .8, 1.57, 2.35, 3.14)]
    elif kind == "card": R(-30, -20, 60, 40, co[1], 6); R(-30, -11, 60, 9, co[0], 0); R(-23, 6, 17, 6, pa[1], 2)
    elif kind == "chat": R(-30, -24, 42, 28, te[1], 9); P([(-20, 2), (-8, 2), (-21, 12)], te[1]); [O(-19 + 10 * i, -10, 2.6, te[0]) for i in range(3)]; R(-6, -2, 36, 24, co[1], 8); P([(12, 20), (23, 20), (24, 29)], co[1]); R(2, 5, 20, 4, co[0], 2); R(2, 12, 12, 4, co[0], 2)
    elif kind == "ear": O(0, -12, 14, co[1]); R(-14, -12, 28, 22, co[1], 13); R(-3, 16, 6, 12, st[0], 2); R(-13, 26, 26, 5, st[0], 2.5); [R(-8, -15 + 8 * i, 16, 3.5, co[0], 1.7) for i in range(3)]
    elif kind == "sound": P([(-28, -9), (-16, -9), (-2, -21), (-2, 21), (-16, 9), (-28, 9)], sa[0], stroke_linejoin="round"); [L([(5 + 9 * i, -8 - 5 * i), (10 + 11 * i, 0), (5 + 9 * i, 8 + 5 * i)], sa[1], 4) for i in range(2)]
    elif kind == "face": E_(x, y - 3 * k, 25 * k, 28 * k, BROWN[0]); R(-25, 0, 50, 25, BROWN[0], 8); R(-6, 10, 12, 16, sk[0], 3); E_(x, y, 17 * k, 21 * k, sk[1]); P([(-17, -6), (-9, -20), (12, -20), (17, -6), (4, -13)], BROWN[0]); O(-6, 0, 2.2, d); O(6, 0, 2.2, d); E_(x, y + 11 * k, 5 * k, 2.8 * k, co[0])
    elif kind == "statue": E_(x, y - 9 * k, 14 * k, 17 * k, st[1]); R(-5, 4, 10, 12, st[0], 3); P([(-24, 28), (-20, 15), (-6, 11), (6, 11), (20, 15), (24, 28)], st[1], stroke_linejoin="round"); O(-5, -9, 1.6, st[0]); O(5, -9, 1.6, st[0])
    elif kind == "scissors": [s.circle(x + a * k, y + 17 * k, 7 * k, None, co[0], 4.5 * k) for a in (-13, 13)]; L([(-9, 11), (11, -26)], st[0], 5); L([(9, 11), (-11, -26)], st[1], 5); O(0, -6, 2.6, d)
    elif kind == "brush": L([(24, -26), (2, -1)], wo[0], 7); P([(-2, -7), (8, 3), (0, 14), (-20, 24), (-15, 4)], co[1]); P([(-10, 5), (-2, 12), (-20, 24)], co[0]); L([(6, -6), (-1, 1)], st[0], 9)
    elif kind == "bones": [(O(a, b, 5.5, c), O(a + e, b + f, 5.5, c), L([(a, b), (a + e, b + f)], c, 6)) for a, b, e, f, c in ((0, -24, 0, 20, sa[1]), (-4, -4, -20, 6, sa[0]), (4, -4, 20, 6, sa[0]), (-3, 2, -8, 24, sa[1]), (3, 2, 8, 24, sa[1]))]
    elif kind == "cube": P([(0, -29), (26, -15), (0, -1), (-26, -15)], co[1]); P([(-26, -15), (0, -1), (0, 29), (-26, 14)], co[0]); P([(26, -15), (0, -1), (0, 29), (26, 14)], sa[1])
    elif kind == "ruler": R(-31, -11, 62, 22, sa[1], 4); [R(-25 + 8 * i, -11, 2.4, 12 if i % 2 == 0 else 7, sa[0], 1) for i in range(7)]
    elif kind == "book": P([(0, -18), (-29, -22), (-29, 17), (0, 22)], gr[1]); P([(0, -18), (29, -22), (29, 17), (0, 22)], gr[0]); [L([(-23, -11 + 9 * i), (-7, -8 + 9 * i)], gr[0], 2.6) for i in range(3)]; [L([(7, -8 + 9 * i), (23, -11 + 9 * i)], gr[1], 2.6) for i in range(3)]
    elif kind == "rules": R(-21, -28, 42, 56, pa[1], 5); R(-21, -28, 42, 8, pa[0], 4); [(L([(-15, -9 + 13 * i), (-12, -6 + 13 * i), (-7, -12 + 13 * i)], gr[0], 3), R(-2, -11 + 13 * i, 16, 4, st[0], 2)) for i in range(3)]
    elif kind == "gear": [P([(q * math.cos(a + e), q * math.sin(a + e)) for q, e in ((20, -.2), (30, -.13), (30, .13), (20, .2))], st[0]) for a in (i * math.pi / 4 for i in range(8))]; O(0, 0, 22, st[0]); O(0, 0, 15, st[1]); O(0, 0, 6.5, st[0])
    elif kind == "coin": O(0, 0, 27, sa[0]); O(0, 0, 21, sa[1]); L([(-11, 6), (-4, -2), (2, 3), (11, -9)], sa[0], 4)
    elif kind == "medal": P([(-15, -30), (-2, -30), (7, 0), (-7, 2)], te[0]); P([(15, -30), (2, -30), (-7, 0), (7, 2)], te[1]); O(0, 11, 19, sa[0]); O(0, 11, 14, sa[1]); P([((9 if i % 2 == 0 else 4) * math.sin(i * math.pi / 5), 11 - (9 if i % 2 == 0 else 4) * math.cos(i * math.pi / 5)) for i in range(10)], sa[0])
    elif kind == "house": P([(0, -29), (31, -3), (-31, -3)], co[0], stroke_linejoin="round"); R(-22, -4, 44, 31, pa[1], 3); R(-6, 8, 13, 19, wo[0], 3); R(-17, 4, 8, 8, sy[1], 2); R(11, 4, 8, 8, sy[1], 2)
    elif kind == "flower":
        for a in (-38, 38, 0): c, z = math.cos(math.radians(a)), math.sin(math.radians(a)); P([(u * c - v * z, 8 + u * z + v * c) for u, v in ((0, 0), (-9, -14), (-7, -27), (0, -37), (7, -27), (9, -14))], PETAL[1] if a else PETAL[0], stroke_linejoin="round")
        L([(0, 8), (0, 29)], gr[0], 4); L([(0, 27), (-14, 12)], gr[1], 4)
    else: raise ValueError(f"no drawing for {kind!r}. There are: {', '.join(KINDS)}")


def architecture(nodes, edges):
    """How a system is built, as things and arrows. Returns a draw function for render().

    nodes: {id: (thing, name, note, column, row)}; edges: [(a, b)] or [(a, b, "why")]. On phones columns become rows.
    Size: about 165 px of height per row, at most 6 columns on 860 px. An arrow must not pass over a thing between its ends."""
    def draw(s):
        nc, nr = (max(v[i] for v in nodes.values()) + 1 for i in (3, 4)); K = 1 if s.mobile else 1.12
        across, along = (nr, nc) if s.mobile else (nc, nr); cw, ch = s.w / across, s.h / along; at = {}
        for i, (kind, name, note, c, r) in nodes.items():
            a, b = (r, c) if s.mobile else (c, r); x, y = cw * (a + .5), ch * (b + .5) - 22; at[i] = x, y
        for a, b, *why in edges:
            (x0, y0), (x1, y1) = at[a], at[b]; side = (abs(y1 - y0) < 9 or not s.mobile) and abs(x1 - x0) > 9; e = 42 * K
            if side: g = 1 if x1 > x0 else -1; p, q = (x0 + g * e, y0), (x1 - g * e, y1); m = (q[0] - p[0]) / 2; c1, c2 = (p[0] + m, p[1]), (q[0] - m, q[1]); tip = [(q[0] - 7 * g, q[1] - 5), q, (q[0] - 7 * g, q[1] + 5)]
            else: g = 1 if y1 > y0 else -1; p, q = (x0, y0 + (76 * K if g > 0 else -36 * K)), (x1, y1 - (38 * K if g > 0 else -76 * K)); m = (q[1] - p[1]) / 2; c1, c2 = (p[0], p[1] + m), (q[0], q[1] - m); tip = [(q[0] - 5, q[1] - 7 * g), q, (q[0] + 5, q[1] - 7 * g)]
            s.path(f"M{p[0]:.1f} {p[1]:.1f}C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {q[0]:.1f} {q[1]:.1f}", None, "dim", 1.8, stroke_linecap="round"); s.path(tip, None, "dim", 1.8, stroke_linecap="round", stroke_linejoin="round")
            if why: say(s, why[0], (p[0] + q[0]) / 2 + (0 if side else 8), (p[1] + q[1]) / 2 - (8 if side else -4), 13, "dim", "body", "middle" if side else "start")
        for i, (kind, name, note, c, r) in nodes.items():
            x, y = at[i]; thing(s, kind, x, y, K); say(s, name, x, y + 53 * K, 15, "ink", "bold", "middle", limit=cw - 8); say(s, note, x, y + 53 * K + 18, 13, "dim", "body", "middle", limit=cw - 6)
    return draw
