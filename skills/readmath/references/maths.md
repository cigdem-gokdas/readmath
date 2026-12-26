# Drawing with formulas

`from readmath import maths as M, subjects as S`

`s` is a `Sheet`, `box` is `(x, y, w, h)`. Every `draw_*` function takes theme colours from the sheet, so one call works on light and dark.
Most take `animate=True`: the picture builds itself once and stops on the finished drawing. Without animation, or with reduced motion, the finished drawing is there from the start.

## Rules for using them

1. Pick a motif because it can carry a number you have. A motif without data is decoration: use at most one per README.
2. Say what the picture encodes, in the picture or in the line under it ("one seed per day, size = commits").
3. Never invent values. If the data is missing, use a seeded motif and call it decoration.
4. Label with the returned anchors: `for name, (x, y, side) in zip(names, anchors): s.text(name, x, y, 13, anchor=side)`. Leave about 40 px around the box for them.
5. Seeds accept text. A username as the seed gives each person their own picture, and the same one every time.

## Motifs that carry data

| Motif | Formula | Good for | Call |
|---|---|---|---|
| Rose | r = v cos(pi a / 2h)^0.6 per petal | 4 to 9 skill groups, petal length = value | `draw_rose(s, box, values, accent=0)` |
| Seeds | angle i x 137.5 deg, r = sqrt(i / n) | commits or days, 60 to 600 of them, oldest in the centre | `draw_seeds(s, box, values, groups=None, colors=None)` |
| Spiral | r grows by one pitch per period | a long series with a season: weeks per year, hours per day | `draw_spiral(s, box, values, period=52)` |
| Shell | r = e^(g a) | 12 to 40 periods of growth, newest chamber is largest; colour = value | `draw_shell(s, box, values)` |
| Plant | binary tree of Bezier limbs | up to 16 projects or languages, flower size = value | `draw_plant(s, box, values, accent=None, seed=4)` |
| Bubbles | area = value, greedy tangent packing | languages by share, 3 to 20 items | `draw_pack(s, box, values, labels, notes, accent=0)` |
| Cells | power diagram, area = value | the same as bubbles, but fills the box | `draw_voronoi(s, box, values, labels, notes, accent=0, seed=3)` |
| Terrain | sum of Gaussians + noise, marching squares | up to 6 projects as summits, height = stars (square-root scale) | `draw_terrain(s, box, [(x, y, height)], seed=0)` with x, y in 0..1 |
| Ridges | one line per row, hidden behind the next | weekdays, repositories or years over time | `draw_ridges(s, box, rows, height=4.5, accent=None)` |
| Landscape | bilinear surface in perspective | any table of numbers over two axes, `rows[i][j]` | `draw_landscape(s, box, rows, height=.6, yaw=.42, pitch=.7)` |
| Graph | push k^2/d, pull d^2/k | modules and imports, up to 15 nodes | `draw_graph(s, box, nodes, links, values=None, accent=0, seed=2)` |
| Space-filling curve | L-system | progress: `share` of the line is strong | `draw_curve(s, box, "hilbert", 4, share=.64)`; also dragon, gosper |
| Truchet | quarter circles, one bit per tile | a year of days: above the median turns the tile | `draw_truchet(s, box, cols, rows, values)` |
| Hyperbolic tiles | {p, q} by circle inversion | many items where the first few matter most | `draw_hyperbolic(s, box, 7, 3, values)` |
| Automaton | bit (4l + 2c + r) of the rule | a project name as the first row | `draw_automaton(s, box, 110, rows=30, start="name")` |
| Waves | sum of cos(2 pi d / L) | 2 or 3 sources: projects that meet | `draw_waves(s, box, [(x, y, weight)], wavelength=46)` |
| Epicycles | Fourier series of an outline | signal, audio, maths projects; any logo outline | `draw_epicycles(s, box, points, circles=40)` |

Honesty notes. Rose petals start at 28% length so small values stay visible (`smallest=0` for true lengths). Terrain uses a square-root scale. Very small cells or bubbles stay unlabelled: use their anchor or list them under the picture.

## Motifs for character

| Motif | Formula | Suits | Call |
|---|---|---|---|
| Maurer rose | r = sin(k a), joined every d degrees | geometry, graphics | `draw_rose(s, box, k=6, step=71)` |
| Superformula | r = (abs(cos(m a/4))^n2 + abs(sin(m a/4))^n3)^(-1/n1) | nature, design; m can be a count | `draw_superformula(s, box, m=6)` |
| Lissajous | x = sin(a t + p), y = sin(b t) | audio, signals; a and b can be real counts | `draw_lissajous(s, box, a=3, b=4)` |
| Harmonograph | decaying pendulums | a personal mark from a username | `draw_harmonograph(s, box, seed="name")` |
| Spirograph | circle r rolling in circle R | cycles, tooling | `draw_spirograph(s, box, R=21, r=8)` |
| Butterfly | r = e^sin a - 2 cos 4a + sin((2a - pi)/24)^5 | light, playful pages | `draw_butterfly(s, box)` |
| Flow | angle = noise(x, y) | fluids, data flow, calm banners | `draw_flow(s, box, seed="name")` |
| Attractor | x' = sin(a y) + c cos(a x) ... | chaos, simulation, physics | `draw_attractor(s, box, "clifford")`; also veil, wing, dejong, shell, smoke |
| Lorenz | dx = 10(y - x) ... | forecasting, dynamics | `draw_lorenz(s, box)` |
| Koch | copies scaled by 1/sqrt(3), turned 30 deg | recursion | `draw_koch(s, box)` |
| Branches | bracketed L-system | grammars, parsers | `draw_curve(s, box, "bush", 3)` or `"plant", 5` |
| Knot | tube around (2 + cos q a) | links, types, topology | `draw_knot(s, box, 2, 3)` |
| Surface | any f(u, v) = (x, y, z) | 3D, engines, optimisation | `draw_surface(s, box, M.torus)`; `M.mobius, 60, 8, solid=False` |

