"""Turns open fonts into small outline tables, so the engine needs no font library.

    npm i --prefix /tmp/fonts @fontsource/{unbounded,syne,fraunces,instrument-serif,space-grotesk,bricolage-grotesque,inter,jetbrains-mono}
    pip install fonttools brotli
    python tools/build_fonts.py /tmp/fonts/node_modules/@fontsource

Only needed when a font is added or updated. Output: one gzipped JSON per font.
"""
import gzip, json, shutil, sys
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

SRC = Path(sys.argv[1])
OUT = Path(__file__).resolve().parent.parent / "skills/readmath/assets/fonts"
FONTS = {"unbounded": (500,), "syne": (700,), "fraunces": (600,), "instrument-serif": (400,), "space-grotesk": (400, 600),
         "bricolage-grotesque": (700,), "inter": (400, 600), "jetbrains-mono": (400, 700)}
SUBSETS = ("latin", "latin-ext", "greek", "cyrillic")

for name, weights in FONTS.items():
    for w in weights:
        glyphs = {}
        for sub in SUBSETS:
            f = SRC / name / "files" / f"{name}-{sub}-{w}-normal.woff2"
            if not f.exists():
                continue
            font = TTFont(f); gs = font.getGlyphSet(); k = 1000 / font["head"].unitsPerEm
            for code, g in font.getBestCmap().items():
                if chr(code) in glyphs:
                    continue
                pen = SVGPathPen(gs, ntos=lambda v: str(round(v)))
                gs[g].draw(TransformPen(pen, (k, 0, 0, -k, 0, 0)))
                glyphs[chr(code)] = [round(gs[g].width * k), pen.getCommands()]
        raw = json.dumps(glyphs, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
        out = OUT / f"{name}-{w}.json.gz"
        out.write_bytes(gzip.compress(raw, 9, mtime=0))
        print(out.name, len(glyphs), "glyphs", out.stat().st_size // 1024, "KB")
    shutil.copy(SRC / name / "LICENSE", OUT / f"{name}-OFL.txt")
