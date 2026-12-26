"""Things sculpted from formulas. Each function returns a Scene, to print with draw_ascii, draw_halftone, draw_hatch, draw_stipple or draw_relief.

They are examples to copy from: a new subject is 6 to 15 shapes. t = 0..1 is a story for draw_morph, and t = 1 is the finished picture.
Colour indices follow maths.INKS: 0 body, 1 accent, 2 strongest, 3 quiet, 4 second accent, 5 grey.
"""
import math
from .maths import SDF, Scene, bezier, box, circle, clamp, ellipse, half, land, leaf, noise, polygon, segment


def cat(t=1):
    """A sitting cat, tail around its feet. t raises the tail and opens the eyes."""
    s = Scene((-1, -1, 1, 1))
    s.put(bezier((.34, -.8), (1.02, -.86), (.8 - .1 * (1 - t), -.62 + .72 * t), .17, .11), 0, .09)
    s.put(ellipse(.43, .5, 0, -.42).blend(ellipse(.27, .36, 0, -.05), .2) & half(-90, .9), 0, .4)
    s.put(ellipse(.13, .27, .3, -.68).mirror(), 0, .16)
    s.put(segment(.11, -.38, .12, -.84, .13, .17).mirror(), 0, .1)
    head = ellipse(.43, .35, 0, .38).blend(polygon([(.12, .62), (.4, .5), (.37, .93)], .015).mirror(), .07)
    s.put(head, 0, .34)
    s.put(polygon([(.23, .68), (.33, .63), (.33, .81)], .01).mirror(), 1, shade=.6, gap=0)
    s.put(ellipse(.085, max(.012, .095 * clamp(t * 1.6)), .17, .4).mirror(), 1, shade=1, gap=.025)
    s.put(ellipse(.022, max(.01, .075 * clamp(t * 1.6)), .17, .4).mirror(), 2, shade=0, gap=0)
    s.put(polygon([(-.045, .27), (.045, .27), (0, .225)], .012), 1, shade=1)
    for a in (.3, .235, .17): s.put(segment(.2, .245 + (a - .235) * .4, .66, a, .026, .016).mirror(), 5, shade=.8, gap=.012)
    return s


def rocket(t=1):
    """A rocket. t is the climb: it rises, and the flame grows."""
    s = Scene((-1, -1, 1, 1)); up = -.5 * (1 - t); m = lambda f: f.turn(-24).move(.08 * t, .12 + up)
    for i, (a, b) in enumerate([(-.78, .72), (.74, -.12), (-.6, -.32), (.52, .84), (-.2, .9), (.86, .42), (-.9, .2), (.8, -.7)]):
        s.put((box(.012, .11) | box(.11, .012)).move(a, b) if i % 3 == 0 else circle(.016, a, b), 1 if i % 3 == 0 else 5, shade=.9, gap=0)
    for x, y, r in ((-.5, -.92, .22), (-.24, -.98, .2), (-.76, -1.0, .2), (.02, -1.04, .17)): s.put(circle(r, x, y), 3, .2)
    f = .25 + .3 * t
    s.put(m(leaf(f * 1.25, .27).turn(180).move(0, -.42)), 1, shade=1); s.put(m(leaf(f * .72, .13).turn(180).move(0, -.42)), 4, shade=1, gap=.02)
    s.put(m(polygon([(.17, -.1), (.42, -.42), (.4, -.6), (.16, -.4)], .02).mirror()), 1, .12)
    s.put(m(box(.24, .1, 0, -.42, .03)), 5, .06)
    s.put(m((circle(.86, .62) & circle(.86, -.62)) & half(-90, .4)), 0, .24)
    s.put(m((circle(.86, .62) & circle(.86, -.62)) & half(-90, -.33)), 1, .2)
    s.put(m(circle(.115, 0, .1)), 5, .05); s.put(m(circle(.075, 0, .1)), 2, .1, gap=.012)
    s.put(m(segment(0, -.17, 0, -.44, .035)), 1, shade=1)
    return s


