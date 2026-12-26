---
name: readmath-profile
description: Designs a GitHub profile README (the username/username repo) about the person, not about their repos. Works from a CV or resume (PDF, Word or text), a portfolio link, a few answers, or only the public account, and matches the person's visual taste. Leaves out everything the GitHub page already shows, such as contributions, pinned repos and stats. Use when the user wants to create, redesign or improve their GitHub profile or profile README, or gives a CV for it. Also for "profil readme", "GitHub profilimi düzenle", "CV'mden profil yap".
license: Apache-2.0
compatibility: Needs Python 3.9+ (standard library only), and the readmath skill next to this one. Screenshots need Chrome, Edge or Chromium. The GitHub CLI (gh) is recommended.
metadata:
  author: cigdem-gokdas
  version: "0.3.0"
---

# A profile README about a person

A visitor has the avatar, the pins and the green squares in front of them. They do not yet know who this is. The README answers that, and nothing else.

`SKILL` means the `readmath` folder beside this one (in Claude Code: `${CLAUDE_SKILL_DIR}/../readmath`). Read its `SKILL.md` now: the four rules, how to draw, write, check and hand over. This file says what is different for a person. Also read [references/requirements-profile.md](references/requirements-profile.md): what belongs in a profile, measured on 540 of them.

## 1. Collect

Use whatever there is, in this order:

1. **A CV.** Follow [references/from-cv.md](references/from-cv.md).
2. **Their own site or portfolio**, if they link to it.
3. **The account:** `python3 "SKILL/scripts/run.py" person LOGIN`. Its main use here is to know what the page already shows.
4. **The current profile README.** A source of facts, not of design: find your own idea first, unless they want to keep the look. Keep what is true and personal. Drop what repeats the page, and say so.

Write a list with two columns, "the page shows it" and "only we know it". The README is made from the second column.

## 2. Ask once

First run `run.py style LOGIN`. If their look is saved, skip the questions about taste. If not, ask them together with these, as in the readmath skill's `references/first-time.md`.

One round, at most five questions, only what is still open. Use the question tool if there is one, in the user's language, with options taken from what you found.

About the person:
- What do you do, and what pulled you to it? If they changed direction, why?
- What are you working on or learning now, and what do you want next?
- What have you done that GitHub does not show?
- Which tools have you really used, and for what?
- What should people write to you about, and where?

About taste, always one question unless they already told you: show two or three directions that fit them, each with a subject, a palette and a mood in one line. `run.py palette HEX HEX --fonts P` prints swatches you can show. Ask also what they cannot stand.

If they give nothing or say "just do it", do not ask. Decide from the evidence, and say at the end in one line what you assumed.

**Never publish without a clear yes:** phone, street address, birth date, photo, ID numbers, grades, salary, health, references, names of other people, private repos, or an email that is not already public on their account. Never guess any of these.

## 3. Choose

A README is not a CV. The CV lists everything so that nothing is missed. The profile picks the few things that make a stranger remember this person.

- One line that says what they do, in the first person, concrete.
- Then three to five blocks from the menu in the requirements file, the ones where this person has something real to say. A block with one weak fact is dropped, not padded.
- **No project introductions.** Not as cards, not as a list, not as one paragraph per project. What a project is, does and looks like belongs in that project's own README. Offer to write that one with `readmath-project`. In the profile say what kind of things they make ("I build voice tools for Turkish"), not which repos. A prize or a job is one line about the person, without a description of the product.
- **The tech stack is always there**, drawn as one picture in the person's style, without boxes around it, in four to six groups by job (languages, mobile, web, AI, data, tools). Only what they really used. No badge wall, no skill bars.
- **Words live inside the pictures.** No ordinary paragraphs between or under them. Contact links are small drawn buttons.
- Hobbies: one small line at most, or nothing. They are never the subject of a picture here.
- One way to reach them, and what for.

About 90 to 200 words on the page, words in pictures included, the stack not counted. If it does not fit, choose harder.

## 4. Draw, check, hand over

Follow the `readmath` skill from "The idea in five lines" on. Two things are special here:

- The pictures carry facts about the person: a path through schools and jobs as a drawn timeline, results as marks on it, the stack as a grouped card. The hero's subject comes from their name, their work or their field. A picture that only decorates gets one place at most.
- Repeat the facts inside pictures in the alt text, so search engines and screen readers get them too.

The look you choose here can carry all their repos. Offer that, and save it as `identity.md` in the readmath skill describes.

Then `run.py check README.md --kind profile --login LOGIN`, `run.py preview`, and the last test: cover the name. Would a friend still know who this is? Is there a line that a visitor could have read elsewhere on the page?

To publish, the repo must be public, named exactly like the account, with `README.md` in its root. Push only after the user has seen the preview and said yes.
