#!/usr/bin/env python3
"""Packs research/projects.csv for Hugging Face and Kaggle: the table, a card, the column list. Writes dist/github-readme-features/."""
import csv
import json
import shutil
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "dist" / "github-readme-features"
rows = list(csv.DictReader(open(HERE.parent / "projects.csv", encoding="utf-8")))

PLAIN = {
    "repo": "owner/name on GitHub", "type": "one of 14 project types, from the search that found it", "band": "high: 2,000 stars or more. mid: 200 to 1,999",
    "stars": "stars on the scan date", "query": "the GitHub search that found it", "language": "main language as GitHub reports it", "readme_file": "file name of the README",
    "words": "words in the README", "headings": "number of headings", "code_blocks": "number of code blocks", "badge_count": "number of badge images", "emoji_headings": "headings with an emoji",
    "license_spdx": "licence GitHub detected (SPDX id, NOASSERTION when unclear)", "has_homepage": "the repository has a website set", "has_topics": "the repository has topics",
}
PART = {
    "badges": "badges", "hero_image": "a logo or hero image near the top", "description": "a one-line description near the top", "visual_demo": "a screenshot, GIF, figure or video", "video": "a video",
    "gif": "a GIF", "animated_svg_hint": "an animated SVG, judged by its address", "picture_darklight": "separate light and dark images", "details": "a collapsible section", "table": "a table", "mermaid": "a Mermaid diagram",
    "install": "installation", "usage": "usage or quick start", "api_config": "an API or configuration section", "features": "a feature list", "architecture": "architecture or how it works", "requirements": "requirements",
    "roadmap": "a roadmap", "tests": "how to test", "contributing": "contributing", "license": "a licence statement", "security": "security", "citation": "how to cite", "benchmark_results": "benchmarks or results",
    "limitations_data": "limitations or a data section", "deploy": "deployment", "env_vars": "environment variables", "acknowledgements": "acknowledgements", "support": "support or contact", "toc": "a table of contents", "translations": "links to translations",
}
FILES = {"license": "a LICENSE file", "contributing": "a CONTRIBUTING file", "code_of_conduct": "a code of conduct", "security": "a security policy", "citation_cff": "a CITATION.cff", "issue_template": "an issue template", "pr_template": "a pull request template"}


def about(name):
    kind, _, part = name.partition("_")
    if name in PLAIN:
        return PLAIN[name]
    return {"has": f"the README has {PART.get(part)}", "pos": f"where that first appears, 0 = top, 1 = end; empty when absent ({PART.get(part)})", "file": f"the repository has {FILES.get(part)}"}[kind]


columns = [(c, about(c)) for c in rows[0]]
assert not any("None" in d for _, d in columns)
share = lambda k: round(100 * sum(r[k] == "True" for r in rows) / len(rows))

BODY = f"""# What do GitHub READMEs contain?

{len(rows)} public GitHub projects, 40 for each of 14 types, and what their README has: {len(columns)} columns on structure, sections, where each section first appears, and community files. Scanned on 26 December 2026.

It holds measurements only. No README text and no personal data beyond the public `owner/name` of each repository.

| | |
|---|---|
| Have a one-line description | {share("has_description")}% |
| Show a screenshot, GIF, figure or video | {share("has_visual_demo")}% |
| Explain how to install | {share("has_install")}% |
| Say how to test | {share("has_tests")}% |
| Name their limits or their data | {share("has_limitations_data")}% |

## Files

- `github_readme_features.csv`: one row for each repository
- `columns.csv`: what each column means

## How it was made

GitHub searches by topic and description, 20 projects with 2,000 stars or more and 20 with 200 to 1,999 for each type. Each README was parsed for headings, images, links, code blocks and keywords. The [script and the full method](https://github.com/cigdem-gokdas/readmath/tree/main/research) are public.

## Read this before you use it

- **Not a random sample.** Popular, English and topic-tagged projects are over-represented.
- **Rules, not people, decided the columns.** In a hand check of 14 READMEs, 14 of 350 values were wrong (4%). The author of the rules also did the check, so the true error is likely higher. Misses are more common than false hits: read the shares as lower bounds.
- 37 READMEs are mostly in a non-Latin script, and the keywords are mostly English.
- With 40 projects for each type, a difference of 10 to 15 points can be chance.
- Stars do not prove that a README is good.

## Questions to try

- Which sections separate the two star bands, once the project type is held fixed?
- Can the type of a project be guessed from the shape of its README alone?
- Do sections come in a typical order, and does it differ between a library and a paper?

Made by Çiğdem Gökdaş for [readmath](https://github.com/cigdem-gokdas/readmath), with Claude Code. Apache 2.0.
"""
CARD = """---
license: apache-2.0
language:
- en
pretty_name: GitHub README features
size_categories:
- n<1K
task_categories:
- tabular-classification
tags:
- github
- readme
- documentation
- open-source
configs:
- config_name: default
  data_files: github_readme_features.csv
---

"""
shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir(parents=True)
shutil.copy(HERE.parent / "projects.csv", OUT / "github_readme_features.csv")
with open(OUT / "columns.csv", "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([("column", "meaning"), *columns])
(OUT / "README.md").write_text(CARD + BODY, encoding="utf-8")
(OUT / "dataset-metadata.json").write_text(json.dumps({
    "title": "GitHub README features", "subtitle": "What 560 project READMEs contain, by project type and stars", "id": "cigdemgokdas/github-readme-features",
    "licenses": [{"name": "apache-2.0"}], "keywords": ["software", "tabular", "text"], "description": BODY,
    "resources": [{"path": "github_readme_features.csv", "description": "One row for each repository", "schema": {"fields": [{"name": c, "description": d} for c, d in columns]}},
                  {"path": "columns.csv", "description": "What each column means"}]}, indent=1, ensure_ascii=False), encoding="utf-8")
with zipfile.ZipFile(OUT.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for name in ("github_readme_features.csv", "columns.csv", "README.md"):
        z.write(OUT / name, name)
print(OUT, len(rows), "rows", len(columns), "columns")
