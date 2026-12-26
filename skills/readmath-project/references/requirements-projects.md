# Project README requirements

Checked 2026-12-26. This is guidance, not legal advice.

Every claim carries a label:

- **[M]** measured in our scan of 560 READMEs (`projects.md`). It describes what people do, not what is right.
- **[D]** documented by the linked source.
- **[J]** our judgement.

Items in a table or list without a label are [J].

## 1. Base: every project

### MUST

| Item | Rule | Basis |
|---|---|---|
| Name and one sentence | Say what it does, for whom. First screen. | [M] 98% have a description. [D] GitHub lists "what the project does" first. |
| Why use it | One to three lines. The concrete difference. | [D] GitHub, opensource.guide. |
| Real visual | Screenshot, GIF, terminal capture or result chart made by running the project. | [M] 72% show a visual. Making it by running the project is [J]. |
| Fastest path to a result | Copyable commands, then the expected output. | [M] install 71%, usage 67%. [D] "how users can get started". |
| Requirements | Versions, OS, hardware, accounts, paid services. State them before the commands. | [M] only 31% do. |
| Help | Where to ask or report. | [D] GitHub. |
| Maintainer | Who maintains it and who contributes. | [D] GitHub. |
| License | Name, link to the LICENSE file, exceptions. If none, say so (section 6). | [M] 93% have a license file, 59% mention it in the README. |
| Status | Only when it is not normal and active: experimental, unmaintained, deprecated, moved. Put it at the top. | [J] |

GitHub's list of typical README content is: what the project does, why it is useful, how to get started, where to get help, who maintains and contributes. [D] [About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes). opensource.guide asks: what does it do, why is it useful, how do I get started, where can I get help. It also says to write down if you do not want contributions or are not production ready. [D] [Starting a project](https://opensource.guide/starting-a-project/)

### SHOULD

- One hero image or logo. [M] 76%.
- A table for options, commands, environment variables or compatibility. [M] 49% use a table.
- A short "how it works" diagram when there are three or more moving parts. [M] 17% have architecture content.
- Contributing: one line and a link to `CONTRIBUTING.md`. [M] 60% mention it.
- Relative links for files in the repo. [D] GitHub recommends them because absolute links may not work in clones.
- Alt text on every image. [D] [GitHub syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax) describes alt text as the text equivalent of the image.
- Light and dark variants of drawn graphics, using `<picture>` (supported by GitHub [D], same page). [M] 15%.

### ONLY IF

| Add | Only if |
|---|---|
| Table of contents | The file is long. GitHub already builds an outline from headings [D]. |
| API section | The public surface fits on a screen. Otherwise link to docs. |
| Environment variables table | The project reads any. |
| Deploy section | Someone is expected to host it. |
| Security line | It handles untrusted input, secrets or network traffic. Link `SECURITY.md`. |
| Citation | Academic use is expected. |
| Benchmarks | You can state hardware, versions, date and the command that reproduces them. |
| Roadmap | It is maintained. A stale one misleads. |
| Translations | Someone will keep them current. |
| Acknowledgements | A license requires it (then it is MUST) or real work was reused. |
| Changelog link | You publish releases. |

### LEAVE OUT [J]

- Badges that carry no decision. Keep about 0 to 4: build, version, license, one more. [M] median is 3, 18% show 8 or more.
- Emoji in headings. [M] 79% use none.
- Star history charts, visitor counters, decorative GIFs, stock art.
- "Blazingly fast", "powerful", "seamless" and any claim without a number or a demo.
- Fake or drawn screenshots, invented metrics, invented users or quotes.
- Long changelogs, long API references, full license text.
- Sections with nothing in them.

### Usual order [J], informed by measured positions

Name, sentence, visual, (badges), requirements, install, first result, what else it does, configuration or API, how it works, help, contributing, citation, license.

[M] median first position: hero 2%, description 3%, demo 8%, install 11%, features 19%, usage 26%, architecture 41%, contributing 73%, license 90%.

## 2. By project type

Visuals: capture them from a real run. Charts and diagrams may be drawn by code, but only from real output or from the real code structure. [J]

"[M]" lines give the share in that type (n = 40). The rest is [J] unless marked.

