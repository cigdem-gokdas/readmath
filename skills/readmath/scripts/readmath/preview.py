"""Show a README the way GitHub would: light and dark, at 1012px and 390px."""
import contextlib, html, json, os, re, secrets, shutil, struct, subprocess, sys, tempfile, urllib.request, zlib
from pathlib import Path
from urllib.parse import unquote
from .look import urlopen
from .shoot import browser, shoot

WIDTHS = {"wide": 1012, "phone": 390}
COLORS = {"light": ("#ffffff", "#1f2328", "#59636e", "#d1d9e0", "#f6f8fa", "#0969da"), "dark": ("#0d1117", "#f0f6fc", "#9198a1", "#3d444d", "#151b23", "#4493f8")}
CSS = """html,body{margin:0;background:BG}body{color:INK;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;word-wrap:break-word}
.md{box-sizing:border-box;width:Wpx;padding:PADpx}a{color:LINK;text-decoration:none}img{max-width:100%;box-sizing:content-box}
h1,h2,h3,h4,h5,h6{margin:24px 0 16px;font-weight:600;line-height:1.25}h1{font-size:2em}h2{font-size:1.5em}h1,h2{padding-bottom:.3em;border-bottom:1px solid LINE}h3{font-size:1.25em}
h6{color:DIM}p,ul,ol,table,pre,blockquote,details{margin:0 0 16px}ul,ol{padding-left:2em}code{font:85%/1.45 ui-monospace,SFMono-Regular,Menlo,monospace;background:PANEL;padding:.2em .4em;border-radius:6px}
pre{background:PANEL;padding:16px;border-radius:6px;overflow:auto}pre code{padding:0;background:none}table{border-collapse:collapse;display:block;width:max-content;max-width:100%;overflow:auto}
th,td{border:1px solid LINE;padding:6px 13px}tr:nth-child(2n) td{background:PANEL}blockquote{color:DIM;border-left:.25em solid LINE;padding:0 1em;margin-left:0}hr{border:0;border-top:4px solid LINE}
.md>:first-child{margin-top:0}summary{cursor:pointer}.anchor,.octicon,.zeroclipboard-container,clipboard-copy{display:none}.markdown-heading{position:relative}"""


def inline(s):
    keep = []
    def stash(x): keep.append(x); return f"\0{len(keep) - 1}\0"
    s = re.sub(r"(`+)(.+?)\1", lambda m: stash(f"<code>{html.escape(m[2])}</code>"), s)
    s = re.sub(r"!\[([^\]]*)\]\(\s*<?([^\s)>]*)>?[^)]*\)", lambda m: stash(f'<img src="{html.escape(m[2])}" alt="{html.escape(m[1])}">'), s)
    s = re.sub(r"\[((?:[^\[\]]|\x00\d+\x00)*)\]\(\s*<?([^\s)>]*)>?[^)]*\)", lambda m: stash(f'<a href="{html.escape(m[2])}">') + m[1] + stash("</a>"), s)
    s = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: f"<strong>{m[1] or m[2]}</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    while "\0" in s: s = re.sub("\0(\\d+)\0", lambda m: keep[int(m[1])], s)
    return s


def simple_markdown(text):
    """A small offline fallback: the common blocks, with HTML passed through."""
    out, lines, i, para, lists = [], text.split("\n"), 0, [], []
    def flush():
        if para: out.append(f"<p>{inline(chr(10).join(para))}</p>"); para.clear()
    def close(n=0):
        while len(lists) > n: out.append(f"</li></{lists.pop()[1]}>")
    while i < len(lines):
        ln = lines[i]
        f = re.match(r"\s*(```+|~~~+)", ln)
        h = re.match(r" {0,3}(#{1,6})\s+(.*?)\s*#*$", ln)
        li = re.match(r"(\s*)([-*+]|\d+\.)\s+(.*)", ln)
        if f:
            flush(); close(); code = []; i += 1
            while i < len(lines) and not lines[i].strip().startswith(f[1]): code.append(lines[i]); i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(code))}</code></pre>")
        elif h: flush(); close(); out.append(f"<h{len(h[1])}>{inline(h[2])}</h{len(h[1])}>")
        elif "|" in ln and i + 1 < len(lines) and re.match(r"\s*\|?[\s:|-]*-{2,}[\s:|-]*$", lines[i + 1]):
            flush(); close(); rows = []
            cells = lambda s: [c.strip() for c in re.split(r"(?<!\\)\|", s.strip().strip("|"))]
            rows.append("<tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells(ln)) + "</tr>"); i += 2
            while i < len(lines) and "|" in lines[i]: rows.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(lines[i])) + "</tr>"); i += 1
            out.append(f"<table>{''.join(rows)}</table>"); continue
        elif li:
            flush(); depth, tag = len(li[1]), "ol" if li[2][0].isdigit() else "ul"
            while lists and depth < lists[-1][0]: close(len(lists) - 1)
            if not lists or depth > lists[-1][0]: out.append(f"<{tag}>"); lists.append((depth, tag))
            else: out.append("</li>")
            out.append(f"<li>{inline(li[3])}")
        elif ln.startswith(">"): flush(); close(); out.append(f"<blockquote>{inline(ln.lstrip('> '))}</blockquote>")
        elif re.match(r"\s*([-*_])(\s*\1){2,}\s*$", ln): flush(); close(); out.append("<hr>")
        elif re.match(r"\s*</?[a-zA-Z!]", ln) and not para: close(); out.append(inline(ln))
        elif not ln.strip(): flush(); close() if i + 1 < len(lines) and not re.match(r"\s+|([-*+]|\d+\.)\s", lines[i + 1]) else None
        elif lists: out.append(" " + inline(ln.strip()))
        else: para.append(ln)
        i += 1
    flush(); close()
    return "\n".join(out)


