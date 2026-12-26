# What project READMEs contain: scan results

Scan date: 2026-12-26. Data: `projects.csv`, `projects-summary.json`. Script: `scan_projects.py`.

## Method

- 560 public GitHub repositories, 40 for each of 14 project types.
- Each type has 20 repos with 2,000 stars or more (most starred first) and 20 with 200 to 1,999 stars (GitHub "best match" order).
- Repos come from topic and description search queries (listed in the script). Forks and archived repos are excluded. "Awesome" lists are excluded except in the learning type. A repo counts in one type only.
- Each README is parsed for headings, images, links, code blocks and keywords. Community files come from GitHub GraphQL.
- Re-run: `python3 scan_projects.py --cache <dir> --refresh`. Results will differ, because search results change.

## Accuracy of the measurement

- A first manual check of 28 READMEs (2 per type) found bugs, which were fixed (fence parsing, bold lines used as headings, badge hosts, video links inside lists).
- A second set of 14 READMEs (1 per type) was then checked without further changes: 350 judgements (25 features each), **14 errors (4.0%)**.
- Of those errors, 2 were false positives and 12 were misses. The heuristics fired 130 times on this set, so precision was about 98% and recall about 91%.
- Read the percentages as lower bounds, mostly for features, requirements and data sections. Misses were common where the text had no heading or used a Chinese heading.
- Limits of the check: the same author wrote the heuristics and judged them, using headings, image lists, the top of each file and keyword matches, not every line. The true error rate is likely higher.

## Sampling limits

- This is not a random sample of GitHub. It over-represents popular, English, topic-tagged repos. Topics are 100% in most types partly because we searched by topic.
- Topic labels are noisy. Examples: ClickHouse or a video course list can carry an "embedded" style topic, and the dataset type includes tools that work with datasets. Treat per-type numbers as rough.
- 37 of 560 READMEs are largely written in a non-Latin script. Heading keywords are mostly English.
- n = 40 per type. A difference of 10 to 15 points between two types can be chance.
- Presence is not quality. A "license" hit does not mean the statement is correct.
- Community files may include defaults inherited from the owner's `.github` repo.
- Stars are not proof that a README is good. These numbers describe common practice, not best practice.

## Overall (n = 560)

Median README: 853 words, 15 headings, 3 code blocks, 3 badges. Repos with 2,000+ stars: 985 words, 4 badges. Repos with 200 to 1,999 stars: 720 words, 2 badges.

Where things first appear (median position, 0% = top): hero image 2%, description 3%, badges 3%, table of contents 7%, visual demo 8%, install 11%, features 19%, usage 26%, requirements 31%, API or config 40%, architecture 41%, tests 65%, contributing 73%, security 82%, citation 88%, license 90%.

## Per type

"Paper" = research paper code, "Agent" = AI agent, LLM app, MCP server or skill, "HW" = hardware or embedded, "Learn" = course or awesome list. Columns are percent of repos. Rows from "LICENSE file" down are repository files and settings, not README content.