### Library or SDK
- **Visitor decides:** does it solve my problem in my stack, and is it safe to depend on.
- **MUST:** install command, a minimal complete example with output, supported language and runtime versions, license.
- **SHOULD:** link to API docs, stability or versioning note. ONLY IF you claim semver: MAJOR for incompatible API changes, MINOR for compatible features, PATCH for compatible fixes, and define the public API [D] [semver.org](https://semver.org/).
- **Best visual:** code next to its real output. For UI libraries, a capture of the component.
- **Order:** sentence, install, example, features, API link, compatibility, contributing, license.
- [M] install 92%, usage 92%, badges 88%, API section 38%.

### CLI tool
- **Visitor decides:** is it worth installing.
- **MUST:** install per platform, the one command that shows value, its output.
- **SHOULD:** table of main commands and flags, uninstall or config file location.
- **Best visual:** terminal recording or capture from a real run (GIF or animated SVG), with a static fallback.
- **Order:** sentence, recording, install, commands, config, license.
- [M] install 95%, GIF 30%, API or commands section 35%.

### Web app
- **Visitor decides:** what it looks like and whether to try or host it.
- **MUST:** screenshots of real screens, live demo link if one exists, run locally, env vars, tech stack in one line.
- **SHOULD:** self-host steps, default ports, data storage and backup.
- **Best visual:** main screen with realistic sample data. Never real user data.
- **Order:** sentence, screenshot, demo, features, run, config, deploy, license.
- [M] visual 78%, deploy 35%, env vars 10%.

### Mobile app
- **Visitor decides:** can I get it, what does it look like.
- **MUST:** platforms and minimum OS, store or release links, 2 to 4 device screenshots from a simulator or device, build steps, required keys.
- **SHOULD:** permissions used and why, privacy note.
- **Best visual:** a row of screens showing one user flow.
- **Order:** sentence, screens, get it, features, build, license.
- [M] visual 82%, requirements 15% (a gap to fill).

### AI or ML model, training code
- **Visitor decides:** is it good enough, can I run it, may I use it.
- **MUST:** task, input and output, how to get weights, hardware and versions, inference example, evaluation results with dataset and metric, limitations, code license and weights license (they can differ).
- **SHOULD:** training command, base model, data description.
- **Documented:** a Hugging Face model card should describe intended uses and limitations (including biases), training parameters and experiment information, and evaluation results. Metadata includes license and base model. [D] [Model cards](https://huggingface.co/docs/hub/model-cards)
- **Best visual:** real input and output samples, then a results table or chart.
- **Order:** sentence, samples, results, quick inference, training, data, limitations, license, citation.
- [M] results 38%, limitations or data 10%, citation 60%.

### AI agent, LLM app, MCP server, agent skill
- **Visitor decides:** what it will do on my machine and accounts, and what it costs.
- **MUST:** supported clients or models, install and config snippet, list of tools or skills with what each reads and writes, required keys and permissions, what data leaves the machine, one real session.
- **SHOULD:** cost or token note, safety limits, how to remove it.
- **Best visual:** capture of a real run. Add a tool-flow diagram.
- **Order:** sentence, demo, install, tools table, permissions and data, config, license.
- [M] install 98%, features 65%, API or config 48%, security 28%.

### Dataset
- **Visitor decides:** does it fit, is it clean, may I use it.
- **MUST:** contents, size, fields with types, how it was collected, license for data (and separately for code and media), known biases and gaps, how to load.
- **SHOULD:** a sample record, splits, version, citation, contact for takedown or correction.
- **Documented:** a dataset card should help users understand the contents, mention potential biases, and carry metadata such as license, language and size. [D] [Dataset cards](https://huggingface.co/docs/hub/datasets-cards)
- **Best visual:** sample records and a distribution chart computed from the data.
- **Order:** sentence, sample, schema, stats, source, limits, load, license, citation.
- [M] license mention 50%, limitations or data section 30%, citation 40%.

### API or backend service
- **Visitor decides:** can I run it and integrate with it.
- **MUST:** run command, one request and its real response, configuration and env vars, dependencies (database, queue), authentication.
- **SHOULD:** endpoint table or OpenAPI link, deploy notes, health check, `SECURITY.md` link.
- **Best visual:** architecture diagram plus request and response.
- **Order:** sentence, quick run, example call, config, architecture, deploy, license.
- [M] deploy 38%, architecture 25%, env vars 28%.

### Game or graphics
- **Visitor decides:** what it looks like and whether I can play or run it.
- **MUST:** captured gameplay or render, controls, how to run or download, platforms, asset credits and asset licenses.
- **SHOULD:** web build link, engine version, performance note with hardware.
- **Best visual:** GIF or video from the running build. This is the main content.
- **Order:** capture, sentence, play, controls, build, credits, license.
- [M] GIF 40%, video 22%.

### DevOps or infrastructure
- **Visitor decides:** what will it change in my systems.
- **MUST:** prerequisites and versions, permissions needed, apply and rollback or destroy commands, inputs and outputs table, what gets created.
- **SHOULD:** architecture diagram, cost note, upgrade notes, security policy.
- **Best visual:** topology diagram generated from the real config.
- **Order:** sentence, diagram, prerequisites, apply, variables, remove, contributing, license.
- [M] contributing 82%, requirements 48%, SECURITY file 62%.

### Research paper code
- **Visitor decides:** is this the paper's code and can I reproduce it.
- **MUST:** paper title, authors, venue and link; whether it is official; environment with versions; commands that reproduce each headline table; data and weights links; results; citation; license.
- **SHOULD:** `CITATION.cff`, expected runtime and hardware, differences from the paper.
- **Best visual:** the method figure and qualitative results from this code.
- **Order:** title and links, teaser, setup, reproduce, results, citation, license.
- [M] citation 78%, results 50%, license mention 32%, CITATION.cff 2%.

### Design system or UI kit
- **Visitor decides:** does it look right and fit my framework.
- **MUST:** component gallery capture, docs link, install, minimal usage, framework versions.
- **SHOULD:** theming tokens (color and type table), accessibility statement only with what was tested, license of fonts and icons.
- **Best visual:** component grid in light and dark.
- **Order:** sentence, gallery, install, use, theming, license.
- [M] hero 82%, median 364 words, contributing 70%.

### Hardware or embedded
- **Visitor decides:** can I build or flash it.
- **MUST:** photo or render, supported boards, parts list (BOM), wiring or pinout, toolchain and flash steps, safety warnings (mains, batteries, radio), licenses for hardware and firmware.
- **SHOULD:** schematic and enclosure files, power figures you measured.
- **Best visual:** photo of the real build plus wiring diagram. Photos must come from the owner; do not generate them.
- **Order:** sentence, photo, boards and BOM, wiring, flash, use, license.
- **Documented:** CERN-OHL P, W and S are licenses for hardware designs. [D] [choosealicense non-software](https://choosealicense.com/non-software/)
- [M] requirements 35%, visual 68%.

### Course, tutorial or awesome list
- **Visitor decides:** what will I learn or find, and is it current.
- **MUST:** scope, audience, prerequisites, table of contents, license. Lists: inclusion criteria.
- **SHOULD:** progress map, time estimate, contribution rule, last review date.
- **Best visual:** a learning path or category map.
- **Order:** sentence, who it is for, map or contents, content, contribute, license.
- [M] TOC 50%, contributing 72%, median 1755 words, install 25%.

## 3. GitHub files and official guidance

| File | What it does [D] |
|---|---|
| `README` | Shown from `.github/`, then root, then `docs/`. Content beyond 500 KiB is truncated. [About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) |
| Community profile | Checklist of recommended files such as README, LICENSE, CONTRIBUTING, CODE_OF_CONDUCT. Issue templates need the right folder and front matter keys. [Community profiles](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/about-community-profiles-for-public-repositories) |
| Default health files | A public `.github` repo can supply CONTRIBUTING, SECURITY and others for all your repos. A license cannot be a default. [Default health files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file) |
| `CITATION.cff` | In the root of the default branch. Adds "Cite this repository". `preferred-citation` can point to a paper. [Citation files](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files) |
| `CHANGELOG.md` | Keep a Changelog groups entries by version, with types such as Added and an Unreleased section. [keepachangelog.com](https://keepachangelog.com/en/1.1.0/) |

GitHub also says a README should hold only what developers need to start using and contributing; longer documentation suits wikis. [D] (About READMEs)

[J] "All necessary information in the README" means: every decision and first-run fact is in the README. Deep reference goes to linked files.

### What a study found

Prana et al., "Categorizing the Content of GitHub README Files", [arXiv 1802.06997](https://arxiv.org/html/1802.06997) (v2, 2018). 393 randomly sampled English READMEs, 4,226 sections, labelled by hand. [D]

| Category | Share of files | Share of sections |
|---|--:|--:|
| What (introduction, background) | 97.0% | 16.7% |
| How (install, start, config, requirements) | 88.5% | 58.4% |
| References (API docs, support, links) | 60.8% | 20.3% |
| Who (team, license, contact, credits) | 52.9% | 7.6% |
| Contribution | 27.8% | 2.9% |
| Why (advantages, comparison) | 25.7% | 2.7% |
| When (status, versions, roadmap) | 21.4% | 4.3% |
| Other | 6.9% | 1.4% |

[J] The gap to use: say why and say the status. The study is older and samples differently from ours, so do not compare the numbers directly.

## 4. By license

### Rules for the tool

1. **Never pick, add or change a license for the user.** Ask. [J]
2. Read `LICENSE`, `COPYING`, `NOTICE` and dependency and asset terms before writing the license section. [J]
3. If the LICENSE file and the README disagree, stop and tell the user. [J]
4. Keep `LICENSE` as plain standard text and explain exceptions in the README. GitHub detects licenses by comparing the file to known ones and suggests noting complexity elsewhere. [D] [Licensing a repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
5. Never remove existing copyright or license notices. [J], required by most licenses below.

The "README says" column is [J] unless marked. License duties mostly apply to whoever **distributes** the work; the README is one good place to meet or point to them.

| License | Key facts [D] | README says | Source |
|---|---|---|---|
| MIT | Copyright and permission notice must be in all copies or substantial portions. | "MIT. See LICENSE." | [choosealicense](https://choosealicense.com/licenses/mit/) |
| BSD 2 / 3-Clause | Keep the notice in source; reproduce it in docs or materials for binaries. 3-Clause bars using names to endorse without written permission. | Name the exact variant. | [BSD-2](https://choosealicense.com/licenses/bsd-2-clause/), [BSD-3](https://choosealicense.com/licenses/bsd-3-clause/) |
| Apache-2.0 | Redistribution: give a copy of the license, mark changed files, keep notices, and carry `NOTICE` attributions (in a NOTICE file, source or docs, or a display). No trademark rights. | Name, LICENSE and NOTICE links. | [License §4, §6](https://www.apache.org/licenses/LICENSE-2.0), [Applying it](https://www.apache.org/legal/apply-license.html) (ASF projects must ship NOTICE) |
| GPL-3.0 | Keep notices; modified versions say they were modified, with a date; binaries come with the corresponding source. GNU advises a copyright and permission notice in each source file; a central statement such as in the README makes the license clear for a release. | State "only" or "or later". Say where source for binaries is. | [License](https://choosealicense.com/licenses/gpl-3.0/), [GPL how-to](https://www.gnu.org/licenses/gpl-howto.html) |
| LGPL-3.0 | Combined works need a prominent notice that the library is used and covered, plus other conditions in section 4. | Name the library, its license, how to replace or relink it. | [License](https://choosealicense.com/licenses/lgpl-3.0/) |
| AGPL-3.0 | §13: if you modify the program, users who interact with it over a network must be prominently offered the corresponding source, at no charge. | Link the exact source of the running version. Put the offer in the app itself too: a README alone may never be seen by network users [J]. | [License §13](https://choosealicense.com/licenses/agpl-3.0/), [GPL FAQ](https://www.gnu.org/licenses/gpl-faq.html) |
| MPL-2.0 | Copyleft per file. Distributing executables: tell recipients where to get the MPL source. New files without MPL code may use other terms. | Say which parts are MPL and where the source is. | [MPL FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/), [text](https://choosealicense.com/licenses/mpl-2.0/) |
| CC BY 4.0 (content, data) | Credit, link the license, indicate changes, no implied endorsement. Recommended attribution: Title, Author, Source, License. | Give the attribution line to copy. | [Deed](https://creativecommons.org/licenses/by/4.0/), [Attribution](https://wiki.creativecommons.org/wiki/Recommended_practices_for_attribution) |
| CC BY-NC 4.0 | As above, and no commercial use. | Say "non-commercial" in words. Do not call it open source: the Open Source Definition forbids discrimination against fields of endeavor [J applying [OSD](https://opensource.org/osd) criterion 6]. | [Deed](https://creativecommons.org/licenses/by-nc/4.0/) |
| CC licenses on code | Creative Commons recommends against using them for software. | Flag it to the user. | [CC FAQ](https://creativecommons.org/faq/) |
| OpenRAIL (models) | Open access and redistribution with use-based restrictions. Variants differ. | Link the exact license and summarize that use restrictions exist. | [HF blog](https://huggingface.co/blog/open_rail) |
| Llama community (3.1 shown) | Distributors provide the agreement, display "Built with Llama", keep the required notice in a Notice text file; a model trained with it and distributed starts its name with "Llama". Acceptable Use Policy applies. Extra terms above 700 million monthly active users. | "Built with Llama", license and policy links. Read the version you use. | [License 3.1](https://www.llama.com/llama3_1/license/) |
| Custom model license on Hugging Face | With `license: other`, add the text in a LICENSE file and set `license_name`. | Say it is custom and link it. | [HF licenses](https://huggingface.co/docs/hub/repositories-licenses) |
| BSL 1.1 | Not an open source license. Non-production use unless an Additional Use Grant allows more; changes to the Change License on the Change Date or after four years, per version. Must be displayed conspicuously on copies. | "Source-available". State the grant, change date and change license. | [BSL 1.1](https://mariadb.com/bsl11/) |
| Elastic 2.0 | No offering it as a hosted or managed service; no circumventing license keys; no removing notices; modified copies say they are modified. | "Source-available". State the hosted-service limit [J]. | [ELv2](https://www.elastic.co/licensing/elastic-license) |
| Dual or multiple | SPDX `OR` means the user chooses; `AND` means both apply. | Say which case it is, and which file is which. | [SPDX expressions](https://spdx.github.io/spdx-spec/v3.0.1/annexes/spdx-license-expressions/) |
| No license | Default copyright applies: others may not reproduce, distribute or make derivative works. On GitHub, public repos can still be viewed and forked. | "No license. All rights reserved." Then ask the user whether that is intended. Never add one. | [GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository), [choosealicense](https://choosealicense.com/no-permission/) |

### Third-party assets

- Images, icons, videos, fonts and data carry their own licenses. [D] [opensource.guide legal](https://opensource.guide/legal/)
- If parts have different licenses, say which applies to which part. [D] [choosealicense non-software](https://choosealicense.com/non-software/)
- MUST: list third-party media used in the README itself, with credit. SHOULD: use only assets made from the project or with a known license. [J]
- Fonts: SIL OFL 1.1 is a font license. Data and media: CC0, CC BY, CC BY-SA. [D] (same page)
- Dependencies with strong copyleft can restrict the license you may use. [D] opensource.guide legal. The tool reports this and does not decide it. [J]

### Forks

- GitHub shows the upstream repository on a fork's page. [D] [About forks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/about-forks)
- MUST: keep the upstream LICENSE, NOTICE and copyright lines. Name and link upstream at the top. [J], notice retention is required by the licenses above.
- SHOULD: list what you changed. It is required for Apache-2.0 changed files and GPL modified versions. [D]
- Do not present upstream screenshots, badges, stars or benchmarks as your own. [J]

## 5. Checklist before publishing [J]

1. Every command was run on a clean setup, or is marked untested.
2. Every visual came from this project.
3. Every number has a source and date.
4. License section matches the files.
5. No secrets, personal data or private URLs in text or images.
6. Links and images resolve, in light and dark mode.
7. A newcomer can answer: what is it, can I use it, how do I start.
