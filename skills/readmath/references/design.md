# Design: from facts to a visual language

## From facts to an idea

Collect ten true facts, then look for one that can be drawn. Good places to look, in this order:

1. **A meaning.** A name, a project name or a home town often is a thing. "Çiğdem" is the Turkish word for crocus, so that profile blooms.
2. **A structure.** What the work looks like from inside: a compiler is a tree, a queue is a line, a synthesizer is a wave, a map app is contours.
3. **A number.** One measured fact that surprises: 9 ms, 52 face shapes, 1,204 commits on Sundays. Make it the picture.
4. **A habit.** Mornings or nights, one language or twelve, many small tools or one long project. Only from public data, and shown as a fact, never as a judgement of character.
5. **A formula.** If nothing above is strong, pick a family of curves whose parameters come from their data, so that nobody else can have the same picture.

Then test it:

- **Swap test.** Put another name on it. If it still fits, start again.
- **One sentence test.** "It is a ___ because ___." If the second half is weak, the picture is decoration.
- **Squint test.** At thumbnail size there is one clear subject.

One idea carries the whole page. The hero shows it at full strength, the other pictures borrow its shape, line or motion. Do not start a second idea.

Do not copy the crocus, a terminal window or a petal chart just because they appear in the examples. Those belong to one person.

## Colour

`themes(seed, accent, fonts, tint)` makes both themes and guarantees contrast. You choose the seed.

- Order of evidence: what the person said, then the brand colours in the project, then the subject itself (a crocus is violet and saffron), then the mood.
- One main colour, one accent, greys. The accent marks one or two things per picture.
- `hue0` to `hue5` are only for real categories in data.
- Purple-to-blue gradients and neon on black are what a machine picks when it has no reason. Use them only with a reason.
- Every picture has a light and a dark version. Judge both.

| Mood they describe | Seed to try | Accent | Fonts |
| - | - | - | - |
| calm, careful, research | `#0f766e` | `#c2410c` | editorial |
| playful, creative | `#d6336c` | `#2bb673` | art |
| precise, systems | `#2563eb` | `#f59e0b` | technical |
| minimal, quiet | `#555555` | `#e4572e` | quiet |
| warm, community | `#b45309` | `#1d4ed8` | warm |
| loud, launch | `#7a4de0` | `#ffb02e` | bold |
| command line | `#3f8f5f` | `#e0a030` | terminal |

These are starting points. Shift them until they fit.

## Type and space

- Display face for one line per picture. Body face for the rest.
- Pictures are 860 wide on desktop, 440 on phones. Body text 14 to 17 px, never below 11.
- On a phone, make a new layout: `if s.mobile`. Do not shrink the desktop one.
- Align to few edges. Leave empty space around the subject. Hairlines before boxes. No box inside a box.

## Motion

- Motion must explain or bring the subject to life: a flower opens, a line is drawn in the order it is read.
- One moving thing per screen. The finished picture is what stays, and it is what people with reduced motion see.
- No blinking, no endless typing text, nothing that delays reading.

## Which form for which fact

| The reader asks | Use |
| - | - |
| What is this? | one sentence, then the real thing in use |
| How does it work? | flow diagram, five to nine nodes |
| Is it fast, accurate, big? | bar or dot chart with unit, method and date |
| Which options are there? | Markdown table |
| What do I type? | code block |
| What do you work with? | grouped text, tied to projects that prove it |
| When did it happen? | timeline |
| How do parts compare? | table under four columns, chart when it is one number |

## Words

Cut these on sight: claims anyone could make, adjectives without a number, sentences about the README itself, and greetings that push the content down.

| Instead of | Write |
| - | - |
| A powerful, seamless solution for managing notes | Search your Markdown notes from the terminal |
| Blazing fast | Indexes 10,000 notes in 1.2 s (M2, July 2026) |
| Passionate developer who loves challenges | I build voice tools for Turkish |
| Leverages cutting-edge AI | Uses Whisper to turn speech into text on your machine |
| Feature list with twelve bullets | The three that decide whether someone uses it |

## What makes a page look machine-made

- Anything GitHub already prints on the same page: contributions in any style, pinned repos as cards, follower or star counts, language shares.
- The same order as everyone: wave, about me, icon wall, stat cards, quote.
- An emoji in front of every heading.
- Rows of badges that nobody reads.
- A picture that says only the name again.
- Three adjectives in a row, or a promise in place of a fact.
- Everything centred, everything in a card, everything the same size.