def hold_pictures(text):
    """GitHub's render API moves the <img> out of a <picture>, unlike its web page. Keep each one aside."""
    held = []
    def keep(m):
        held.append(m[0]); return f'<img src="readmath-picture-{len(held) - 1}">'
    parts = re.split(r"(^[ \t]*(?:```|~~~).*?^[ \t]*(?:```|~~~)[ \t]*$|`[^`\n]*`)", text, flags=re.M | re.S)  # odd parts are code
    return "".join(x if i % 2 else re.sub(r"<picture\b.*?</picture>", keep, x, flags=re.S | re.I) for i, x in enumerate(parts)), held


def render_markdown(text, offline):
    """(html, renderer name)"""
    text, held = hold_pictures(text)
    body = None if offline else github_markdown(text)
    renderer = "github" if body else "local"
    body = body or simple_markdown(re.sub(r"<!--.*?-->", "", text, flags=re.S))
    body = re.sub(r'<img\b[^>]*src="readmath-picture-(\d+)"[^>]*>', lambda m: held[int(m[1])], body)
    return re.sub(r"<li>(\s*(?:<p[^>]*>)?)\[([ xX])\] ", lambda m: f"<li>{m[1]}{'☐' if m[2] == ' ' else '☑'} ", body), renderer


def github_markdown(text):
    """GitHub's own renderer, or None when it cannot be reached."""
    body = json.dumps({"text": text, "mode": "markdown"})
    try:
        if shutil.which("gh"):
            r = subprocess.run(["gh", "api", "markdown", "--input", "-"], input=body, capture_output=True, text=True, timeout=60)
            if not r.returncode: return r.stdout
        head = {"Accept": "text/html", "User-Agent": "readmath"}
        if os.environ.get("GITHUB_TOKEN"): head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
        with urlopen(urllib.request.Request("https://api.github.com/markdown", body.encode(), head)) as r: return r.read().decode()
    except (OSError, subprocess.TimeoutExpired): return None


def matches(media, theme, width):
    """Does a <source media> query hold? Unknown features count as no."""
    for query in (media or "").split(","):
        ok = True
        for cond in re.findall(r"\(([^)]*)\)", query):
            k, _, v = (p.strip() for p in cond.partition(":"))
            px = re.match(r"[\d.]+", v)
            if k == "prefers-color-scheme": ok &= v == theme
            elif k == "max-width" and px: ok &= width <= float(px[0])
            elif k == "min-width" and px: ok &= width >= float(px[0])
            else: ok = False
        if ok: return True
    return False


def attrs(tag): return {k.lower(): html.unescape(a or b) for k, a, b in re.findall(r"""([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""", tag)}


def still(svg, folder):
    """A copy of an SVG frozen on its finished frame: screenshots do not run animations inside <img>."""
    text = svg.read_text(encoding="utf-8", errors="replace")
    if "@keyframes" not in text: return svg
    folder.mkdir(exist_ok=True)
    out = folder / f"{zlib.crc32(str(svg).encode()):08x}-{svg.name}"
    out.write_text(text.replace("</svg>", "<style>*{animation:none!important}</style></svg>"), encoding="utf-8")
    return out


