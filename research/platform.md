# What GitHub renders: platform facts

Checked on 2026-12-26. "Docs" means the source of docs.github.com (github/docs, default branch, read that day).
"Tested (API)" means `POST /markdown` in `gfm` mode. That API is close to, but not proven identical to, the renderer used for repository and profile pages.
"Tested (Chrome)" means headless Google Chrome 159 on macOS. Other browsers were not tested.

## Profile README

| Fact | Source |
|---|---|
| Shown when the repo name equals the username, the repo is public, `README.md` is in the root and it is not empty. | [managing your profile README](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme) |
| It disappears if the file is removed or emptied, the repo is made private, or the names stop matching. | same page |
| A same-name public repo created before July 2020 needs a manual "Share to profile". | same page |
| GitHub pre-fills new profile READMEs with a template. | same page |

## Lookup order and size

| Fact | Source |
|---|---|
| With several READMEs, GitHub picks `.github/`, then the root, then `docs/`. | [about READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) |
| Content beyond 500 KiB is truncated. | same page |
| GitHub builds an outline (table of contents) from headings. | same page |
| Which file wins between formats in one folder (`README.md` and `README.rst`). | unverified |

## Links and images

| Fact | Source |
|---|---|
| Relative links and image paths work and follow the current branch. A leading `/` means repository root. | [about READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) |
| On the profile page, `./assets/x.png` is rewritten to `/USER/USER/raw/BRANCH/assets/x.png`. | tested on 2026-12-26 on a public profile page |
| On the profile page, an image pointing at `github.com/O/R/blob/...` is rewritten to `/raw/...`. The `/markdown` API does not rewrite it. | tested on 2026-12-26, four public profiles |
| External images are served through the Camo proxy. Repository-relative images are not. | [anonymized URLs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls); tested (API) |
| Camo URLs can be viewed by anyone who has them. A stale image can be purged (`curl -X PURGE` on the camo URL). | same page |
| Camo forwards the origin's `Cache-Control`. For a generated SVG sent with `max-age=0, must-revalidate`, camo returned the same header. | tested on 2026-12-26 |
| Camo only proxies listed image content types (SVG, PNG, JPEG, GIF, WebP among them). | [camo mime-types.json](https://github.com/atmos/camo/blob/master/mime-types.json) |
| The open-source Camo default size limit is 5 MiB. Whether GitHub.com uses it is unverified. | [atmos/camo server.coffee](https://github.com/atmos/camo/blob/master/server.coffee) (archived project) |

## HTML that survives

Tested (API) on 2026-12-26. GitHub states that sanitisation removes `script`, inline styles, `class` and `id` ([github/markup](https://github.com/github/markup#github-markup)).

| Input | Result |
|---|---|
| `style=""`, `class` | removed |
| `id`, `name` | kept, prefixed with `user-content-` |
| `<style>`, `<script>`, `<iframe>` | shown as escaped text |
| inline `<svg>` | removed |
| `<form>`, `<button>`, `<video src>`, `<audio>`, `<map>`, `<marquee>`, `<blink>` | tag removed, any text kept. Video uploaded as a GitHub attachment was not tested |
| `<small>`, `<center>`, `<font>`, `<mark>` | tag removed, text kept |
| `<div align>`, `<p align>`, `<h1>`, `<sub>`, `<sup>`, `<kbd>`, `<ins>`, `<del>`, `<span>`, `<br>`, `<hr>` | kept |
| `<table width>`, `<td align valign width colspan rowspan>` | kept. `bgcolor` and `style` removed |
| `<img width height alt loading>` | `width` and `height` kept (`width="100%"` too). `loading`, `onerror`, `style` removed |
| `<picture>` with `<source media srcset>` | kept, including `prefers-reduced-motion` in `media` |
| `<a target>` | `target` removed, `rel="nofollow"` added |
| `javascript:` link | link removed |
| `<details open><summary>` | kept, Markdown inside renders when separated by blank lines |
| `> [!NOTE]`, footnotes, task lists, emoji shortcodes | rendered |

Tables get GitHub's own borders and striping. You cannot turn them off, since styles are removed.

## Light and dark

| Fact | Source |
|---|---|
| Use `<picture>` with `media="(prefers-color-scheme: dark)"` and a fallback `<img>`. | [quickstart](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github) |
| A `prefers-color-scheme` query inside an SVG loaded by `<img>` follows the browser or OS setting. | tested (Chrome) |
| Whether that inner query follows a GitHub theme that differs from the OS theme. | unverified. Prefer `<picture>` with two files |

## SVG through `<img>`

| Behaviour | Result | Source |
|---|---|---|
| Scripts | do not run | [MDN: SVG as an image](https://developer.mozilla.org/en-US/docs/Web/SVG/Guides/SVG_as_an_image); tested (Chrome) |
| External images, fonts, stylesheets | not loaded | same; tested (Chrome) for an image |
| `data:` images and `data:` fonts embedded in the SVG | work, also with the CSP headers that camo and raw.githubusercontent.com send | tested (Chrome) with those headers served locally |
| CSS `@keyframes` animation | runs | tested (Chrome) |
| SMIL animation | runs | tested (Chrome) |
| `prefers-reduced-motion` query inside the SVG | applies | tested (Chrome, forced flag) |
| `<style>` and `@keyframes` after the camo proxy | still present | tested on 2026-12-26 by fetching a camo URL |
| `foreignObject` | not tested | unverified |
| Hover, click, links inside the SVG | not available in an image | MDN restrictions; hover unverified |

raw.githubusercontent.com serves SVG with `content-security-policy: default-src 'none'; style-src 'unsafe-inline'; sandbox` and `max-age=300` (tested).
The docs page on non-code files says SVGs do not support scripting or animation. That is about GitHub's file viewer, not about `<img>` in a README.

Fonts: an SVG can only use fonts installed on the viewer's machine or embedded as `data:`. Convert text to paths, or embed a subset whose licence allows it.

## Diagrams and math

| Fact | Source |
|---|---|
| Fenced `mermaid`, `geojson`, `topojson`, `stl` blocks render in Markdown files. | [creating diagrams](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams) |
| Mermaid is drawn client-side in a separate frame, so it needs JavaScript and will not show in other places that reuse the Markdown. | tested (API) output; second half is our judgement |
| Math: `$...$`, `$$...$$` and fenced `math` blocks, rendered by MathJax. | [math](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/writing-mathematical-expressions) |
| Mermaid and math on the profile page itself (not the repo file view). | unverified |

## Sections and collapsing

| Fact | Source |
|---|---|
| Every heading gets an anchor. `<a name="x"></a>` adds custom anchors. | [basic syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax) |
| `<details>` collapses content; `open` expands it by default. | [collapsed sections](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections) |

## Limits

| Item | Limit | Source |
|---|---|---|
| File size in a repo | warning above 50 MiB, blocked above 100 MiB, 25 MiB via browser upload | [large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) |
| Social preview | PNG, JPG or GIF under 1 MB; at least 640×320; 1280×640 recommended | [social preview](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview) |
| Topics | at most 20; lowercase letters, numbers, hyphens; 50 characters or less | [topics](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics) |

## Accessibility sources

| Point | Source |
|---|---|
| Descriptive link text, short alt text that includes text shown in the image, headings in order, few emoji, real lists. | [GitHub blog, 5 tips](https://github.blog/developer-skills/github/5-tips-for-making-your-github-profile-page-accessible/) |
| Motion that starts by itself, lasts over 5 seconds and sits next to other content needs a way to pause, stop or hide it. | [WCAG 2.2, 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html) |

An animated SVG or GIF in a README has no pause button of its own. So: stop within 5 seconds, or respect `prefers-reduced-motion` and keep the motion decorative (our judgement; the media query alone may not satisfy 2.2.2).
