---
name: readmath-project
description: Analyses a software project, runs it, and writes its README with real screenshots, tested commands, architecture diagrams, tables and charts, plus the parts its project type and licence require. Works for libraries, CLIs, web and mobile apps, APIs, AI models, agents and MCP servers, datasets, games, infrastructure, research code, design systems, hardware and courses. Use when the user wants to create, redesign, improve or review the README of a repository. Also for "projeme readme yaz", "bu repoya readme".
license: Apache-2.0
compatibility: Needs Python 3.9+ (standard library only), and the readmath skill next to this one. Screenshots need Chrome, Edge or Chromium. The GitHub CLI (gh) is recommended.
metadata:
  author: cigdem-gokdas
  version: "0.3.0"
---

# A project README that has seen the project run

`SKILL` means the `readmath` folder beside this one (in Claude Code: `${CLAUDE_SKILL_DIR}/../readmath`). Read its `SKILL.md` now: the four rules, how to draw, write, check and hand over. This file says how to get to know a project.

## 1. Read the project

```bash
python3 "SKILL/scripts/run.py" project .      # types, commands, licence, environment variables, gaps
```

The tool counts files. You have to understand them. Follow [references/analysing.md](references/analysing.md) until you can fill in this sheet, each line with the file that proves it:

```
Does:        one sentence, for whom
Because:     what was annoying or impossible before
Path:        what happens between input and output, in three to seven steps
Needs:       versions, hardware, accounts, keys, paid services
Start:       the shortest commands to a first result, and that result
Surface:     commands, options, endpoints, screens, settings that a user touches
Limits:      what it does not do, what is unfinished or broken
State:       in use, experiment, unfinished, abandoned
Licence:     of the code, of the models, of the data, of what it copies
```

A line you cannot prove is a question to the user, not a guess.

## 2. Choose the requirements

Open [references/requirements-projects.md](references/requirements-projects.md): the base, the section for each type that fits, the section for the licence. If the tool's type is wrong, trust your reading.

## 3. Run it

Follow [references/running.md](references/running.md). Install and start it the way the README will tell others to. Every command that ends up in the README has been run, or the user is told which was not. Capture the moment where the project does its main job.

If it cannot run here, say what is missing. Then use what is real: existing screenshots by the author, output of a part that runs, or a diagram of the code.

## 4. Ask once

At most four questions, only what the code cannot answer: who it is for, its state, the licence if there is none (explain the choices, never choose), and, when `run.py style LOGIN` finds no saved look of the owner, the introduction from the readmath skill's `references/first-time.md`. With "just do it", decide and say what you assumed. Do not claim a state you cannot see: write "experimental" only if the code or the user says so.

## 5. Find the picture

If the owner has a style for all their repos (`run.py style LOGIN --copy .` fetches it), draw in that style and follow their taste notes. See `identity.md` in the readmath skill. The subject of the pictures is what the project does. A project with its own interface or logo already has a visual language: take the colours from its code and let the real screen be the hero. A project without a face gets one from its mechanism: the route of a request, the shape of its data, the curve of its results. See "From facts to an idea" in `design.md`.

Typical set, use what earns its place:

| Need | Form |
|---|---|
| What is it | real screen, real output, or the mechanism drawn |
| How it is built | architecture drawing (`things.architecture`), or a flow diagram when order matters more than parts |
| Is it good | chart of measured numbers with machine, version and date |
| What can I set | Markdown table |
| How do I start | code block, then the output that shows it worked |

## 6. What every project README contains

This is the floor, from the scan of 560 project READMEs. The type and licence sections of the requirements file add to it. Leave a row out only when the project truly has nothing for it, and tell the user.

| Part | Form |
|---|---|
| What it is and for whom | one sentence, next to the hero |
| What it looks like | real screenshots from a real run, two to four, each with a line that says what is happening. Show them plain: no frame and no coloured ground around them. A tool without a screen shows its real output |
| What you can do with it | three to six lines, each checked in the code |
| Requirements | table: versions, hardware, accounts, keys, what is optional |
| Run it | numbered commands that you ran, then what the reader should see |
| Tech stack | table: part, technology, what it does **here**. Read from the manifests, not from memory. No icon wall |
| Architecture | a drawing from the code with `things.architecture`, five to nine parts, names as in the code |
| The line on GitHub | the repo description, one sentence with what it does and its main technology. Offer to fill it when it is empty |
| Settings | table: name, what it does, default |
| Structure | short folder table, when there is more than one part |
| Tests | the command, and the result you saw |
| Limits and state | honest, short |
| Numbers | chart, only when there are measured ones |
| Licence | name and link, or a clear "none yet" |

Diagrams and charts use the same style as the hero. Commands, tables and settings stay Markdown text, so people can copy and search them.

## 7. Write, check, hand over

Order: what it is, the picture, start, use, how it works, settings, limits, licence. Move the start up for a tool, the pictures up for an app, the results up for a model.

Then follow the `readmath` skill from "Write" on, with `run.py check README.md --kind project --types TYPE`. Fix facts the old README had wrong, and tell the user which. If you found a real bug or a missing licence on the way, report it. Do not change the project itself unless asked.