def guitar(t=1):
    """An acoustic guitar. t swings it into place."""
    s = Scene((-1, -1, 1, 1)); m = lambda f: f.turn(-38 - 50 * (1 - t)).move(-.2, -.22)
    s.put(m(ellipse(.42, .36, 0, -.3).blend(ellipse(.32, .28, 0, .19), .2)), 0, .13)
    s.put(m(circle(.17, 0, .1)), 1, shade=1, gap=.02); s.put(m(circle(.125, 0, .1)), 2, shade=0, gap=0)
    s.put(m(box(.3, .06, 0, -.36, .02)), 1, .05)
    s.put(m(box(.13, 1.0, 0, .66, .01)), 3, shade=1)
    for i in range(8): y = 1.1 * 2 ** (-i / 7) - .02 + .04; s.put(m(box(.125, .022, 0, y)), 1, shade=1, gap=0)
    s.put(m(polygon([(-.06, 1.15), (.06, 1.15), (.1, 1.42), (-.1, 1.42)], .015)), 0, .09)
    for y in (1.2, 1.285, 1.37): s.put(m(circle(.028, .155, y).mirror()), 1, shade=1, gap=.012)
    return s


def mountain(t=1):
    """Two ranges, snow, a lake and a moon. t is moonrise."""
    s = Scene((-1, -.72, 1, .82), gap=.02); N = noise(7); ridge = lambda x, k, q: (N(x * 2.1 + k, k) - .5) * .5 * q + (N(x * 6 + k, 3) - .5) * .16 * q + (N(x * 15, k) - .5) * .05
    for i in range(26):
        a, b = -1.9 + 3.8 * N(i * 3.7, 1.5), .15 + .7 * N(i * 5.3, 8.5); s.put(circle(.011 + .006 * (i % 3), a, b), 5, shade=.7, gap=0)
    s.put(circle(.2, .5, -.25 + .72 * t), 1, .5, gap=.05); s.put(circle(.035, .44, -.19 + .72 * t) | circle(.05, .56, -.31 + .72 * t) | circle(.022, .57, -.17 + .72 * t), 1, shade=.35, gap=0)
    far = land(lambda x: .02 + .26 * math.exp(-((x - .95) / .5) ** 2) + .3 * math.exp(-((x + 1.25) / .45) ** 2) + ridge(x, 11, .5)); s.put(far, 3, .5, shade=lambda x, y: clamp(.7 + .5 * y))
    near = land(lambda x: .56 - 1.02 * abs(x + .22) ** .92 + ridge(x, 4, .42 * clamp(abs(x + .22) * 5)))
    face = lambda x, y: clamp((.86 if x + .22 < .34 * math.sin(9 * y) * (.56 - y) * .5 + .08 * (.56 - y) else .34) + (N(x * 9 + y * 5, y * 4) - .5) * .5)
    snow = near & SDF(lambda x, y: .2 - y + .1 * math.sin(17 * x) + .14 * (N(x * 14, 2) - .5))
    s.put(near, 0, shade=face).put(snow, 2, shade=lambda x, y: 1 if face(x, y) > .55 else .6, gap=.012)
    s.put(half(90, -.42), 3, shade=0., gap=0)
    for i in range(6):
        y = -.465 - .047 * i
        for j in range(5): a = -1.95 + .95 * j + .7 * N(i * 2.3, j * 3.1); s.put(segment(a, y, a + .2 + .4 * N(j * 1.7, i * 4.1), y, .013), 3, shade=.8, gap=0)
        q = (.2 - .02 * i + .05 * (i % 2)) * t; s.put(segment(.5 - q, y, .5 + q, y, .022), 1, shade=1, gap=.03)
    return s


def chip(t=1):
    """A processor. t lights the tracks from the core outward."""
    s = Scene((-1, -1, 1, 1), gap=.028)
    for i in range(5):
        o = -.36 + .18 * i; e = o * 1.62; L = lambda q: clamp(t * 2 - q)
        for a in range(4):
            q = 90 * a; s.put((segment(o, .5, o, .68, .034) | segment(o, .68, e, .8, .034) | segment(e, .8, e, .9, .034)).turn(q), 3, shade=.3 + .6 * L(.2)); s.put(circle(.05, e, .92).turn(q), 1 if L(.8) > .15 else 3, shade=.4 + .6 * L(.8), gap=0)
            s.put(box(.085, .1, o, .54, .015).turn(q), 5, shade=.8)
    s.put(box(1.02, 1.02, 0, 0, .07), 0, .1, shade=lambda x, y: .25 if max(abs(x), abs(y)) < .44 else .85)
    s.put(box(.56, .56, 0, 0, .05), 0, .2); s.put(box(.36, .36, 0, 0, .02), 1, shade=lambda x, y: .95 if math.sin(x * 52) * math.sin(y * 52) > -.12 else .3)
    s.put(circle(.035, -.4, .4), 1, shade=1)
    return s