| Feature (% of repos) | Paper | Data | Agent | ML | Design | HW | Game |
|---|--:|--:|--:|--:|--:|--:|--:|
| One-line description | 95 | 100 | 100 | 98 | 95 | 98 | 100 |
| Hero or logo image near top | 72 | 60 | 80 | 72 | 82 | 80 | 75 |
| Screenshot, GIF, figure or video | 80 | 62 | 80 | 78 | 68 | 68 | 78 |
| Badges | 52 | 65 | 78 | 75 | 80 | 65 | 60 |
| Install | 62 | 60 | 98 | 85 | 65 | 60 | 68 |
| Usage or quick start | 78 | 62 | 82 | 80 | 72 | 65 | 60 |
| Feature list | 15 | 20 | 65 | 28 | 40 | 48 | 35 |
| Requirements | 35 | 22 | 40 | 48 | 8 | 35 | 32 |
| API or config section | 12 | 5 | 48 | 15 | 0 | 22 | 15 |
| Architecture or how it works | 10 | 2 | 32 | 20 | 10 | 15 | 15 |
| Table | 55 | 55 | 70 | 62 | 55 | 62 | 38 |
| Benchmark or results | 50 | 28 | 18 | 38 | 5 | 15 | 8 |
| Limitations or data section | 38 | 30 | 12 | 10 | 2 | 8 | 2 |
| Citation | 78 | 40 | 10 | 60 | 0 | 2 | 2 |
| Deploy | 8 | 12 | 22 | 20 | 5 | 5 | 5 |
| Env vars | 18 | 8 | 30 | 20 | 5 | 2 | 5 |
| Tests | 15 | 22 | 20 | 5 | 5 | 15 | 12 |
| Roadmap | 8 | 10 | 2 | 5 | 8 | 10 | 10 |
| Contributing | 8 | 60 | 65 | 52 | 70 | 60 | 55 |
| License in README | 32 | 50 | 90 | 38 | 80 | 52 | 72 |
| Security | 0 | 10 | 28 | 0 | 15 | 10 | 5 |
| Support or contact | 20 | 30 | 60 | 50 | 72 | 65 | 50 |
| Acknowledgements | 30 | 10 | 10 | 35 | 20 | 28 | 25 |
| Table of contents | 8 | 25 | 8 | 25 | 10 | 12 | 20 |
| Translations | 2 | 15 | 48 | 22 | 15 | 25 | 2 |
| Dark/light image | 0 | 12 | 40 | 15 | 20 | 15 | 10 |
| Collapsible details | 12 | 12 | 35 | 30 | 10 | 15 | 8 |
| Mermaid | 0 | 0 | 2 | 0 | 2 | 2 | 0 |
| GIF | 35 | 20 | 18 | 22 | 8 | 22 | 40 |
| Video | 15 | 15 | 15 | 5 | 8 | 15 | 22 |
| Animated SVG (hint) | 0 | 0 | 2 | 0 | 0 | 2 | 0 |
| LICENSE file | 90 | 82 | 98 | 95 | 98 | 90 | 90 |
| CONTRIBUTING file | 12 | 40 | 72 | 45 | 68 | 58 | 55 |
| Code of conduct | 5 | 22 | 25 | 28 | 38 | 38 | 25 |
| SECURITY policy | 2 | 20 | 48 | 20 | 32 | 35 | 15 |
| CITATION.cff | 2 | 12 | 2 | 25 | 0 | 2 | 0 |
| Issue template | 5 | 35 | 62 | 58 | 68 | 42 | 50 |
| PR template | 0 | 30 | 48 | 38 | 48 | 28 | 35 |
| Homepage field | 42 | 75 | 75 | 68 | 95 | 58 | 65 |
| Topics | 55 | 100 | 100 | 100 | 100 | 100 | 100 |