## Geometry only

These return points and draw nothing. Use them with `s.path(...)`, `readmath.svg.smooth(...)` or `M.dots(s, [(x, y, r, colour)])`:
`parametric polar rose maurer petal superformula lissajous harmonograph spirograph phyllotaxis fermat_spiral log_spiral butterfly contour noise flow attractor lorenz lsystem tree pack voronoi truchet view3d surface tube torus_knot epicycles epicycle_path hyperbolic random_walk force_layout automaton`, plus `fit(points, box)`, `simplify(points, tol)` and `tone(s, 0..1)` for a smooth colour scale.

## Sculpting a subject with SDFs

A signed distance function gives the distance from a point to the edge of a shape, negative inside. Join a few and you have a subject. Describe it once, then print it five ways:

| Print | Looks like | Call |
|---|---|---|
| `draw_ascii` | coloured characters, chosen by how their real ink fills the cell | `(s, scene, box, cols=72)` |
| `draw_halftone` | newspaper dots | `(s, scene, box, cell=6, angle=30)` |
| `draw_hatch` | engraving, one stroke direction per colour | `(s, scene, box, gap=5, angle=-35)` |
| `draw_stipple` | pen points | `(s, scene, box, dot=1.5)` |
| `draw_relief` | clean line drawing with contour rings | `(s, scene, box, rings=6)` |

`draw_morph(s, make, box, frames=7, cols=56)` plays `make(t)` for t = 0..1 in characters and stops on `make(1)`.
`ascii_text(ascii_field(f, cols, rows))` gives plain text for a code block. `ascii_field` takes any `f(x, y) -> (shade, colour index) or None`, not only scenes.

Space runs from -1 to 1 on both axes, **y points up**, and the origin is the centre. A wide box shows more of the scene at the sides.

- Shapes: `circle(r, x, y)`, `ellipse(rx, ry, x, y)`, `box(w, h, x, y, r)`, `segment(ax, ay, bx, by, w, w2)`, `polygon(points, r)`, `bezier(p0, p1, p2, w, w2)`, `leaf(length, width)`, `half(degrees, offset)`, `land(height_function)`
- Join: `a | b`, `a - b`, `a & b`, `a.blend(b, k)` for a soft joint
- Place: `.move(dx, dy)`, `.turn(degrees)`, `.scale(k)`, `.mirror()` (draw the right half), `.radial(n)` (repeat around the origin)
- Change: `.grow(r)`, `.shell(w)`

### Worked example: a mug

```python
def mug():
    s = M.Scene()                                                         # back to front
    s.put(M.ellipse(.24, .26, .5, -.1).shell(.1), 0, .05)                 # handle, behind the body
    s.put(M.box(.95, 1.0, 0, -.15, .12), 0, .35)                          # body: soft light reaches .35 in
    s.put(M.ellipse(.47, .1, 0, .34), 3, shade=1)                         # rim: flat, quiet colour
    s.put(M.ellipse(.39, .06, 0, .335), 1, shade=1, gap=.015)             # coffee: flat, accent
    s.put(M.leaf(.42, .24, 0, -.42), 1, .1)                               # a leaf as the logo
    return s

M.draw_halftone(s, mug(), (20, 20, 360, 360))
M.draw_ascii(s, mug(), (420, 20, 360, 360), cols=64)
```

`put(shape, colour, depth=.3, shade=None, gap=None)`:
- colour: 0 body, 1 accent, 2 strongest, 3 quiet, 4 second accent, 5 grey. Pass your own list as `colors=` to any print.
- no `shade`: the part is lit from the top left as a soft relief.
- `shade` as a number: a flat part. Halftone, hatch, stipple and relief draw it as a clean shape, so eyes and screens stay sharp.
- `shade` as a function of (x, y): your own light, for rock, snow or patterns. It is turned round for light pages.

What makes a subject readable: a silhouette you can name when filled black, 6 to 15 parts, one accent, eyes or a window as flat parts, and no part thinner than 3% of the view. For characters, keep each one at least 5 px wide: 72 columns need 360 px. Below 250 px use `draw_relief`.

`subjects.py` has eight to copy from: cat, rocket, guitar, mountain, chip, flower, coffee, robot. Each takes `t`, so each can be a morph. Draw the person's own subject instead of reusing one of these when you can.

## Cost

Every motif is under 100 KB at 360 x 310 px and most take well under a second. Size grows with area: for a wide banner raise `cell`, `gap` or lower `cols`.
