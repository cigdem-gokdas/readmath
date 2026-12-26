# Charts and parts

Two modules of ready pieces. Every piece takes `(sheet, box, data, ...)`, where `box = (x, y, w, h)`, reads the colours from the sheet's theme, and changes its layout when `sheet.mobile` is true. Most return the y where they end.

```python
from readmath import themes, render, charts, parts

data = {"ripgrep": 82, "git grep": 273, "grep -r": 671}
draw = lambda s: charts.bars(s, (0, 0, s.w, s.h), data, "ms", "Searching the kernel", "M2 Air, 50 runs", highlight="ripgrep")
tag = render(draw, "speed", themes("#0f766e"), (880, 190), label="ripgrep 82 ms, git grep 273 ms, grep -r 671 ms", mobile=(440, 190))
```

`ValueError` means the data or the box is wrong. The message says what to change. Fix the cause: do not cut labels or drop rows to make the error go away.

## The sheet itself

`s.w`, `s.h`, `s.mobile`. Colours by theme name (`bg panel line ink dim main pop glow on`, `ramp0`…, `hue0`…) or hex. Fonts: `display body bold mono`. Extra attributes go in as keywords (`opacity=.5`, `class_="a"`).

| Call | Does |
|---|---|
| `s.path(points or "M…", fill, stroke, width, close)`, `s.line(x1, y1, x2, y2, stroke, width)` | shapes and curves |
| `s.circle(x, y, r, fill, stroke, width)`, `s.rect(x, y, w, h, fill, r, stroke, width)` | basic forms |
| `s.text(t, x, y, size, fill, font, anchor, limit=w, on=colour)` | one line, baseline at y, shrinks to `limit`, returns its width. `on` names the colour under it when that is a shape of yours |
| `s.para(t, x, y, limit, size, fill)` | wrapped text, returns the next free y |
| `s.width(t, size, font)` | measure before you place |
| `with s.group(transform="…"):` | groups |
| `s.group(**s.rise(i))`, `s.path(p, stroke="main", **s.trace(seconds))` | an entrance, a line that draws itself |
| `s.add(raw_svg)`, `s.style(css)`, `s.uid()` | gradients, clips, own motion |

`problems()` compares text with text and with the sheet's edge. It does not see a line or shape running through a word: look at the PNG for that.

## Picture or text?

Use Markdown, not a picture, for anything people copy, search or translate: commands, config keys, API tables, versions, links, contributor steps. Pictures cannot be searched or copied, and a screen reader only gets the label.

Use a picture when the shape is the message: a difference in size, a change over time, a path through a system.

- Three numbers or fewer: write a sentence.
- More than 14 rows, or more than 6 columns: Markdown table.
- After `session`, repeat the commands in a code block. After `matrix` or a benchmark, add the exact numbers as a Markdown table, in `<details>` if long.
- Put the main numbers in `label`. That is the alt text.

## Charts

| You want to show | Use | Limits |
|---|---|---|
| amounts, compared | `bars(s, box, data, unit, title, source, highlight, sort=True, fmt)` | 14 rows |
| amounts in a fixed order (months, versions) | `columns(s, box, data, unit, title, source, highlight, fmt)` | 31 |
| change over time | `lines(s, box, series, x, unit, title, source, highlight, area, zero, fmt, trace)` | 4 series, 7 with a highlight |
| values close together, or before and after | `dots(s, box, data, names, unit, title, source, highlight, sort=True, fmt, zero=True)` | 14 rows |
| two moments, and who overtook whom | `slope(s, box, [(label, before, after)], names, unit, title, source, highlight, fmt)` | 8 |
| parts of a whole | `share(s, box, data, title, source, other, fmt)` | 6 parts; `other="Other"` folds the rest |
| a few scores on one scale, when the look matters | `radial(s, box, data, full, unit, title, source, highlight, sort, fmt)` | 6 rings |
| activity per day | `calendar(s, box, {"2025-03-05": 4}, title, source, months, weekdays, fmt)` | 371 days |
| dated events | `timeline(s, box, [(date, label, note)], title, source, highlight, fmt, vertical)` | 14 |
| two measures, many things | `scatter(s, box, [(x, y, label)], xname, yname, title, source, highlight, logx, logy, fmt)` | 400 points, 20 labels |
| how values are distributed | `histogram(s, box, values, unit, title, source, bins, median, fmt)` | 8 values or more |
| what supports what | `matrix(s, box, cols, [(label, cells)], title, source, highlight)` | 6 columns (4 on phones), 16 rows |
| a trend inside a sentence or card | `spark(s, box, values, color, zero, end)` | no gaps |

