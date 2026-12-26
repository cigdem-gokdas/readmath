import math, re, sys, unittest
from pathlib import Path
from xml.dom.minidom import parseString

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "readmath" / "scripts"))
from readmath import Sheet, maths as M, subjects as S, themes

TH = themes("#7c5cff", "#ffb224"); BOX = (20, 20, 320, 260); V = [9, 7, 4, 6, 3, 5, 2]; MANY = [(i * 7) % 11 for i in range(120)]
RING = [(math.cos(i / 10), math.sin(i / 10)) for i in range(63)]
MOTIFS = {
    "rose": lambda s, a: M.draw_rose(s, BOX, V, animate=a), "maurer": lambda s, a: M.draw_rose(s, BOX, animate=a), "superformula": lambda s, a: M.draw_superformula(s, BOX, animate=a),
    "lissajous": lambda s, a: M.draw_lissajous(s, BOX, animate=a), "harmonograph": lambda s, a: M.draw_harmonograph(s, BOX, "ada", animate=a), "spirograph": lambda s, a: M.draw_spirograph(s, BOX, animate=a),
    "seeds": lambda s, a: M.draw_seeds(s, BOX, MANY, animate=a), "spiral": lambda s, a: M.draw_spiral(s, BOX, MANY, animate=a), "shell": lambda s, a: M.draw_shell(s, BOX, MANY[:30], animate=a),
    "butterfly": lambda s, a: M.draw_butterfly(s, BOX, animate=a), "waves": lambda s, a: M.draw_waves(s, BOX, [(.3, .5, 1), (.7, .5, 1)]), "terrain": lambda s, a: M.draw_terrain(s, BOX, [(.3, .4, 9), (.7, .6, 3)], animate=a),
    "flow": lambda s, a: M.draw_flow(s, BOX, animate=a), "attractor": lambda s, a: M.draw_attractor(s, BOX, animate=a), "lorenz": lambda s, a: M.draw_lorenz(s, BOX, animate=a), "plant": lambda s, a: M.draw_plant(s, BOX, V, animate=a),
    "hilbert": lambda s, a: M.draw_curve(s, BOX, "hilbert", 4, .6, animate=a), "bush": lambda s, a: M.draw_curve(s, BOX, "bush", 3, animate=a), "koch": lambda s, a: M.draw_koch(s, BOX, animate=a),
    "pack": lambda s, a: M.draw_pack(s, BOX, V, list("abcdefg"), animate=a), "voronoi": lambda s, a: M.draw_voronoi(s, BOX, V, list("abcdefg"), animate=a), "truchet": lambda s, a: M.draw_truchet(s, BOX, 12, 9, MANY, animate=a),
    "knot": lambda s, a: M.draw_knot(s, BOX, animate=a), "torus": lambda s, a: M.draw_surface(s, BOX, animate=a), "mobius": lambda s, a: M.draw_surface(s, BOX, M.mobius, 50, 8, solid=False, animate=a),
    "landscape": lambda s, a: M.draw_landscape(s, BOX, [MANY[i:i + 7] for i in range(30)], animate=a), "epicycles": lambda s, a: M.draw_epicycles(s, BOX, RING, animate=a), "hyperbolic": lambda s, a: M.draw_hyperbolic(s, BOX, values=MANY, animate=a),
    "ridges": lambda s, a: M.draw_ridges(s, BOX, animate=a), "graph": lambda s, a: M.draw_graph(s, BOX, ["one", "two", "three"], [(0, 1), (1, 2)], animate=a), "automaton": lambda s, a: M.draw_automaton(s, BOX, start="readmath", animate=a)}
PRINTS = {"ascii": M.draw_ascii, "halftone": M.draw_halftone, "hatch": M.draw_hatch, "stipple": M.draw_stipple, "relief": M.draw_relief}


def sheet(draw, mode="light"):
    s = Sheet(360, 300, TH[mode], "test"); out = draw(s); return s.svg(), out


class Motifs(unittest.TestCase):
    def check(self, svg):
        parseString(svg); self.assertNotRegex(svg, r"\b(nan|inf)\b"); self.assertNotIn("<script", svg); self.assertNotRegex(svg, r'(href|src)="(?!#)'); self.assertLess(len(svg), 120 * 1024)

    def test_every_motif(self):
        for name, f in MOTIFS.items():
            for animate in (False, True):
                with self.subTest(name, animate=animate):
                    a, anchors = sheet(lambda s: f(s, animate)); self.check(a); self.assertEqual(a, sheet(lambda s: f(s, animate))[0])
                    for x, y, side in anchors: self.assertTrue(-20 <= x <= 380 and -20 <= y <= 320); self.assertIn(side, ("start", "middle", "end"))
                    if not animate: self.assertNotIn("animation:", re.sub(r"<style>.*?</style>", "", a))

    def test_one_anchor_per_value(self):
        for name, count in (("rose", 7), ("seeds", 120), ("spiral", 120), ("shell", 30), ("plant", 7), ("pack", 7), ("voronoi", 7), ("terrain", 2), ("graph", 3)):
            with self.subTest(name): self.assertEqual(len(sheet(lambda s: MOTIFS[name](s, False))[1]), count)

    def test_subjects_in_every_print(self):
        for name, make in S.ALL.items():
            for kind, p in PRINTS.items():
                for mode in TH:
                    with self.subTest(name, print=kind, mode=mode): svg = sheet(lambda s: p(s, make(), BOX), mode)[0]; self.check(svg); self.assertGreater(len(svg), 2500)

    def test_morph_rests_on_the_last_frame(self):
        svg, _ = sheet(lambda s: M.draw_morph(s, S.rocket, BOX, 5, 40)); self.check(svg)
        for tag in re.findall(r"<g[^>]*animation:on[^>]*>", svg): self.assertIn('opacity="0"', tag)  # early frames are hidden without animation
        for tag in re.findall(r"<g[^>]*animation:off[^>]*>", svg): self.assertNotIn("opacity=", tag)  # the last one is visible


