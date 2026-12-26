# One identity for all READMEs of a person

Someone who opens three repos of the same person should feel the same hand. Offer this when the user has several repos, or asks for a style of their own. Make it once, then use it everywhere.

## What stays the same, what changes

| Always the same | Changes per repo |
|---|---|
| Theme: seed, accent, font pair | The subject of the picture, taken from what the project does |
| One signature form: a line, a curve, a texture or a frame that belongs to the person | What the form does here: it bends into the project's data, route or shape |
| Hero layout: size, where the name sits, where the picture sits | Title and one sentence |
| Style of charts, diagrams and screenshot frames | Their content |
| Order and tone of the text | The facts |

The same banner with another title is a template, not an identity. Test: hide the titles. The family is visible, and each repo can still be told apart.

A project with its own brand or interface keeps its colours in its screens. The frame around them is the person's.

## Make it

1. Look at all their public repos, profile and site together. Find what connects them. Ask once about taste.
2. Draw three directions, each as the profile hero and two project heroes side by side, light and dark. Judge them as families. Show them and let the person choose. With "just do it", choose and say why.
3. The signature must work in one colour, at 440 px wide, and with any project of theirs. Try it on the most different one.

## A style that works, in parts

- **One night for both themes.** A picture with its own dark card looks the same on light and dark pages. Then two files are enough: desktop and phone. Test the text against the card with `on=`.
- **Screenshots** sit inside the same card with one line under them. Embed JPEGs around 1400 px wide, quality 78, so each stays under 300 KB.
- **Diagrams and charts** take the theme from the sheet. For a card of your own, set `s.t` to a copy of the theme with your `bg`, `panel` and `line` before you call `parts.flow` or a chart.
- **Several languages.** Pictures hold words, so each README language needs its own set: English in `art/`, Turkish in `art/tr/`. Keep the texts in one table in `readme_art.py` and loop over it.
- **Growth.** Draw the subject for t from 0 to 1 in four or five frames and let it build itself once.

## Keep it

Save `tools/readme_style.py` in the `username/username` repo:

```python
"""The look of all my READMEs."""
from readmath import themes
T = themes("#...", accent="#...", fonts="...")
def signature(s, box, values=None): ...        # the form, fed by numbers of the project
def hero(s, title, line, subject): ...         # the shared layout, subject(s, box) draws the project
def frame(s, box, ...): ...                    # around screenshots
```

Each project gets a copy next to its own `tools/readme_art.py`, so it can redraw alone.

Before you draw for any repo, look for this file in the user's profile repo and use it. Do not invent a second style. If it does not fit a project, extend the file and tell the user.