def flower(t=1):
    """A daisy on a stem. t opens the petals."""
    s = Scene((-1, -1, 1, 1)); L, w = .16 + .36 * t, .1 + .2 * t; c = (.06, .36)
    s.put(bezier((-.06, -1.05), (-.16, -.3), c, .075, .05), 3, .05)
    s.put(leaf(.62, .25).turn(-56).move(-.1, -.72), 3, .1); s.put(leaf(.52, .22).turn(58).move(-.1, -.5), 3, .1)
    s.put(leaf(L * .94, w).move(0, .1).radial(9).turn(20).move(*c), 0, .09); s.put(leaf(L, w * .96).move(0, .1).radial(9).move(*c), 0, .1)
    s.put(circle(.17, *c), 1, .17)
    return s


def coffee(t=1):
    """A cup with steam. t lets the steam rise."""
    s = Scene((-1, -1, 1, 1))
    for i, x in enumerate((-.34, -.08, .18)): h = .16 + (.46 + .1 * (i % 2)) * t; s.put(bezier((x, .2), (x + .24, .2 + h * .45), (x, .2 + h * .6), .05, .06) | bezier((x, .2 + h * .6), (x - .16, .2 + h * .85), (x + .03, .2 + h), .06, .02), 5, shade=.75)
    s.put(ellipse(.86, .1, -.08, -.8), 3, .1); s.put(ellipse(.24, .23, .56, -.24).shell(.1), 0, .05)
    s.put(ellipse(.56, .8, -.08, .03) & half(90, .02) & half(-90, .74), 0, .34)
    s.put(ellipse(.59, .11, -.08, .03), 0, shade=1); s.put(ellipse(.51, .07, -.08, .025), 1, shade=.55, gap=.012)
    heart = (circle(.085, .06, 0).mirror() | polygon([(-.135, -.035), (.135, -.035), (0, -.2)], .008)).move(-.08, -.3); s.put(heart, 1, shade=1)
    return s


def robot(t=1):
    """A small robot. t raises its arm to wave and switches its eyes on."""
    s = Scene((-1, -1, 1, 1)); a = math.radians(-60 + 125 * t); hx, hy = .46 + .4 * math.cos(a), -.2 + .4 * math.sin(a)
    s.put(segment(0, .7, 0, .86, .035), 5, shade=.8); s.put(circle(.065, 0, .9), 1, .1)
    s.put(segment(-.46, -.2, -.66, -.52, .11), 3, .06); s.put(circle(.09, -.68, -.58), 0, .1); s.put(segment(.46, -.2, hx, hy, .11), 3, .06); s.put(circle(.09, hx, hy), 0, .1)
    s.put(box(.17, .26, .2, -.82, .04).mirror(), 3, .09); s.put(box(.28, .1, .22, -.95, .045).mirror(), 0, .06)
    s.put(box(.8, .68, 0, -.38, .13), 0, .16); s.put(box(.42, .27, 0, -.36, .04), 5, shade=.25)
    for i in range(4): s.put(box(.055, .05 + .13 * (.3 + .7 * abs(math.sin(2.1 * i + 1))) * t, -.135 + .09 * i, -.45 + .025 + .065 * (.3 + .7 * abs(math.sin(2.1 * i + 1))) * t), 1, shade=1, gap=.01)
    s.put(box(.1, .22, .55, .36, .04).mirror(), 3, .06); s.put(box(1.0, .64, 0, .36, .19), 0, .2); s.put(box(.78, .4, 0, .36, .12), 5, shade=.12, gap=.02)
    s.put(ellipse(.08, max(.015, .1 * t), .19, .39).mirror(), 1, shade=1, gap=.02); s.put(bezier((-.09, .24), (0, .19), (.09, .24), .028), 1, shade=1, gap=.01)
    return s


ALL = {f.__name__: f for f in (cat, rocket, guitar, mountain, chip, flower, coffee, robot)}
