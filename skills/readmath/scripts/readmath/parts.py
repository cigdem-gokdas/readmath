"""Layout pieces for READMEs. Each one takes (sheet, box, content, ...) with box = (x, y, w, h).

Pieces return the y where they end, unless the docstring says otherwise. height() measures a piece before you choose the sheet size."""
import base64, math, struct
from pathlib import Path
from . import type as ty
from .charts import block, broken, head, sizes, spread, _picked
from .color import contrast
from .svg import Sheet, n as _n, smooth


def height(piece, w, themes, mobile=False, pad=0):
    """The sheet height a piece needs: height(lambda s: facts(s, (0, 0, s.w, s.h), items), 880, themes)."""
    return math.ceil(piece(Sheet(w, 4000, themes["light"], "", mobile)) + pad)


def grid(s, box, count, cols=2, gap=32, row_h=None):
    """Boxes for `count` cards, left to right. One column on phones. Without row_h the rows share the height."""
    x, y, w, h = box; cols = 1 if s.mobile else min(cols, count); rows = math.ceil(count / cols)
    cw = (w - gap * (cols - 1)) / cols; row_h = row_h or (h - gap * (rows - 1)) / rows
    if cw < 120 or row_h < 24: raise ValueError(f"grid: cells would be {cw:.0f}x{row_h:.0f}px. Use fewer columns or a larger box.")
    return [(x + i % cols * (cw + gap), y + i // cols * (row_h + gap), cw, row_h) for i in range(count)]


# -- frames
def window(s, box, title=""):
    """A terminal frame. Returns the box inside it."""
    x, y, w, h = box; T, S = sizes(s); bar = 34
    if h < bar + 30: raise ValueError(f"window: {h:.0f}px is too low, use {bar + 30}px or more")
    s.rect(x + .5, y + .5, w - 1, h - 1, "panel", 8, "line", 1); s.line(x + 1, y + bar, x + w - 1, y + bar, "line", 1)
    for i in range(3): s.circle(x + 18 + i * 14, y + bar / 2, 3.5, None, "dim", 1)
    if title: s.text(title, x + w - 16, y + bar / 2 + S * .35, S, "dim", "mono", "end", limit=w - 90)
    p = 16 if s.mobile else 22
    return x + p, y + bar + p, w - 2 * p, h - bar - 2 * p


def _image(png, limit_kb):
    f = Path(png); raw = f.read_bytes(); kb = len(raw) / 1024
    kind = "png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else "jpeg" if raw[:2] == b"\xff\xd8" else "webp" if raw[8:12] == b"WEBP" else None
    if not kind: raise ValueError(f"{f.name}: not a PNG, JPEG or WebP picture")
    if kb > limit_kb: raise ValueError(f"{f.name}: {kb:.0f} KB, the limit is {limit_kb} KB, because the picture is stored inside every SVG. Make it smaller (macOS: sips -Z 1400 {f.name}), or show it with plain Markdown.")
    return struct.unpack(">II", raw[16:24]) if kind == "png" else None, f"data:image/{kind};base64,{base64.b64encode(raw).decode()}"


def frame(s, box, png=None, kind="browser", title="", limit_kb=200):
    """A real screenshot in a drawn frame: "browser", "phone", "desktop" or "plain". Returns the box of the screen.

    The file is embedded, because an SVG shown as an image cannot load other files. Pass h=None in the box to follow the PNG's shape."""
    if kind not in ("browser", "phone", "desktop", "plain"): raise ValueError(f"frame: unknown kind {kind!r}")
    x, y, w, h = box; T, S = sizes(s); size, uri = _image(png, limit_kb) if png else (None, None)
    side, top, bottom, r = {"browser": (1, 36, 1, 8), "phone": (w * .035, w * .035, w * .035, w * .13), "desktop": (8, 8, 8, 8), "plain": (1, 1, 1, 4)}[kind]
    foot = 34 if kind == "desktop" else 0; iw = w - 2 * side
    if h is None:
        if not size: raise ValueError("frame: the height can only be read from a PNG. Give h yourself.")
        h = iw * size[1] / size[0] + top + bottom + foot
    ih = h - top - bottom - foot
    if ih < 20 or iw < 20: raise ValueError(f"frame: {w:.0f}x{h:.0f}px is too small")
    s.rect(x + .5, y + .5, w - 1, h - foot - 1, "panel", r, "line", 1.5 if kind == "phone" else 1)
    if kind == "browser":
        for i in range(3): s.circle(x + 18 + i * 14, y + 18, 3.5, None, "dim", 1)
        if title: s.text(title, x + w - 16, y + 18 + S * .35, S, "dim", "body", "end", limit=w - 90)
    elif title: raise ValueError(f"frame: {kind!r} has no title bar. Write the title as a caption.")
    if foot: c = x + w / 2; s.path([(c - w * .05, y + h - foot), (c - w * .06, y + h - 1), (c + w * .06, y + h - 1), (c + w * .05, y + h - foot)], None, "line", 1); s.line(c - w * .11, y + h - 1, c + w * .11, y + h - 1, "dim", 1)
    ix, iy, ir = x + side, y + top, {"phone": r - side, "browser": 7, "desktop": 3, "plain": 3}[kind]; cid = s.uid("clip")
    shape = f"M{_n(ix)} {_n(iy)}h{_n(iw)}v{_n(ih - ir)}q0 {_n(ir)} -{_n(ir)} {_n(ir)}h-{_n(iw - 2 * ir)}q-{_n(ir)} 0 -{_n(ir)} -{_n(ir)}z" if kind == "browser" else None
    s.defs.append(f'<clipPath id="{cid}">' + (f'<path d="{shape}"/>' if shape else f'<rect x="{_n(ix)}" y="{_n(iy)}" width="{_n(iw)}" height="{_n(ih)}" rx="{_n(ir)}"/>') + "</clipPath>")
    if uri: s.add(f'<image href="{uri}" x="{_n(ix)}" y="{_n(iy)}" width="{_n(iw)}" height="{_n(ih)}" preserveAspectRatio="xMidYMin slice" clip-path="url(#{cid})"/>')
    if kind == "browser": s.line(x + 1, iy, x + w - 1, iy, "line", 1)
    return ix, iy, iw, ih


# -- facts and lists
def facts(s, box, items, title="", highlight=None):
    """Label and value, one per row: {"Runs on": "iOS 17 and later"}. Up to 12."""
    items = list(items.items()) if isinstance(items, dict) else list(items)
    if not items or len(items) > 12: raise ValueError(f"facts: {len(items)} rows, use 1 to 12")
    hot = _picked(highlight, [i[0] for i in items], "facts"); x, y, w, h = box; T, S = sizes(s); y0 = y
    if title: y = block(s, title, x, y, w, T + 2, "ink", "bold") + 12
    longest = max(s.width(k, T) for k, _ in items); col = min(longest, w * .4) + 24
    for i, (k, v) in enumerate(items):
        s.line(x, y, x + w, y, "dim" if i == 0 else "line", 1); y += 10
        a = block(s, k, x, y, col - 24, T, "dim", most=3); b = block(s, v, x + col, y, w - col, T, "main" if k in hot else "ink", "bold" if k in hot else "body", most=5); y = max(a, b) + 10
    if y > y0 + h + 1: raise ValueError(f"facts: needs {y - y0:.0f}px of height, there are {h:.0f}px")
    return y


def stack(s, box, groups, title=""):
    """Tools grouped by what they are for, as text: {"Interface": ["SwiftUI", "Core Haptics"]}. A name is never split over two lines."""
    for k, v in groups.items():
        if isinstance(v, str) or not v: raise ValueError(f"stack: {k!r} needs a list of names")
    x, y, w, h = box; T, S = sizes(s); y0 = y
    if not groups: raise ValueError("stack: no groups")
    if title: y = block(s, title, x, y, w, T + 2, "ink", "bold") + 12
    above = s.mobile; col = 0 if above else min(max(s.width(k, T) for k in groups), w * .34) + 32
    for i, (k, names) in enumerate(groups.items()):
        s.line(x, y, x + w, y, "dim" if i == 0 else "line", 1); y += 12
        end = block(s, k, x, y, w if above else col - 32, S if above else T, "dim", most=2)
        if above: y = end + 2
        cx, line = x + col, T * 1.5
        for j, name in enumerate(names):
            t = name + ("," if j < len(names) - 1 else ""); tw = s.width(t, T)
            if tw > w - col: raise ValueError(f"stack: {name!r} is wider than the column")
            if cx > x + col and cx + tw > x + w: cx = x + col; y += line
            s.text(t, cx, y + T * 1.02, T, "ink"); cx += tw + s.width(" ", T)
        y = max(y + line, 0 if above else end) + 9
    if y > y0 + h + 1: raise ValueError(f"stack: needs {y - y0:.0f}px of height, there are {h:.0f}px")
    return y


def card(s, box, title, text="", draw=None, tag="", art=.62):
    """A project: a drawing on a quiet ground, then the name and one sentence. draw(sheet, box) fills the ground and is clipped to it."""
    x, y, w, h = box; T, S = sizes(s); big = T + 5; y0 = y
    tw = s.width(tag, S) if tag else 0
    if tw > w * .45: raise ValueError(f"card: the tag {tag!r} is too long")
    k, ls = broken(s, title, big, w - (tw + 16 if tag else 0), "display", 2); bk, bl = broken(s, text, T, w, most=3) if text else (T, [])
    need = 18 + len(ls) * k * 1.3 + (8 + len(bl) * bk * 1.45 if bl else 0)
    if draw:
        ah = max(min(h - need, h * art if h * art + need <= h else h - need), 0)
        if ah < 40: raise ValueError(f"card: {h:.0f}px leaves {max(ah, 0):.0f}px for the drawing. Use {need + 100:.0f}px or more.")
        cid = s.uid("clip"); s.defs.append(f'<clipPath id="{cid}"><rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(ah)}"/></clipPath>')
        s.rect(x, y, w, ah, "panel")
        with s.group(clip_path=f"url(#{cid})"): draw(s, (x, y, w, ah))
        y += ah + 18
    else:
        if need > h + 1: raise ValueError(f"card: needs {need:.0f}px of height, there are {h:.0f}px")
        s.line(x, y, x + w, y, "dim", 1); y += 18
    if tag: s.text(tag, x + w, y + big * .95, S, "dim", anchor="end")
    for l in ls: s.text(l, x, y + big * .95, k, "ink", "display"); y += k * 1.3
    y += 8
    for l in bl: s.text(l, x, y + bk, bk, "dim"); y += bk * 1.45
    return y


def steps(s, box, items, title=""):
    """A real sequence: [(name, text)]. In a row up to four, below each other on phones. Do not number things that have no order."""
    items = [(i, "") if isinstance(i, str) else tuple(i) for i in items]
    if not 2 <= len(items) <= 8: raise ValueError(f"steps: {len(items)} steps, use 2 to 8")
    x, y, w, h = box; T, S = sizes(s); y0 = y
    if title: y = block(s, title, x, y, w, T + 2, "ink", "bold") + 16
    if s.mobile or len(items) > 4 or w / len(items) < 150:
        nw = max(s.width(str(i + 1), 26, "display") for i in range(len(items))) + 18
        for i, (a, b) in enumerate(items):
            s.line(x, y, x + w, y, "dim" if i == 0 else "line", 1); y += 14
            s.text(str(i + 1), x, y + 21, 26, "main", "display"); q = block(s, a, x + nw, y, w - nw, T + 1, "ink", "bold")
            if b: q = block(s, b, x + nw, q + 2, w - nw, T, "dim", most=5, leading=1.45)
            y = max(q, y + 26) + 14
    else:
        gap = 28; cw = (w - gap * (len(items) - 1)) / len(items); end = y
        for i, (a, b) in enumerate(items):
            cx = x + i * (cw + gap); s.line(cx, y, cx + cw, y, "dim", 1)
            s.text(str(i + 1), cx, y + 38, 30, "main", "display"); q = block(s, a, cx, y + 54, cw, T + 1, "ink", "bold", most=3)
            if b: q = block(s, b, cx, q + 4, cw, T, "dim", most=7, leading=1.45)
            end = max(end, q)
        y = end
    if y > y0 + h + 1: raise ValueError(f"steps: needs {y - y0:.0f}px of height, there are {h:.0f}px")
    return y


def layers(s, box, rows, title="", highlight=None):
    """What stands on what, top first: [("Interface", ["SwiftUI views", "Widgets"])]. Up to 7 layers."""
    rows = list(rows.items()) if isinstance(rows, dict) else [tuple(r) for r in rows]
    if not 2 <= len(rows) <= 7: raise ValueError(f"layers: {len(rows)} layers, use 2 to 7")
    hot = _picked(highlight, [r[0] for r in rows], "layers"); x, y, w, h = box; T, S = sizes(s); y0, gap, p = y, 6, 14
    if title: y = block(s, title, x, y, w, T + 2, "ink", "bold") + 14
    above = s.mobile; col = 0 if above else min(max(s.width(r[0], T, "bold") for r in rows) + 2 * p + 14, w * .36)
    for name, items in rows:
        items = [items] if isinstance(items, str) else list(items); on = name in hot
        if not items: raise ValueError(f"layers: {name!r} is empty")
        per = min(len(items), max(1, int((w - col - p) // (max(s.width(i, T) for i in items) + 2 * p + 8)))); per = max(per, 2 if len(items) > 1 else 1) if not above else per
        cw = (w - col - (p if not above else 2 * p) - 8 * (per - 1)) / per; cells = [broken(s, i, T, cw - 2 * p) for i in items]
        rh = max(len(l) for _, l in cells) * T * 1.35 + 18; nr = math.ceil(len(items) / per); H = nr * rh + (nr - 1) * 8 + 2 * p + (T * 1.35 + 6 if above else 0)
        s.rect(x, y, w, H, "main" if on else "panel", 3); ink = "on" if on else "ink"
        if above: s.text(name, x + p, y + p + T * .95, T, ink, "bold", limit=w - 2 * p)
        else: block(s, name, x + p + 4, y + H / 2, col - 2 * p, T, ink, "bold", middle=True)
        cy0 = y + p + (T * 1.35 + 6 if above else 0)
        for i, (k, ls) in enumerate(cells):
            cx, cy = x + (col if not above else p) + i % per * (cw + 8), cy0 + i // per * (rh + 8); s.rect(cx, cy, cw, rh, "bg", 2)
            for j, l in enumerate(ls): s.text(l, cx + p, cy + rh / 2 + (j - (len(ls) - 1) / 2) * k * 1.35 + k * .35, k, "ink")
        y += H + gap
    if y - gap > y0 + h + 1: raise ValueError(f"layers: needs {y - gap - y0:.0f}px of height, there are {h:.0f}px")
    return y - gap


def tree(s, box, text, highlight=None):
    """A folder tree from indented text, two spaces per level, notes after "  # ". Folders end with "/". Up to 30 lines."""
    rows = []
    for ln in text.strip("\n").split("\n"):
        if not ln.strip(): continue
        name, _, note = ln.partition("  # "); ind = len(name) - len(name.lstrip())
        if ind % 2: raise ValueError(f"tree: indent by two spaces: {ln!r}")
        rows.append((ind // 2, name.strip(), note.strip()))
    if not rows or len(rows) > 30: raise ValueError(f"tree: {len(rows)} lines, use 1 to 30. Show the folders a contributor needs.")
    base = rows[0][0]; rows = [(a - base, b, c) for a, b, c in rows]
    if any(b[0] > a[0] + 1 or b[0] < 0 for a, b in zip(rows, rows[1:])): raise ValueError("tree: a line is indented more than one level below its folder")
    hot = _picked(highlight, [r[1] for r in rows], "tree"); x, y, w, h = box; T, S = sizes(s); y0, ind = y, 20
    names = max(a * ind + s.width(b, S + .5, "monobold" if b.endswith("/") else "mono") for a, b, _ in rows); col = names + 28; under = w - col < 170; mids = []
    if names > w: raise ValueError("tree: a name is wider than the box")
    for a, b, c in rows:
        nx = x + a * ind; m = y + T * .85; mids.append(m); fold = b.endswith("/")
        s.text(b, nx, m + S * .36, S + .5, "main" if b in hot else "ink", "monobold" if fold else "mono"); y += T * 1.7
        if c: y = max(y, block(s, c, nx if under else x + col, y - 2 if under else m - S * .68, w - a * ind if under else w - col, S, "dim", most=3) + 4)
    for i, (a, _, _) in enumerate(rows):  # elbows, one trunk per folder
        kids = []
        for j in range(i + 1, len(rows)):
            if rows[j][0] <= a: break
            if rows[j][0] == a + 1: kids.append(mids[j])
        if kids:
            tx = x + a * ind + 6; note = under and rows[i][2]
            s.path("".join(f"M{_n(tx)} {_n(k)}h9" for k in kids) + f"M{_n(tx)} {_n(kids[0] - T * .8 if note else mids[i] + 10)}V{_n(kids[-1])}", None, "ramp2", 1)
    if y > y0 + h + 1: raise ValueError(f"tree: needs {y - y0:.0f}px of height, there are {h:.0f}px")
    return y


def session(s, box, text, title="", typed=True, prompt="$"):
    """A terminal with real output. Lines that start with "$ " are commands and type themselves in; the rest is what they printed. Up to 24 lines on screen.

    Repeat the commands as Markdown code in the README: nobody can copy from a picture. Pass h=None to fit the text."""
    x, y, w, h = box; T, S = sizes(s); p, k, lead = 16 if s.mobile else 22, S + .5, (S + .5) * 1.65; inner = w - 2 * p
    cw = s.width("0", k, "mono"); rows = []
    for ln in text.strip("\n").split("\n"):
        cmd = ln.startswith(prompt + " "); body = ln[len(prompt) + 1:] if cmd else ln.expandtabs(4); room = int(inner / cw) - (2 if cmd else 0); first = True
        while first or body:
            cut = len(body) if len(body) <= room else (body.rfind(" ", room // 2, room + 1) if body.rfind(" ", room // 2, room + 1) > 0 else room)
            rows.append((cmd, first, body[:cut])); body = body[cut:].lstrip(" ") if cut < len(body) else ""; first = False
    if not any(r[0] for r in rows): raise ValueError(f'session: no command. Start command lines with "{prompt} ".')
    if len(rows) > 24: raise ValueError(f"session: {len(rows)} lines on screen, readable up to 24. Cut the output, and mark the cut with a line that says so.")
    need = 34 + 2 * p + len(rows) * lead
    if h is None: h = need
    if need > h + 1: raise ValueError(f"session: needs {need:.0f}px of height, there are {h:.0f}px")
    ix, iy, iw, ih = window(s, (x, y, w, h), title); t = .3
    if typed: s.style("@keyframes typed{from{clip-path:inset(-4px 100% -4px 0)}to{clip-path:inset(-4px -4px -4px 0)}}.typed{animation:typed 1s backwards}@keyframes shown{from{opacity:0}to{opacity:1}}.shown{animation:shown .2s backwards}")
    for i, (cmd, first, body) in enumerate(rows):
        b = iy + lead * i + k
        if cmd and first:
            with s.group(**({"class_": "shown", "style": f"animation-delay:{t:.2f}s"} if typed and i else {})): s.text(prompt, ix, b, k, "main", "monobold")
        if not body.strip(): continue
        draw = lambda: s.text(body, ix + (2 * cw if cmd else 0), b, k, "ink" if cmd else "dim", "mono")
        if not typed: draw(); continue
        secs = max(len(body) * .035, .2) if cmd else 0
        with s.group(class_="typed" if cmd else "shown", style=f"animation-delay:{t:.2f}s" + (f";animation-duration:{secs:.2f}s;animation-timing-function:steps({len(body)})" if cmd else "")): draw()
        t += secs + .25 if cmd else .07
    return y + h


# -- diagrams
def _order(cols, links):
    """Order the nodes in each layer to avoid crossings: barycentre sweeps, then swaps of neighbours."""
    def cross(cols):
        pos = {v: i for c in cols for i, v in enumerate(c)}; by = {}
        for a, b in links: by.setdefault(layer[a], []).append((pos[a], pos[b]))
        return sum((p[0] - q[0]) * (p[1] - q[1]) < 0 for es in by.values() for i, p in enumerate(es) for q in es[i + 1:])
    layer = {v: i for i, c in enumerate(cols) for v in c}; near = {v: ([], []) for v in layer}
    for a, b in links: near[b][0].append(a); near[a][1].append(b)
    best, score = [list(c) for c in cols], cross(cols)
    for turn in range(12):
        side = turn % 2
        for c in (cols[1:] if side == 0 else cols[-2::-1]):
            pos = {v: i for q in cols for i, v in enumerate(q)}
            c.sort(key=lambda v: sum(pos[u] for u in near[v][side]) / len(near[v][side]) if near[v][side] else pos[v])
        moved = True
        while moved:
            moved = False
            for c in cols:
                for i in range(len(c) - 1):
                    was = cross(cols); c[i], c[i + 1] = c[i + 1], c[i]
                    if cross(cols) < was: moved = True
                    else: c[i], c[i + 1] = c[i + 1], c[i]
        if (now := cross(cols)) < score: best, score = [list(c) for c in cols], now
        if not score: break
    return best, near


def flow(s, box, nodes, edges, title="", source="", down=None):
    """How parts connect, laid out for you. Left to right, or downwards on phones. Up to 14 nodes.

    nodes: {"id": "Label"} or {"id": ("Label", "note", kind)}; kind is "step", "main", "store", "person" or "outside" (dashed).
    edges: [("a", "b")] or [("a", "b", "label")]. An edge that goes back is drawn dashed."""
    N = {k: ((v, "", "step") if isinstance(v, str) else (*v, "", "step")[:3] if len(v) == 1 else (*v, "step")[:3]) for k, v in nodes.items()}
    E = [(*e, "")[:3] for e in edges]; T, S = sizes(s)
    if not N or len(N) > 14: raise ValueError(f"flow: {len(N)} nodes, use 1 to 14. Group the details.")
    for a, b, _ in E:
        if a not in N or b not in N: raise ValueError(f"flow: edge {a!r} to {b!r} names a node that does not exist")
        if a == b: raise ValueError(f"flow: {a!r} points to itself. Say it in the note.")
    if len({e[:2] for e in E}) < len(E): raise ValueError("flow: the same edge is listed twice. Join the labels.")
    for k, v in N.items():
        if v[2] not in ("step", "main", "store", "person", "outside"): raise ValueError(f"flow: unknown kind {v[2]!r} for {k!r}")
    X, Y0, W, H = head(s, box, title, source); X, Y0, W, H = X + 1, Y0 + 1, W - 2, H - 2  # room for the outlines
    down = s.mobile if down is None else down
    # layers: turn edges of cycles around, then use the longest path
    state, back = {}, set()
    def visit(v):
        state[v] = 1
        for a, b, _ in E:
            if a == v:
                if state.get(b) == 1: back.add((a, b))
                elif b not in state: visit(b)
        state[v] = 2
    for v in sorted(N, key=lambda v: any(e[1] == v for e in E)):
        if v not in state: visit(v)
    fwd = [(b, a) if (a, b) in back else (a, b) for a, b, _ in E]; lay = dict.fromkeys(N, 0)
    for _ in N:
        for a, b in fwd: lay[b] = max(lay[b], lay[a] + 1)
    for v in N:  # a source sits next to what it feeds
        outs = [lay[b] for a, b in fwd if a == v]
        if outs and not any(b == v for _, b in fwd): lay[v] = min(outs) - 1
    cols = [[v for v in N if lay[v] == i] for i in range(max(lay.values()) + 1)]; links, chains = [], []
    for i, (a, b) in enumerate(fwd):
        chain = [a]
        for l in range(lay[a] + 1, lay[b]): q = ("via", i, l); cols[l].append(q); chain.append(q)
        chain.append(b); chains.append(chain); links += zip(chain, chain[1:])
    cols, near = _order(cols, links); depth = len(cols); most = max(len(c) for c in cols)
    # node size: the same for all, so that the picture is calm
    pad, gapc = 14, 22; gaps = [38 if down else 48] * (depth - 1)
    for e, ch in zip(E, chains):  # a label sits between two layers, or on the long run of an edge that skips one
        if e[2] and len(ch) == 2: i = lay[ch[0]]; gaps[i] = max(gaps[i], 38 + S * 1.6 if down else s.width(e[2], S) + 44)
    def size(v):
        if not isinstance(v, tuple): return across
        t = E[v[1]][2]; return 14 if not t else s.width(t, S) + 12 if down else S * 1.7
    want = max(max(s.width(v[0], T, "bold"), min(s.width(v[1], S), 150)) for v in N.values()) + 2 * pad + 2
    if down: room = min((W - gapc * (len(c) - 1) - sum(size(v) for v in c if isinstance(v, tuple))) / max(1, sum(not isinstance(v, tuple) for v in c)) for c in cols)
    else: room = (W - sum(gaps)) / depth
    nw = min(max(want, 92), 220, room)
    if nw < 76: raise ValueError(f"flow: {depth if not down else most} nodes side by side leave {nw:.0f}px each. " + ("Merge nodes or set down=False." if down else "Use down=True, shorter edge labels, or fewer nodes."))
    txt = {k: (broken(s, v[0], T, nw - 2 * pad, "bold", 3), broken(s, v[1], S, nw - 2 * pad, most=3) if v[1] else (S, [])) for k, v in N.items()}
    nh = max(len(a[1]) * a[0] * 1.3 + len(b[1]) * b[0] * 1.35 for a, b in txt.values()) + 24 + (10 if any(v[2] == "store" for v in N.values()) else 0)
    main, across = (nh, nw) if down else (nw, nh); lo, hi = (X, X + W) if down else (Y0, Y0 + H); total = depth * main + sum(gaps)
    if total > (H if down else W) + 1: raise ValueError(f"flow: needs {total:.0f}px of {'height' if down else 'width'}, there are {H if down else W:.0f}px")
    if gaps: extra = min(((H if down else W) - total) / len(gaps), 16 if down else 50); gaps = [g + extra for g in gaps]
    m0 = [Y0 if down else X + (W - depth * main - sum(gaps)) / 2]
    for g in gaps: m0.append(m0[-1] + main + g)
    mid = (lo + hi) / 2; at = {}
    for c in cols:
        for v, p in zip(c, spread([mid] * len(c), [size(v) for v in c], lo, hi, gapc)): at[v] = p
    for turn in range(24):  # pull every node towards its neighbours
        for c in (cols if turn % 2 else cols[::-1]):
            want = []
            for v in c:  # the middle of what is before and what is after; long edges prefer to stay straight
                sides = [[(at[u], 9 if isinstance(u, tuple) and isinstance(v, tuple) else 1) for u in us] for us in near[v] if us]
                ws = [(sum(p * k for p, k in q) / sum(k for _, k in q), max(k for _, k in q)) for q in sides]
                want.append(sum(p * k for p, k in ws) / sum(k for _, k in ws) if ws else at[v])
            for v, p in zip(c, spread(want, [size(v) for v in c], lo, hi, gapc)): at[v] = p
    for turn in range(3):  # remove small kinks where there is room
        for a, b in links:
            for u, v in ((a, b), (b, a)):
                c = next(q for q in cols if u in q); i = c.index(u); p = at[v]
                if .1 < abs(p - at[u]) < 9 and p - size(u) / 2 >= lo and p + size(u) / 2 <= hi and all(abs(p - at[q]) >= (size(u) + size(q)) / 2 + gapc - 6 for q in c[max(0, i - 1):i] + c[i + 1:i + 2]): at[u] = p; break
    if not down: up = min(at[v] - size(v) / 2 for v in at) - lo; at = {k: v - up for k, v in at.items()}
    box_of = {v: (at[v] - nw / 2, m0[lay[v]]) if down else (m0[lay[v]], at[v] - nh / 2) for v in N}
    L = {v: i for i, c in enumerate(cols) for v in c}; twin = {(a, b) for a, b, _ in E if (b, a) in {e[:2] for e in E}}
    P = lambda along, cross_: (cross_, along) if down else (along, cross_)
    taken = [(x, y, x + nw, y + nh) for x, y in box_of.values()]; later = []; routes = []
    for (a, b, t), chain in zip(E, chains):
        off = (-9 if (a, b) in back else 9) if (a, b) in twin else 0; pts = []  # two edges between the same nodes run side by side
        for u, v in zip(chain, chain[1:]):
            m1, m2 = m0[L[u]] + main, m0[L[v]]; c1, c2 = at[u] + off, at[v] + off; g = (m2 - m1) / 2
            if isinstance(u, tuple): pts.append(("L", P(m1 - main, c1), P(m1, c1)))
            pts.append(("C", P(m1, c1), P(m1 + g, c1), P(m2 - g, c2), P(m2, c2)))
        rev = (a, b) in back; tip = pts[0][1] if rev else pts[-1][-1]; sgn = -1 if rev else 1
        data = f"M{_n(pts[0][1][0])} {_n(pts[0][1][1])}" + "".join(q[0] + " ".join(f"{_n(u)} {_n(v)}" for u, v in q[2:]) for q in pts)
        s.path(data, None, "dim", 1.25, stroke_dasharray="4 4" if rev else None)
        s.path([(tip[0] - 4, tip[1] - 6 * sgn), tip, (tip[0] + 4, tip[1] - 6 * sgn)] if down else [(tip[0] - 6 * sgn, tip[1] - 4), tip, (tip[0] - 6 * sgn, tip[1] + 4)], None, "dim", 1.5, stroke_linecap="round", stroke_linejoin="round")
        if t: later.append((t, sorted(pts, key=lambda q: q[0])[::-1]))
        for q in pts:
            if q[0] == "C": routes.append((t, [_bez(q, i / 16) for i in range(17)]))
    for t, curves in later:
        tw = s.width(t, S); tries = []
        for q in curves:
            for f in (.5, .42, .58, .34, .66, .26, .74):
                cx, cy = _bez(q, f) if q[0] == "C" else ((q[1][0] + q[2][0]) / 2, (q[1][1] + q[2][1]) / 2); cx = min(max(cx, X + tw / 2), X + W - tw / 2); b = (cx - tw / 2 - 5, cy - S * .72, cx + tw / 2 + 5, cy + S * .72)
                if any(b[0] < k[2] and b[2] > k[0] and b[1] < k[3] and b[3] > k[1] for k in taken): continue
                tries.append((sum(o != t and any(b[0] < px < b[2] and b[1] < py < b[3] for px, py in r) for o, r in routes), len(tries), b, cx, cy))
        if not tries: raise ValueError(f"flow: no free place for the edge label {t!r}. Shorten it, or make the box larger.")
        _, _, b, cx, cy = min(tries); taken.append(b); s.rect(b[0], b[1], b[2] - b[0], b[3] - b[1], "bg"); s.text(t, cx, cy + S * .35, S, "dim", anchor="middle")
    for v, (x, y) in box_of.items():
        kind = N[v][2]; on = kind == "main"; dy = 0
        if kind == "store":
            e = 6; dy = 4; s.path(f"M{_n(x)} {_n(y + e)}a{_n(nw / 2)} {e} 0 0 1 {_n(nw)} 0v{_n(nh - 2 * e)}a{_n(nw / 2)} {e} 0 0 1 -{_n(nw)} 0z", "panel", "dim", 1); s.path(f"M{_n(x)} {_n(y + e)}a{_n(nw / 2)} {e} 0 0 0 {_n(nw)} 0", None, "dim", 1)
        elif kind == "person" and not down: ph = min(nh, sum(len(q) * k for k, q in txt[v]) * 1.35 + 22); s.rect(x, y + (nh - ph) / 2, nw, ph, "panel", ph / 2, "dim", 1)
        else: s.rect(x, y, nw, nh, "main" if on else "bg" if kind == "outside" else "panel", nh / 2 if kind == "person" else 4, None if on else "dim", 1, stroke_dasharray="3 3" if kind == "outside" else None)
        (k1, l1), (k2, l2) = txt[v]; yy = y + dy + (nh - len(l1) * k1 * 1.3 - len(l2) * k2 * 1.35) / 2
        for l in l1: s.text(l, x + nw / 2, yy + k1, k1, "on" if on else "ink", "bold", "middle"); yy += k1 * 1.3
        for l in l2: s.text(l, x + nw / 2, yy + k2, k2, "on" if on else "dim", "body", "middle"); yy += k2 * 1.35
    return max(y for _, y in box_of.values()) + nh


def _bez(q, t):
    u = 1 - t; a, b, c, e = q[1:]
    return tuple(u ** 3 * a[i] + 3 * u * u * t * b[i] + 3 * u * t * t * c[i] + t ** 3 * e[i] for i in (0, 1))


# -- small pieces
def button_size(label, theme, size=15):
    """(width, height) of the sheet for a button."""
    return math.ceil(ty.width(label, size, theme.fonts["bold"]) + 62), 44


def button(s, label, kind="main", size=15):
    """A link drawn as a button; it fills the sheet. Wrap it with picture(..., link=url). kind: "main" once per README, or "line"."""
    if kind not in ("main", "line"): raise ValueError(f"button: unknown kind {kind!r}")
    w = s.width(label, size, "bold")
    if w + 54 > s.w: raise ValueError(f"button: {label!r} needs a sheet {math.ceil(w + 62)}px wide. Use button_size().")
    on = kind == "main"; s.rect(.75, .75, s.w - 1.5, s.h - 1.5, "main" if on else "bg", 4, None if on else "dim", 1); c = "on" if on else "ink"; x, y = (s.w - w - 22) / 2, s.h / 2
    s.text(label, x, y + size * .35, size, c, "bold"); a = x + w + 10
    s.path(f"M{_n(a)} {_n(y)}h12m-4.5 -4.5l4.5 4.5l-4.5 4.5", None, c, 1.6, stroke_linecap="round", stroke_linejoin="round")
    return s.h


def divider(s, box, kind="wave", color="ramp3"):
    """A thin rule with some maths in it: "wave" (a damped pulse), "beats" (two close frequencies), "primes" (a tick at each prime) or "ruler"."""
    x, y, w, h = box; m, a = y + h / 2, h / 2 - 1
    if kind in ("wave", "beats"):
        f = (lambda t: math.exp(-(t * 7) ** 2) * math.cos(t * 62)) if kind == "wave" else lambda t: math.cos(math.pi * t) ** 2 * math.cos(t * 150) * math.cos(t * 9 * math.pi)
        k = int(w / 2.5); s.path(smooth([(x + i / k * w, m - a * f(i / k - .5)) for i in range(k + 1)]), None, color, 1.25)
    elif kind in ("primes", "ruler"):
        top = int(w // 5); s.line(x, y + h - 1, x + w, y + h - 1, color, 1)
        L = lambda i: (h * .8 if all(i % q for q in range(2, int(i ** .5) + 1)) and i > 1 else 0) if kind == "primes" else h * (.8 if i % 10 == 0 else .5 if i % 5 == 0 else .28)
        s.path("".join(f"M{_n(x + i * w / top)} {_n(y + h - 1)}v-{_n(L(i))}" for i in range(top + 1) if L(i)), None, color, 1)
    else: raise ValueError(f"divider: unknown kind {kind!r}")
    return y + h


def swatches(s, box, colors):
    """Colours with names and hex codes: {"Ink": "#1b1b1f"}. Also takes theme names such as "main"."""
    items = list(colors.items()); x, y, w, h = box; T, S = sizes(s)
    if not items or len(items) > 12: raise ValueError(f"swatches: {len(items)} colours, use 1 to 12")
    need = max(max(s.width(k, S) for k, _ in items), s.width("#000000", S, "mono"), 72) + 14; cols = min(len(items), max(1, int((w + 14) // need))); cw = (w - 14 * (cols - 1)) / cols
    if cw < need - 14: raise ValueError("swatches: a name is wider than its column")
    rows = math.ceil(len(items) / cols); sq = min((h - 12 * (rows - 1)) / rows - 44, 72)
    if sq < 20: raise ValueError(f"swatches: needs {rows * 76 - 12}px of height, there are {h:.0f}px")
    for i, (k, c) in enumerate(items):
        hx = s.color(c); a, b = x + i % cols * (cw + 14), y + i // cols * (sq + 56)
        s.rect(a + .5, b + .5, cw - 1, sq - 1, hx, 0, "line" if contrast(hx, s.t.bg) < 1.4 else None, 1); s.text(k, a, b + sq + 18, S, "ink"); s.text(hx.lower(), a, b + sq + 36, S, "dim", "mono")
    return y + rows * (sq + 56) - 12
