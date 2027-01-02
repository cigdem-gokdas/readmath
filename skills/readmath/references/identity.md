# One identity for all READMEs of a person

Someone who opens three repos of the same person should feel the same hand. Offer this when the user has several repos, or asks for a style of their own. Make it once, then use it everywhere.

## What stays the same, what changes

| Always the same | Changes per repo |
|---|---|
| Theme: seed, accent, font pair | The subject of the picture, taken from what the project does |
| One signature form: a line, a curve, a texture or a way of printing that belongs to the person | What the form does here: it bends into the project's data, route or shape |
| Hero layout: size, where the name sits, where the picture sits | Title and one sentence |
| Style of charts and architecture drawings | Their content |
| Order and tone of the text | The facts |

The same banner with another title is a template, not an identity. Test: hide the titles. The family is visible, and each repo can still be told apart.

A project with its own brand or interface keeps its colours in its screens.

## Make it

1. Look at all their public repos, profile and site together. Find what connects them. Ask once about taste.
2. Draw three directions, each as the profile hero and two project heroes side by side, light and dark. Judge them as families. Show them and let the person choose. With "just do it", choose and say why.
3. The signature must work in one colour, at 440 px wide, and with any project of theirs. Try it on the most different one.

## A style that works, in parts

- **No frame, no background box.** Pictures stand on the page itself: a transparent sheet, a light and a dark version from `render`, text in the page's own black or white. A card, panel or coloured night around everything looks like an advert, and people tire of it. Only draw one when the person asks for it.
- **A colour with a meaning stays with its meaning.** If someone wants a colour for one thing, such as the flower they are named after, use it there and nowhere else.
- **Two tones for every drawn thing**, a base and a lighter one, so it reads on white and on dark without an outline. Which colours is the person's choice.
- **Screenshots** go in as plain `<img>` tags, without a frame. One line of ordinary text says what they show. JPEGs around 1400 px wide, quality 78, stay under 300 KB.
- **The architecture is a drawing**: `things.architecture` puts small objects (phone, cloud, database) where a flow chart has boxes. See `charts-and-parts.md`.
- **Several languages.** Pictures hold words, so each README language needs its own set: English in `art/`, Turkish in `art/tr/`. Keep the texts in one table in `readme_art.py` and loop over it.
- **Growth.** Draw the subject for t from 0 to 1 in four or five frames and let it build itself once.

## Keep it

Save it as `~/.readmath/readme_style.py` on their computer, not in a repo:

```python
"""The look of all my READMEs."""
from readmath import themes
T = themes("#...", accent="#...", fonts="...")
def signature(s, box, values=None): ...        # the form, fed by numbers of the project
def hero(s, title, line, subject): ...         # the shared layout, subject(s, box) draws the project
def bars(title, rows, ...): ...                # charts in the same hand
```

A project's `tools/readme_art.py` imports it from there. Only the finished pictures go to GitHub. One exception: pictures that GitHub redraws by itself (`assets/refresh.yml`) need the style file in that repo. Say so, and run `style --copy .` only after a yes.

Before you draw for any repo, look for this file (`run.py style`) and use it. What the code cannot say goes into `taste.md` beside it: see `first-time.md`. Do not invent a second style. If it does not fit a project, extend the file and tell the user.