| Feature (% of repos) | Mobile | DevOps | API | CLI | Web | Lib | Learn |
|---|--:|--:|--:|--:|--:|--:|--:|
| One-line description | 95 | 98 | 100 | 98 | 100 | 100 | 100 |
| Hero or logo image near top | 85 | 75 | 75 | 78 | 88 | 80 | 62 |
| Screenshot, GIF, figure or video | 82 | 65 | 75 | 80 | 78 | 68 | 55 |
| Badges | 78 | 70 | 80 | 80 | 75 | 88 | 62 |
| Install | 75 | 68 | 70 | 95 | 78 | 92 | 25 |
| Usage or quick start | 42 | 72 | 78 | 70 | 60 | 92 | 22 |
| Feature list | 50 | 35 | 60 | 45 | 35 | 38 | 15 |
| Requirements | 15 | 48 | 28 | 42 | 28 | 35 | 25 |
| API or config section | 18 | 15 | 22 | 35 | 10 | 38 | 12 |
| Architecture or how it works | 12 | 28 | 25 | 10 | 15 | 18 | 20 |
| Table | 45 | 50 | 40 | 52 | 42 | 32 | 32 |
| Benchmark or results | 5 | 20 | 10 | 8 | 10 | 8 | 18 |
| Limitations or data section | 2 | 22 | 5 | 8 | 2 | 2 | 10 |
| Citation | 0 | 0 | 0 | 0 | 2 | 0 | 10 |
| Deploy | 8 | 32 | 38 | 12 | 35 | 12 | 12 |
| Env vars | 8 | 8 | 28 | 12 | 10 | 12 | 8 |
| Tests | 2 | 18 | 18 | 10 | 10 | 18 | 25 |
| Roadmap | 8 | 5 | 0 | 0 | 10 | 2 | 22 |
| Contributing | 58 | 82 | 68 | 68 | 68 | 55 | 72 |
| License in README | 48 | 70 | 62 | 52 | 62 | 60 | 50 |
| Security | 5 | 10 | 18 | 18 | 8 | 10 | 15 |
| Support or contact | 40 | 55 | 52 | 45 | 35 | 50 | 32 |
| Acknowledgements | 18 | 8 | 15 | 25 | 22 | 5 | 12 |
| Table of contents | 18 | 25 | 20 | 20 | 8 | 12 | 50 |
| Translations | 12 | 2 | 12 | 10 | 18 | 8 | 10 |
| Dark/light image | 8 | 15 | 20 | 25 | 18 | 10 | 8 |
| Collapsible details | 12 | 18 | 12 | 20 | 5 | 18 | 8 |
| Mermaid | 5 | 2 | 8 | 2 | 0 | 5 | 5 |
| GIF | 15 | 8 | 5 | 30 | 20 | 28 | 5 |
| Video | 12 | 25 | 8 | 15 | 18 | 2 | 8 |
| Animated SVG (hint) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| LICENSE file | 98 | 95 | 92 | 98 | 95 | 98 | 85 |
| CONTRIBUTING file | 40 | 85 | 80 | 60 | 58 | 75 | 40 |
| Code of conduct | 22 | 65 | 52 | 32 | 42 | 42 | 20 |
| SECURITY policy | 12 | 62 | 58 | 40 | 50 | 48 | 5 |
| CITATION.cff | 2 | 2 | 0 | 0 | 10 | 0 | 0 |
| Issue template | 62 | 72 | 68 | 50 | 65 | 55 | 25 |
| PR template | 25 | 70 | 55 | 32 | 50 | 32 | 15 |
| Homepage field | 62 | 72 | 85 | 52 | 82 | 65 | 65 |
| Topics | 100 | 100 | 100 | 100 | 100 | 100 | 100 |

### Medians

| Median | Paper | Data | Agent | ML | Design | HW | Game | Mobile | DevOps | API | CLI | Web | Lib | Learn |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| words | 682 | 1063 | 1547 | 1287 | 364 | 853 | 759 | 805 | 906 | 919 | 856 | 642 | 789 | 1755 |
| headings | 14 | 15 | 20 | 18 | 13 | 13 | 14 | 14 | 16 | 17 | 18 | 11 | 16 | 23 |
| code_blocks | 5 | 3 | 7 | 6 | 2 | 1 | 2 | 1 | 2 | 4 | 7 | 2 | 6 | 0 |
| badge_count | 1 | 4 | 4 | 5 | 4 | 4 | 1 | 4 | 3 | 5 | 4 | 3 | 5 | 1 |

## Surprising results

1. 209 of 521 repos with a license file (40%) have no license statement that we could detect in the README.
2. 154 of 560 READMEs (28%) show no detectable screenshot, GIF, figure or video.
3. Tests (14%), roadmap (7%) and security (11%) are rarely in the README. A SECURITY policy exists for 32%, so it often lives outside the README.
4. Mermaid diagrams appear in only 2%.
5. Dark and light image variants: 22% in the 2,000+ group, 8% in the mid group, 40% in the agent type.
6. Translations: 48% of agent repos, 14% overall.
7. Design system READMEs are short (median 364 words) and none had a detectable API section. They point to a docs site.
8. ML model repos: 10% have a limitations or data section, though 38% show benchmarks or results. Hugging Face asks for limitations in a model card (see `requirements-projects.md`).
9. Research code: 78% give a citation, 32% mention a license, 8% have a contributing section.
10. GitHub could not identify the license of 82 repos (15%, `NOASSERTION`). 39 (7%) have none.
11. 117 repos (21%) use at least one emoji in a heading. 100 (18%) show 8 or more badges.
