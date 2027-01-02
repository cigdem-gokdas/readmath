<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/hero-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="art/hero-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/hero-dark.svg">
    <img src="art/hero-light.svg" width="860" alt="readmath. A Claude skill that designs GitHub READMEs. Every picture is drawn with maths and code. For your profile and your projects. A crocus made of dots grows out of a README page.">
</picture>

# readmath

You give Claude your CV, your account or a project. It reads and runs what is there, asks you a few questions once, and writes a README with pictures made for you. No contribution graphs, no badge walls, no stat cards, no image generators.

<img src="examples/profile.jpg" width="424" alt="A profile README: a crocus, the tech stack in drawings and the path from computer engineering to mathematics"> <img src="examples/sherlockai.jpg" width="424" alt="The README of SherlockAI: a detective made of dots and a real screen of the game">
<img src="examples/photo2avatar.jpg" width="424" alt="The README of photo2avatar: a talking face and the pipeline in pictures"> <img src="examples/photo2object.jpg" width="424" alt="The README of photo2object: a mug beside a ruler, and real results">

*Four real READMEs in one person's style. Yours will look like you.*

## Install

You need [Claude Code](https://claude.com/claude-code) and Python 3.9 or newer. There is nothing else to install. Screenshots also need Chrome, Edge or Chromium. If yours is in an unusual place, set `READMATH_BROWSER` to its path.

```bash
claude plugin marketplace add cigdem-gokdas/readmath
claude plugin install readmath@readmath
```

Then say what you want:

| You say | You get |
|---|---|
| "Make my profile README from cv.pdf" | who you are, your tech stack, your path, how to reach you |
| "Make a style for all my repos" | three directions drawn for you to choose from |
| "Write the README of this project" | real screens, tested commands, tech stack, a diagram of how it works |
| "Check my README" | a list of what is broken, missing or repeated, with fixes |

Nothing is published before you have seen it and said yes.

## The first time

Installing asks nothing. Just say what you want; the first README starts with a short introduction in the chat:

1. Claude asks once what you have (a CV, a site, a few lines), what you like and what you cannot stand.
2. You see two or three directions, drawn with your own name or project, and pick one.
3. Your choices are saved on your computer, in `~/.readmath`: `taste.md` holds your wishes in words, `readme_style.py` the drawing style if you want one look for all your repos. They never go to GitHub.

Later READMEs start from those files and the notes grow with what you say, so nobody asks you again. You can also say it all at once:

> Make my profile README from cv.pdf. I like pastel colours and flowers. No frames, short texts.

Your CV is only read, never copied into a repo. The pastel drawings on this page come from the author's own style file, which stays on their computer; yours will be different.

### The same style on all your computers

Your style stays on one computer unless you ask for more. To have it everywhere, say:

> Save my README style to my Claude account.

Claude packs your style and your notes as a small private plugin, about 10 KB, and saves it to your own Claude account after your yes. Claude Code then fetches it on every computer where you sign in with that account. It is not public and not in any repo.

When you change your mind ("burgundy instead of pastels"), Claude changes the files and asks once whether to save them to your account again; your other computers get them the next time Claude Code starts. READMEs you already have stay as they are. On a computer that is not yours, delete `~/.readmath` when you leave.

## How it works

<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/flow-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="art/flow-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/flow-dark.svg">
    <img src="art/flow-light.svg" width="860" alt="How a README is made: your material is read and run and you are asked once, one style is chosen for all repos, pictures are drawn from formulas, everything is checked in light, dark and on phones, and published only after your yes">
</picture>

A picture starts as a formula: shapes are distances, colours are measured for contrast, and letters are outlines, so an SVG looks the same everywhere. A drawing that does not fit its sheet or cannot be read is reported before you see it.

| Skill | What it does |
|---|---|
| [`readmath`](skills/readmath/SKILL.md) | the rules, the drawing engine, the checker and the preview |
| [`readmath-profile`](skills/readmath-profile/SKILL.md) | a README about a person, from a CV or a few answers |
| [`readmath-project`](skills/readmath-project/SKILL.md) | analyses and runs a project, then writes its README |

## What the rules come from

<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/found-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="art/found-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/found-dark.svg">
    <img src="art/found-light.svg" width="860" alt="What 540 profile READMEs do: 75.7 % repeat what the page already shows, 68.5 % say who the person is, 56.1 % show their tools, 1.1 % read like a CV">
</picture>

We read 540 profile READMEs and 560 project READMEs and wrote down what they contain. The profile and the project skill each carry a standard built on that, and each rule says whether it was measured, documented or is our judgement. A number shows what people do, not that it works.

[Profiles](research/profiles.md) · [Projects](research/projects.md) · [The dataset](https://github.com/cigdem-gokdas/readmath/releases/tag/dataset-1) ([on Kaggle](https://www.kaggle.com/datasets/idemgkda/github-readme-features)) · [What GitHub allows](research/platform.md) · [Earlier tools](research/prior-art.md)

## Without Claude Code

The parts are plain Python. The checker and the preview work on any README:

```bash
git clone https://github.com/cigdem-gokdas/readmath && cd readmath
python3 skills/readmath/scripts/run.py check path/to/README.md --kind project
python3 skills/readmath/scripts/run.py preview path/to/README.md out
```

Other apps can use the MCP server. Its command is `python3 skills/readmath/scripts/mcp_server.py`, and it offers six tools: `guide`, `look_at_person`, `look_at_style`, `look_at_project`, `check_readme` and `preview_readme`.

## Tech stack

| Part | Technology | What it does here |
|---|---|---|
| Skills | Markdown, Claude Code plugin | what Claude reads and follows |
| Drawing | Python standard library, SVG | shapes, type, charts, diagrams, animation |
| Preview and screens | Chrome, Edge or Chromium | shows the README in light, dark and on a phone |
| Connection | MCP over stdio | the same tools for other apps |
| Quality | unittest, GitHub Actions | tests on Linux, macOS and Windows |

## Test

```bash
python3 -m unittest discover -s tests
```

## Limits

- The preview is close to GitHub's page, not identical.
- Private repos and private contributions are not read.
- A project that needs special hardware or accounts can only be shown as far as it runs on your machine. The skill says so instead of inventing a screen.

**Want to help?** [CONTRIBUTING.md](CONTRIBUTING.md) lists what nobody has tried yet, and what is missing.

## License

[Apache 2.0](LICENSE). Keep the [NOTICE](NOTICE) file if you redistribute it. The bundled fonts are under the SIL Open Font License.