class Geometry(unittest.TestCase):
    def inside(self, pts, box=BOX, slack=.01):
        x, y, w, h = box
        for p in pts: self.assertTrue(x - slack <= p[0] <= x + w + slack and y - slack <= p[1] <= y + h + slack, p)

    def test_bounds(self):
        for pts in (M.lissajous(3, 4, .5, BOX), M.harmonograph("x", BOX), M.butterfly(BOX), M.lorenz(BOX), M.attractor("dejong", BOX), M.lsystem("dragon", 8, BOX)[0][0]): self.inside(pts)
        for line in M.flow(BOX, lambda x, y: x / 50): self.inside(line)
        for pts in (M.rose(5, 50, 50, 40), M.maurer(6, 71, 50, 50, 40), M.superformula(6, 2, 4, 4, 50, 50, 40), M.phyllotaxis(200, 50, 50, 40), M.spirograph(21, 8, 7, 50, 50, 40), M.fermat_spiral(5, 50, 50, 40), M.log_spiral(3, .2, 50, 50, 40)):
            for p in pts: self.assertLessEqual(math.dist(p, (50, 50)), 40.01)

    def test_seeds_change_the_picture(self):
        self.assertNotEqual(M.harmonograph("ada", BOX), M.harmonograph("grace", BOX)); self.assertEqual(M.random_walk(9, "a"), M.random_walk(9, "a"))

    def test_circles_carry_their_values(self):
        c = M.pack(V, BOX); self.assertAlmostEqual((c[0][2] / c[2][2]) ** 2, 9 / 4, places=5)
        for i, a in enumerate(c):
            for b in c[:i]: self.assertGreater(math.dist(a[:2], b[:2]), a[2] + b[2] - 1e-6)

    def test_cells_carry_their_values(self):
        areas = [abs(M._area(c)[0]) for c in M.voronoi(V, BOX)]; self.assertAlmostEqual(sum(areas), 320 * 260, places=3)
        for a, v in zip(areas, V): self.assertAlmostEqual(a / sum(areas), v / sum(V), delta=.02)

    def test_contour_of_a_circle(self):
        (pts, closed), = M.contour(lambda x, y: 50 - math.hypot(x - 100, y - 100), (0, 0, 200, 200), [0], 60, 60)[0]; self.assertTrue(closed)
        for p in pts: self.assertAlmostEqual(math.dist(p, (100, 100)), 50, delta=.3)

    def test_epicycles_return_to_the_outline(self):
        centre, arms = M.epicycles(RING, 8); self.assertAlmostEqual(arms[0][1], 1, places=2)
        for p in M.epicycle_path(centre, arms, 40): self.assertAlmostEqual(math.hypot(*p), 1, delta=.03)

    def test_automaton(self): self.assertEqual(M.automaton(30, 7, 3), [[0, 0, 0, 1, 0, 0, 0], [0, 0, 1, 1, 1, 0, 0], [0, 1, 1, 0, 0, 1, 0]])

    def test_bad_input_is_named(self):
        with self.assertRaises(ValueError): M.hyperbolic(4, 4)
        with self.assertRaises(ValueError): sheet(lambda s: M.draw_knot(s, BOX, 2, 4))


class Sculpting(unittest.TestCase):
    def test_distances(self):
        self.assertAlmostEqual(M.circle(.5)(1, 0), .5); self.assertAlmostEqual(M.box(1, 1)(0, 0), -.5); self.assertAlmostEqual(M.segment(0, 0, 1, 0, .2)(.5, .3), .2)
        sq = M.polygon([(-1, -1), (1, -1), (1, 1), (-1, 1)]); self.assertAlmostEqual(sq(0, 0), -1); self.assertAlmostEqual(sq(2, 0), 1)

    def test_combining(self):
        a, b = M.circle(.5), M.circle(.5, .6); self.assertLess((a | b)(.6, 0), 0); self.assertGreater((a - b)(.4, 0), 0); self.assertLess((a & b)(.3, 0), 0); self.assertLess(a.blend(b, .3)(.3, .42), (a | b)(.3, .42))
        self.assertAlmostEqual(M.circle(.1, .5).turn(90)(0, .5), -.1); self.assertAlmostEqual(M.circle(.1, .5).mirror()(-.5, 0), -.1); self.assertAlmostEqual(M.circle(.1, 0, .5).radial(4)(.5, 0), -.1)

    def test_ascii_of_a_plain_function(self):
        rows = M.ascii_field(lambda x, y: (1, 0) if x < 5 else None, 10, 3); self.assertEqual(M.ascii_text(rows), "@@@@@\n@@@@@\n@@@@@")
        self.assertEqual([len(r) for r in rows], [10] * 3)


if __name__ == "__main__": unittest.main()