Rules the charts follow:

- `bars`, `columns`, `dots` and areas start at zero. `slope`, `spark`, `dots(zero=False)` and lines with values far from zero do not, so do not use them to make a small difference look large.
- `highlight` gives one item the main colour and makes the rest quiet. Use it when there is one message, and leave it out when there is none.
- `source` says where numbers come from: machine, date, number of runs. A benchmark without it is not worth showing. Never invent numbers. If you simulate, say so in `source`.
- `calendar` is for a project's own daily data (rain, runs, incidents). Never draw GitHub contributions: the profile page shows them already.
- Missing calendar days count as zero. If days were not recorded, start later. In `lines`, `None` leaves a gap.
- The charts add no English words. Give translated `months`, `weekdays`, `median`, `other`, and `fmt=lambda v: f"%{v:.0f}"` for the Turkish percent sign.
- `matrix` cells: `True`, `False`, `"half"` (open ring) or short text. Explain the ring in `source`.
- Charts paint small page-coloured patches behind labels. Place them on the page, not on a `panel`.

## Parts

| Piece | Call | Notes |
|---|---|---|
| terminal with output | `session(s, box, text, title, typed=True, prompt="$")` | `$ ` lines type themselves in; 24 lines; real output only |
| terminal frame | `window(s, box, title)` | returns the box inside |
| screenshot in a frame | `frame(s, box, png, kind, title, limit_kb=200)` | `browser`, `phone`, `desktop`, `plain`; returns the screen's box; `h=None` follows the PNG |
| label and value list | `facts(s, box, items, title, highlight)` | 12 rows |
| tools by purpose | `stack(s, box, groups, title)` | text, no logos |
| project | `card(s, box, title, text, draw, tag, art=.62)` | `draw(sheet, box)` fills the top part |
| places for cards | `grid(s, box, count, cols=2, gap=32, row_h)` | returns boxes; one column on phones |
| architecture | `flow(s, box, nodes, edges, title, source, down)` | 14 nodes |
| what stands on what | `layers(s, box, rows, title, highlight)` | 2 to 7, top first |
| a real sequence | `steps(s, box, [(name, text)], title)` | 2 to 8 |
| folders | `tree(s, box, text, highlight)` | two spaces per level, notes after `  # `, 30 lines |
| link as a button | `button(s, label, kind)` | sheet size from `button_size(label, theme)`; `picture(..., link=url)` |
| thin rule | `divider(s, box, kind, color)` | `wave`, `beats`, `primes`, `ruler` |
| palette | `swatches(s, box, {"Name": "#hex"})` | 12 |

`height(piece, width, themes, mobile=False)` returns the height that `facts`, `stack`, `steps`, `layers`, `tree` and `timeline(vertical=True)` need, so the sheet has no empty space. Charts mostly fill the height you give them.

### flow

```python
nodes = {"u": ("Visitor", "", "person"), "api": ("API", "FastAPI", "main"), "db": ("Postgres", "", "store"), "mail": ("Mail", "", "outside")}
edges = [("u", "api", "HTTPS"), ("api", "db", "SQL"), ("api", "mail")]
```

Kinds: `step` (default), `main` (filled, use it once), `store`, `person`, `outside` (dashed, not yours). The layout finds the layers, orders them to avoid crossings and routes long edges around nodes. Edges that go back are dashed. It runs left to right, and downwards on phones: allow about 110px per layer there. If it does not fit, group details into one node. A diagram with 6 nodes is read, one with 14 is skipped.

### frame

The picture is stored inside all four SVG files, so keep it small: 1400px wide is enough. Pictures over `limit_kb` are refused. If you have light and dark screenshots, choose with `s.t.mode`. For a large or animated picture use a plain Markdown image.

## Architecture: things instead of boxes

```python
from readmath.things import architecture
draw = architecture({"app": ("phone", "App", "React Native", 0, 0), "api": ("cloud", "Worker", "Cloudflare", 1, 0), "db": ("data", "Data", "Firestore", 1, 1)},
                    [("app", "api"), ("api", "db")])
render(draw, "architecture", themes, (860, 330), label="...", mobile=(440, 280))
```

Each part is `(thing, name, note, column, row)`. Things: phone, browser, laptop, cloud, spark, data, photo, shield, gauge, card, chat, ear, sound, face, statue, scissors, brush, bones, cube, ruler, book, rules, gear, coin, medal, house, flower. `thing(s, kind, x, y, k)` draws one alone, for example beside a group of the tech stack. Give a sheet about 165 px of height per row. On phones columns become rows: about 135 px per column. Look at the picture: an arrow must not cross a thing or a word.
