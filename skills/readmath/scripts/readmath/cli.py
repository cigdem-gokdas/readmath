"""python run.py person|style|project|check|palette|shoot|preview. JSON on stdout."""
import argparse, json, sys, tempfile
from pathlib import Path
from . import look
from .check import check
from .preview import preview
from .shoot import shoot


def palette(seeds, fonts, out):
    """Draw the light and dark theme as swatches and photograph them side by side."""
    from .color import themes, contrast
    from .svg import Sheet
    ts = themes(seeds[0], seeds[1] if len(seeds) > 1 else None, fonts)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    names, files = ("panel", "line", "ink", "dim", "main", "pop", "glow"), []
    for mode, t in ts.items():
        s = Sheet(640, 420, t, f"{mode} palette for {' '.join(seeds)}")
        s.rect(0, 0, 640, 420, "bg")
        s.text(f"{mode} · {fonts}", 24, 46, 26, "ink", "display", limit=590)
        s.text("Body text in dim, set in the body face. 0123456789", 24, 72, 14, "dim")
        for i, name in enumerate(names):
            x = 24 + i * 85
            s.rect(x, 92, 76, 76, name, 10, "line")
            s.text(name, x, 188, 12, "ink", "mono")
            s.text(t[name], x, 205, 11, "dim", "mono")
            s.text(f"{contrast(t[name], t.bg):.1f}:1", x, 221, 11, "dim", "mono")
        for i, c in enumerate(t.ramp): s.rect(24 + i * 85, 244, 76, 46, c, 6)
        for i, c in enumerate(t.hues): s.circle(62 + i * 85, 340, 26, c); s.text(f"hue{i}", 62 + i * 85, 392, 11, "dim", "mono", "middle")
        f = out / f"palette-{mode}.svg"; f.write_text(s.svg(), encoding="utf-8"); files.append(f)
    sheet = out / "palette.html"
    sheet.write_text('<body style="margin:0;display:flex;gap:0">' + "".join(f'<img src="{f.name}" width="640" height="420">' for f in files), encoding="utf-8")
    png = shoot(sheet, out / "palette.png", 1280, 420, 1000, 1)
    keys = ("bg", *names, "on", "ramp", "hues")
    return {"png": str(png), "svg": [str(f) for f in files], "themes": {m: {k: getattr(t, k) for k in keys} for m, t in ts.items()}}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run.py", description="Look at a person or project, check a README, preview it.")
    common = argparse.ArgumentParser(add_help=False); common.add_argument("--out", dest="save", help="save the JSON here")
    sub = ap.add_subparsers(dest="cmd", required=True)
    def cmd(name, help_, parent=True): return sub.add_parser(name, help=help_, parents=[common] if parent else [])
    cmd("person", "public GitHub facts about a user").add_argument("login")
    p = cmd("style", "the look and taste saved on this computer, in ~/.readmath"); p.add_argument("--copy", metavar="PROJECT", help="put their style file into this project")
    cmd("account", "pack the saved look as a private plugin for the user's own Claude account; uploads nothing")
    p = cmd("project", "facts about a local checkout"); p.add_argument("path"); p.add_argument("--online", action="store_true")
    p = cmd("check", "check a README"); p.add_argument("readme"); p.add_argument("--kind", choices=["project", "profile"], default="project"); p.add_argument("--types", default=""); p.add_argument("--login", help="profile: also find repeats of this account's pinned repos"); p.add_argument("--online", action="store_true")
    p = cmd("palette", "swatch sheet of a light and dark theme"); p.add_argument("hex", nargs="+"); p.add_argument("--fonts", default="technical"); p.add_argument("--dir", default="palette")
    p = cmd("shoot", "screenshot a page or file", False); p.add_argument("url"); p.add_argument("out"); p.add_argument("--w", type=int, default=1280); p.add_argument("--h", type=int, default=800); p.add_argument("--wait", type=int, default=4000); p.add_argument("--dark", action="store_true")
    p = cmd("preview", "render a README like GitHub, light and dark, wide and phone"); p.add_argument("readme"); p.add_argument("outdir"); p.add_argument("--offline", action="store_true", help="do not send the Markdown to GitHub's renderer")
    a = ap.parse_args(argv)
    code = 0
    try:
        if a.cmd == "person": res = look.person(a.login)
        elif a.cmd == "style": res = look.style(a.copy)
        elif a.cmd == "account": res = look.account()
        elif a.cmd == "project": res = look.project(a.path, a.online)
        elif a.cmd == "check":
            pins = [r["nameWithOwner"] for r in look.person(a.login)["pinned"] or []] if a.login else ()
            found = check(a.readme, a.kind, [t.strip() for t in a.types.split(",") if t.strip()], a.online, pins)
            counts = {k: sum(f["level"] == k for f in found) for k in ("error", "warn", "note")}
            res, code = {"readme": str(Path(a.readme).resolve()), "kind": a.kind, "counts": counts, "findings": found}, 1 if counts["error"] else 0
        elif a.cmd == "palette":
            if len(a.hex) > 2: ap.error("palette takes one or two colours")
            from contextlib import redirect_stdout
            with redirect_stdout(sys.stderr): res = palette(a.hex, a.fonts, a.dir)
        elif a.cmd == "shoot": shoot(a.url, a.out, a.w, a.h, a.wait, dark=a.dark); return 0
        else: res = preview(a.readme, a.outdir, a.offline)
    except (look.LookError, OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr); return 2
    text = json.dumps(res, ensure_ascii=False, indent=1)
    if a.save: Path(a.save).write_text(text, encoding="utf-8"); print(a.save)
    else: print(text)
    return code