def adapt(body, theme, width, root, base, frozen=None):
    """Resolve <picture> for one theme and width, make local images absolute, drop what GitHub drops."""
    body = re.sub(r"<(script|style|iframe|object|form)\b.*?</\1\s*>|</?(script|iframe|object|embed|link|meta|base|form)\b[^>]*>", "", body, flags=re.S | re.I)
    body = re.sub(r"\s(on\w+|style|class)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", body)
    def pick(m):
        inner = m[0]
        img = re.search(r"<img\b[^>]*>", inner, re.I)
        if not img: return ""
        for s in re.findall(r"<source\b[^>]*>", inner, re.I):
            a = attrs(s)
            if a.get("srcset") and matches(a.get("media"), theme, width):
                rest = re.sub(r"\ssrc\s*=\s*(\"[^\"]*\"|'[^']*')", "", img[0])
                return rest.replace("<img", f'<img src="{html.escape(a["srcset"].split(",")[0].split()[0])}"', 1)
        return img[0]
    body = re.sub(r"<themed-picture[^>]*>|</themed-picture>", "", body)
    body = re.sub(r"<picture\b.*?</picture>", pick, body, flags=re.S | re.I)
    def fix(m):
        src = html.unescape(m[3])
        hidden = src.endswith("#gh-dark-mode-only") and theme != "dark" or src.endswith("#gh-light-mode-only") and theme != "light"
        if hidden: return 'src="" hidden'
        if re.match(r"(https?:|data:|//)", src): return m[0]
        u = unquote(src.split("#")[0].split("?")[0])
        p = (root / u.lstrip("/") if u.startswith("/") else base / u).resolve()
        ok = p == root or root in p.parents  # never show files from outside the repo
        if ok and frozen and p.suffix.lower() == ".svg" and p.is_file(): p = still(p, frozen)
        return f'src="{p.as_uri() if ok else "missing"}"'
    return re.sub(r"\bsrc\s*=\s*((\")([^\"]*)\"|'[^']*')", lambda m: fix(m) if m[3] is not None else m[0], body)


def page(body, theme, width, nonce):
    bg, ink, dim, line, panel, link = COLORS[theme]
    css = CSS
    for k, v in (("BG", bg), ("INK", ink), ("DIM", dim), ("LINE", line), ("PANEL", panel), ("LINK", link), ("Wpx", f"{width}px"), ("PADpx", "16px" if width < 600 else "32px")): css = css.replace(k, v)
    csp = f"default-src 'none'; img-src file: https: data:; style-src 'unsafe-inline'; script-src 'nonce-{nonce}'"
    measure = f"<script nonce=\"{nonce}\">addEventListener('load',()=>document.body.setAttribute('data-h',Math.ceil(document.querySelector('.md').getBoundingClientRect().height)))</script>"
    return f'<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="{csp}"><style>:root{{color-scheme:{theme}}}{css}</style><body><div class="md">{body}</div>{measure}</body>'


def height(file):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
        try: dom = subprocess.run([browser(), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={prof}", "--window-size=1012,800", "--virtual-time-budget=5000", "--dump-dom", file.as_uri()], capture_output=True, text=True, timeout=90).stdout
        except subprocess.TimeoutExpired: dom = ""
    m = re.search(r'data-h="(\d+)"', dom)
    return min(16000, max(200, int(m[1]))) if m else 4000


def crop_width(png, width):
    """Cut a PNG to `width` pixels. Chrome will not open windows narrower than 500, so phones are cropped.
    PNG row filters only look left and up, so cutting the right side of each filtered row is safe."""
    data = png.read_bytes()
    pos, idat, head = 8, b"", None
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8]); chunk = data[pos + 8:pos + 8 + n]; pos += 12 + n
        if kind == b"IHDR": head = list(struct.unpack(">IIBBBBB", chunk))
        elif kind == b"IDAT": idat += chunk
    w, h, depth, color = head[:4]
    if w <= width or depth != 8 or head[6]: return
    bpp = {0: 1, 2: 3, 4: 2, 6: 4}[color]
    raw, stride = zlib.decompress(idat), 1 + w * bpp
    cut = b"".join(raw[y * stride:y * stride + 1 + width * bpp] for y in range(h))
    ch = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    head[0] = width
    png.write_bytes(data[:8] + ch(b"IHDR", struct.pack(">IIBBBBB", *head)) + ch(b"IDAT", zlib.compress(cut)) + ch(b"IEND", b""))


def preview(readme, outdir, offline=False, shots=True):
    """Write {theme}-{wide|phone}.html and .png. Returns what was made."""
    readme, out = Path(readme).resolve(), Path(outdir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    root = next((p for p in [readme.parent, *readme.parents] if (p / ".git").exists() and p != Path.home()), readme.parent)
    text = readme.read_text(encoding="utf-8", errors="replace")
    body, renderer = render_markdown(text, offline)
    made, nonce = [], secrets.token_hex(8)
    for theme in COLORS:
        for name, width in WIDTHS.items():
            f = out / f"{theme}-{name}.html"
            f.write_text(page(adapt(body, theme, width, root, readme.parent, out / "still"), theme, width, nonce), encoding="utf-8")
            entry = {"theme": theme, "width": width, "html": str(f)}
            if shots:
                h = height(f)
                png = out / f"{theme}-{name}.png"
                with contextlib.redirect_stdout(sys.stderr): shoot(f, png, max(500, width), h, 5000, 1, theme == "dark", still=True)
                if width < 500: crop_width(png, width)
                entry.update(png=str(png), height=h)
            made.append(entry)
    return {"readme": str(readme), "renderer": renderer, "previews": made}
