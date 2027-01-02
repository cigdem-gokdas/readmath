# ruff: noqa
"""Draws the pictures of this README with readmath itself: python3 tools/readme_art.py"""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT); os.environ.setdefault("READMATH", str(ROOT / "skills/readmath/scripts"))
import sys; from pathlib import Path
sys.path.insert(0, str(Path.home() / ".readmath"))      # the drawing style stays on the author's computer, see github.com/cigdem-gokdas/readmath
from readme_style import *
from readmath.maths import Scene, bezier, box, ellipse, leaf, segment


def petal(L, w): return (leaf(L, w * 2) | leaf(L * .8, w * 2.1).move(0, L * .16)).blend(ellipse(w * .92, L * .25, 0, L * .6), .06)


def page(t=1):
    """A README page with a crocus growing out of it."""
    s = Scene((-1, -1.02, 1, .98), gap=.035); b = (0, -.3)
    s.put(box(1.16, .86, 0, -.55, .05), 6, .12)
    for i, w in enumerate((.42, .26, .34)): s.put(box(w, .06, -.46 + w / 2, -.34 - i * .16, .02), 5, shade=.9, gap=0)
    s.put(box(.3, .06, .31, -.82, .02), 1, shade=1, gap=0)
    k = .3 + .7 * t; s.put(bezier((0, -.86), (.02, -.6), (0, -.28), .04, .07), 3, .08)
    for a, bend in ((-1, -.62), (1, .66)): s.put(bezier((.02 * a, -.84), (.12 * a, -.5), (bend * k, -.05 - .1 * (1 - t)), .045, .02), 3, .05, gap=.02)
    size = lambda p: p.scale(.92 * k)
    for a in (-1, 1): s.put(size(petal(1.2, .19)).turn(a * (3 + 15 * t)).move(*b), 2, .16)
    if t > .5:
        for a, L in ((-9, .92), (9, .92), (0, 1.02)):
            x, y = -math.sin(math.radians(a)) * L * k, b[1] + math.cos(math.radians(a)) * L * k
            s.put(segment(0, b[1] + .3, x, y, .03), 1, .05, gap=.015); s.put(ellipse(.05, .08, x, y), 1, .07, gap=.015)
    for a in (-1, 1): s.put(size(petal(1.2, .23)).turn(a * (3 + 37 * t)).move(*b), 0, .2)
    s.put(size(petal(1.12 - .3 * t, .21)).move(*b), 0, .18)
    return s


FOUND = (("repeat what the page already shows", 75.7, SAFFRON), ("say who the person is", 68.5, TEAL), ("show their tools", 56.1, TEAL), ("read like a CV", 1.1, TEAL))
save(hero("readmath", "A Claude skill that designs GitHub READMEs. Every picture is drawn with maths and code.", page, "for your profile and your projects", frames=5, inks=FLOWER), "hero", (860, 300), (440, 480),
     "readmath. A Claude skill that designs GitHub READMEs. Every picture is drawn with maths and code. For your profile and your projects. A crocus made of dots grows out of a README page.")
for n, alt in (("profile", "A profile README: a crocus, the tech stack in drawings and the path from computer engineering to mathematics"), ("sherlockai", "The README of SherlockAI: a detective made of dots and a real screen of the game"),
               ("photo2avatar", "The README of photo2avatar: a talking face and the pipeline in pictures"), ("photo2object", "The README of photo2object: a mug beside a ruler, and real results")): pic(f"examples/{n}.jpg", n, alt, 424)
save(architecture({"in": ("book", "Your material", "CV, account, repo", 0, 0), "look": ("chat", "Look and ask", "read, run, ask once", 1, 0), "style": ("brush", "Your style", "one for all repos", 2, 0), "draw": ("ruler", "Draw", "formulas to SVG", 3, 0), "check": ("shield", "Check", "light, dark, phone", 4, 0), "yes": ("face", "Your yes", "then publish", 5, 0)},
                  [("in", "look"), ("look", "style"), ("style", "draw"), ("draw", "check"), ("check", "yes")]), "flow", (860, 150), (440, 800),
     "How a README is made: your material is read and run and you are asked once, one style is chosen for all repos, pictures are drawn from formulas, everything is checked in light, dark and on phones, and published only after your yes")
save(bars("What 540 profile READMEs do", "", FOUND, 80, lambda v: f"{v} %"), "found", (860, 230), (440, 290), "What 540 profile READMEs do: " + ", ".join(f"{v} % {n}" for n, v, _ in FOUND))
