#!/usr/bin/env python3
"""Measure what project READMEs contain, by project type.

Python 3.11 stdlib only. All network access goes through `gh api` (read-only).
README text is treated as untrusted data: it is only parsed, never executed.

Usage:
  python3 scan_projects.py                      # scan, using the cache if present
  python3 scan_projects.py --refresh            # ignore the cache
  python3 scan_projects.py --cache DIR          # where raw downloads are kept
  python3 scan_projects.py --check 2 --seed 1   # print a manual-check view (2 repos per type)

Outputs (next to this script): projects.csv, projects-summary.json
"""
from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import hashlib
import json
import pathlib
import random
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
PER_BAND = 20
BANDS = {"high": "stars:>=2000", "mid": "stars:200..1999"}

# Order matters: a repo goes to the first type that picks it (specific types first).
TYPES: dict[str, list[str]] = {
    "research-paper": ['"official implementation of" in:description', 'topic:paper topic:pytorch',
                       '"code for the paper" in:description'],
    "dataset": ["topic:dataset", "topic:datasets", "topic:corpus"],
    "agent-llm-mcp": ["topic:mcp-server", "topic:ai-agents", "topic:llm-app", "topic:agent-skills"],
    "ml-model": ["topic:pretrained-models", "topic:diffusion-models", "topic:llm-training",
                 "topic:deep-learning topic:pytorch"],
    "design-system": ["topic:design-system", "topic:ui-kit", "topic:component-library"],
    "hardware-embedded": ["topic:embedded-systems", "topic:microcontroller", "topic:esp32", "topic:arduino", "topic:pcb"],
    "game-graphics": ["topic:game", "topic:game-engine", "topic:shader", "topic:rendering"],
    "mobile-app": ["topic:android-app", "topic:ios-app", "topic:flutter-app", "topic:react-native-app"],
    "devops-infra": ["topic:devops", "topic:kubernetes-operator", "topic:terraform-module",
                     "topic:infrastructure-as-code"],
    "api-backend": ["topic:rest-api", "topic:api-server", "topic:backend", "topic:microservice"],
    "cli-tool": ["topic:cli", "topic:command-line-tool", "topic:terminal-app"],
    "web-app": ["topic:webapp", "topic:web-app", "topic:self-hosted"],
    "library-sdk": ["topic:library", "topic:sdk", "topic:python-library", "topic:npm-package"],
    "learning-awesome": ["topic:awesome-list", "topic:course", "topic:tutorial", "topic:roadmap"],
}

# --------------------------------------------------------------------------- fetch

CACHE = pathlib.Path(tempfile.gettempdir()) / "projects-cache"
REFRESH = False
_last_search = 0.0


def gh(args: list[str], key: str, allow_404: bool = False):
    path = CACHE / (hashlib.sha1(key.encode()).hexdigest() + ".json")
    if path.exists() and not REFRESH:
        return json.loads(path.read_text())
    for attempt in range(5):
        p = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
        if p.returncode == 0:
            data = json.loads(p.stdout)
            break
        err = p.stderr + p.stdout
        if allow_404 and "HTTP 404" in err:
            data = None
            break
        if "rate limit" in err.lower() or "HTTP 429" in err or "HTTP 502" in err:
            time.sleep(30 * (attempt + 1))
            continue
        # GraphQL returns exit code 1 when one repo in a batch is missing.
        if args[0] == "graphql":
            try:
                data = json.loads(p.stdout)
                if data.get("data"):
                    break
            except json.JSONDecodeError:
                pass
        raise RuntimeError(err[:500])
    else:
        raise RuntimeError("gh api kept failing: " + key)
    path.write_text(json.dumps(data))
    return data


def search(query: str, sort_by_stars: bool) -> list[dict]:
    global _last_search
    url = "search/repositories?per_page=40&q=" + urllib.parse.quote(query)
    if sort_by_stars:
        url += "&sort=stars&order=desc"
    cached = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".json")
    if REFRESH or not cached.exists():
        wait = 2.3 - (time.time() - _last_search)  # search API: 30 requests per minute
        if wait > 0:
            time.sleep(wait)
        _last_search = time.time()
    return gh([url], url)["items"]


def is_list_repo(item: dict) -> bool:
    text = f"{item['name']} {item.get('description') or ''}".lower()
    topics = item.get("topics") or []
    return ("awesome" in item["name"].lower() or "curated list" in text
            or "awesome-list" in topics or "awesome" in topics)


def sample() -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for ptype, queries in TYPES.items():
        for band, stars in BANDS.items():
            pools = []
            for q in queries:
                full = f"{q} {stars} archived:false fork:false"
                # High band: most starred. Mid band: GitHub "best match", so that the
                # sample is not all clustered just under the upper star limit.
                pools.append(search(full, sort_by_stars=(band == "high")))
            picked = 0
            for rank in range(40):
                for q, pool in zip(queries, pools):
                    if picked >= PER_BAND or rank >= len(pool):
                        continue
                    it = pool[rank]
                    name = it["full_name"]
                    if name.lower() in seen or it["fork"] or it["archived"]:
                        continue
                    if ptype != "learning-awesome" and is_list_repo(it):
                        continue
                    seen.add(name.lower())
                    picked += 1
                    out.append({"repo": name, "type": ptype, "band": band,
                                "stars": it["stargazers_count"], "query": q,
                                "language": it.get("language") or ""})
        print(f"sampled {ptype}", file=sys.stderr)
    return out


GQL_FIELDS = """
 licenseInfo { spdxId } homepageUrl isSecurityPolicyEnabled
 codeOfConduct { key } contributingGuidelines { url }
 issueTemplates { name } pullRequestTemplates { filename }
 repositoryTopics(first: 30) { nodes { topic { name } } }
 root: object(expression: "HEAD:") { ... on Tree { entries { name } } }
 dotgithub: object(expression: "HEAD:.github") { ... on Tree { entries { name } } }
"""


def repo_meta(repos: list[dict]) -> dict[str, dict]:
    meta = {}
    for i in range(0, len(repos), 20):
        chunk = repos[i:i + 20]
        parts = []
        for j, r in enumerate(chunk):
            owner, name = r["repo"].split("/")
            parts.append(f'r{j}: repository(owner: {json.dumps(owner)}, name: {json.dumps(name)}) {{{GQL_FIELDS}}}')
        q = "query {" + " ".join(parts) + "}"
        data = gh(["graphql", "-f", "query=" + q], q)["data"]
        for j, r in enumerate(chunk):
            meta[r["repo"]] = data.get(f"r{j}")
        time.sleep(0.2)
    return meta


def readme(repo: str) -> tuple[str, str] | None:
    d = gh([f"repos/{repo}/readme"], f"readme:{repo}", allow_404=True)
    if not d:
        return None
    content = d.get("content") or ""
    return d["name"], base64.b64decode(content).decode("utf-8", "replace")


def community(meta: dict | None) -> dict:
    meta = meta or {}
    root = [e["name"].lower() for e in (meta.get("root") or {}).get("entries", [])]
    gh_dir = [e["name"].lower() for e in (meta.get("dotgithub") or {}).get("entries", [])]
    anywhere = root + gh_dir
    has = lambda prefix, names: any(n.startswith(prefix) for n in names)
    spdx = (meta.get("licenseInfo") or {}).get("spdxId") or ""
    license_file = has("license", root) or has("licence", root) or has("copying", root)
    return {
        "license_spdx": spdx or ("unrecognised" if license_file else "none"),
        "file_license": bool(spdx) or license_file,
        "file_contributing": bool(meta.get("contributingGuidelines")) or has("contributing", anywhere),
        "file_code_of_conduct": bool(meta.get("codeOfConduct")) or has("code_of_conduct", anywhere),
        "file_security": bool(meta.get("isSecurityPolicyEnabled")) or has("security.md", anywhere),
        "file_citation_cff": "citation.cff" in root,
        "file_issue_template": bool(meta.get("issueTemplates")) or has("issue_template", anywhere),
        "file_pr_template": bool(meta.get("pullRequestTemplates")) or has("pull_request_template", anywhere),
        "has_homepage": bool(meta.get("homepageUrl")),
        "has_topics": bool((meta.get("repositoryTopics") or {}).get("nodes")),
    }


# --------------------------------------------------------------------------- parse

BADGE_URL = re.compile(
    r"godoc\.org|status\.svg|img\.shields|//badges\.|shields\.io|badgen\.net|badge\.fury\.io|badgers\.space|/badge[\./?\-]|/badges?/|badge\.svg|"
    r"travis-ci\.(org|com)/.*\.svg|codecov\.io/.*\.svg|coveralls\.io|app\.codacy|"
    r"ci\.appveyor\.com/api|circleci\.com/.*\.svg|pepy\.tech|deepwiki\.com/badge|trendshift\.io|"
    r"api\.producthunt|goreportcard\.com|pkg\.go\.dev/badge|colab\.research\.google\.com/assets|"
    r"deploy\.workers\.cloudflare|vercel\.com/button|herokucdn\.com/deploy|play\.google\.com/intl|"
    r"apple\.com/.*badge|get-it-on|readthedocs\.org/projects|awesome\.re|hellogithub\.com", re.I)
NOT_CONTENT_IMG = re.compile(
    r"contrib\.rocks|star-history|starchart|opencollective|sponsor|backer|patreon|buymeacoffee|"
    r"ko-fi|avatars\.githubusercontent|contributors-img|repobeats|stargazers|forkers|visitor", re.I)
VIDEO = re.compile(
    r"youtube\.com/watch|youtu\.be/|youtube\.com/embed|vimeo\.com/\d|asciinema\.org/a/|"
    r"loom\.com/share|\.(mp4|webm|mov)\b|<video\b|bilibili\.com/video|"
    r"^\s*https://github\.com/(user-attachments/assets|[\w.-]+/[\w.-]+/assets)/[\w\-/]+\s*$", re.I | re.M)

# Section keywords, matched against heading text (lower case).
SECTIONS = {
    "install": r"install|installation|\bsetup\b|set up|getting started|get started|download|安装|快速开始",
    "usage": r"usage|quick ?start|getting started|get started|how to (use|run|build)|\bexamples?\b|"
             r"basic use|\btutorial\b|running|\brun\b|\buse\b|\busing\b|使用|快速开始",
    "api_config": r"\bapi\b|configuration|config\b|options|\bflags\b|\bcommands\b|parameters|\bprops\b|settings|(api|command|cli|config\w*) reference",
    "features": r"features?\b|highlights|what (it|you|\w+) (does|can|get)|what (can|does) |capabilities|why\b|功能|特性",
    "architecture": r"architecture|how (it|does it) works?|internals|under the hood|system design|pipeline|架构",
    "requirements": r"requirements?\b|prerequisites|dependencies|compatibility|supported (platforms|versions|devices|hardware|boards)|"
                    r"\bplatforms?\b|bill of materials|\bbom\b|hardware required",
    "roadmap": r"roadmap|\btodo\b|to-do|planned|future (work|plans)",
    "tests": r"\btests?\b|testing",
    "contributing": r"contribut|development\b|developing|hacking|贡献",
    "license": r"licen[sc]|copyright|许可|协议",
    "security": r"security|vulnerab|responsible disclosure",
    "citation": r"citation|\bcite\b|citing|bibtex|reference(s)? paper",
    "benchmark_results": r"benchmark|\bresults?\b|performance|evaluation|leaderboard|model zoo|accuracy",
    "limitations_data": r"limitation|known issues|model card|intended use|out.of.scope|\bbias\b|data ?(source|set|collection|format|structure|statistics|description|card)|provenance|annotation",
    "deploy": r"deploy|self.?host|(run|install|start)\w* .{0,20}docker|^\W*docker\W*$|docker (compose|deployment|installation|setup|image)|in production|hosting",
    "env_vars": r"environment variables?|env(ironment)? (vars|config)|\.env\b",
    "acknowledgements": r"acknowledg|attribution|\bcredits?\b|\bthanks\b|thank you|inspired by|related (work|projects)|致谢",
    "support": r"support|contact|community|help\b|questions|discord|\bfaq\b|troubleshoot|get in touch|联系",
}
# Extra evidence outside headings: (regex, searched in "prose" | "code" | "all").
CONTENT = {
    "requirements": (r"\b(requires?|needs?|make sure to use|works with|compatible with)\s+(an? )?"
                     r"(python|node(\.js)?|java|jdk|go|rust|cuda|torch|pytorch|xcode|android|ios|macos|php|ruby|\.net|unity)\b[^\n]{0,20}?\d|"
                     r"\b(python|node(\.js)?|torch|pytorch)\s*(>=|\d+\.\d+\+| \d+(\.\d+)? or (higher|later|newer))|(^|\n)\W*requirements:\s*(\n|$)", "prose"),
    "roadmap": (r"\b(upcoming |our |the )roadmap\b", "prose"),
    "benchmark_results": (r"(^|\n)\|?[^\n|]*\|[^\n]*\b(FID|rFID|accuracy|mAP|F1|BLEU|WER|PSNR|latency|ops/s|req/s)\b[^\n]*\|", "prose"),
    "install": (r"(^|\n)\s*(\$\s*)?(npm (i|install)|pip3? install|yarn add|pnpm (add|install)|brew install|cargo (add|install)|"
                r"go (get|install)|apt(-get)? install|gem install|composer require|dotnet add|helm install|winget install|"
                r"npx |uvx |docker (run|pull|compose up)|git clone)", "code"),
    "license": (r"licen[sc]ed (under|as)|\b(MIT|Apache[- ]2(\.0)?|GPL[- ]?v?3|AGPL|BSD|MPL)[ -]licen[sc]e|"
                r"(released|distributed|available|published) under (the |a )?[\w .-]{0,30}licen[sc]e|\]\((\./)?LICEN[SC]E(\.md|\.txt)?\)|CC[- ]BY", "prose"),
    "contributing": (r"\]\([^)]*CONTRIBUTING(\.md)?[^)]*\)|(pull requests?|contributions?) (are |is )?(very |always |more than )?welcome", "prose"),
    "citation": (r"@(article|inproceedings|misc|software|book)\s*\{", "all"),
    "security": (r"\]\([^)]*SECURITY\.md[^)]*\)|report (a )?(security )?vulnerabilit", "prose"),
    "tests": (r"(^|\n)\s*(\$\s*)?(npm (run )?test|yarn test|pnpm test|pytest|cargo test|go test|make test|\./gradlew test)", "code"),
    "env_vars": (r"(^|\n)\s*(export )?[A-Z][A-Z0-9]*_[A-Z0-9_]{2,}=|cp \.env|\.env(\.example)?\b", "all"),
    "deploy": (r"(^|\n)\s*(\$\s*)?(docker (run|compose)|docker-compose |kubectl apply|helm install|terraform apply)", "code"),
}


def rst_to_md(text: str) -> str:
    """Rough reStructuredText to Markdown, enough for the measurements."""
    lines, out, i = text.split("\n"), [], 0
    under = re.compile(r"^([=\-~^\"'`*+#:.])\1{2,}\s*$")
    while i < len(lines):
        line = lines[i]
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        m = re.match(r"^\s*\.\. (\|[^|]+\| )?(image|figure)::\s*(\S+)", line)
        if m:
            out.append(f"![image]({m.group(3)})")
        elif re.match(r"^\s*\.\. (code-block|code|sourcecode)::", line) or (line.rstrip().endswith("::") and not line.startswith("..")):
            out.append(line.split("..")[0] if line.lstrip().startswith("..") else line)
            i += 1
            block = []
            while i < len(lines) and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
                if not re.match(r"^\s+:\w+:", lines[i]):
                    block.append(lines[i].strip())
                i += 1
            out += ["```", *[b for b in block if b], "```", ""]
            continue
        elif line.strip() and not under.match(line) and under.match(nxt) and len(nxt.strip()) >= len(line.strip()) - 2:
            out.append("## " + line.strip())
            i += 1
        elif under.match(line):
            pass
        else:
            out.append(re.sub(r"`([^`<]+?)\s*<([^>]+)>`__?", r"[\1](\2)", line))
        i += 1
    return "\n".join(out)


def parse(name: str, raw: str) -> dict:
    text = raw.replace("\r\n", "\n")
    if name.lower().endswith(".rst"):
        text = rst_to_md(text)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    lines = text.split("\n")
    # Separate fenced code from prose, keeping line numbers.
    prose, code_lines, blocks, fence = [], [], [], None
    for line in lines:
        m = re.match(r"^\s*(```+(?=[^`]*$)|~~~+)\s*([\w+-]*)", line)
        if fence is None and m:
            fence = m.group(1)
            blocks.append((len(prose), m.group(2).lower()))
            prose.append("")
            code_lines.append("")
        elif fence is not None and line.strip().startswith(fence):
            fence = None
            prose.append("")
            code_lines.append("")
        elif fence is not None:
            prose.append("")
            code_lines.append(line)
        else:
            prose.append(line)
            code_lines.append("")
    body = "\n".join(prose)
    body_nc = re.sub(r"`[^`\n]*`", " ", body)  # no inline code

    heads = []  # (line, level, text)
    for i, line in enumerate(prose):
        m = re.match(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            heads.append((i, len(m.group(1)), m.group(2)))
        elif i and re.match(r"^(=+|-{3,})\s*$", line) and prose[i - 1].strip() and not re.match(r"^\s*([-*+|>#<!\[]|\d+\.)", prose[i - 1]):
            heads.append((i - 1, 1 if line[0] == "=" else 2, prose[i - 1].strip()))
    for i, line in enumerate(prose):
        m = re.match(r"^\s*(\*\*|__)([^*_]{3,70}?)\1\s*:?\s*$", line)
        if m:
            heads.append((i, 4, m.group(2)))
    for m in re.finditer(r"<h([1-6])[^>]*>(.*?)</h\1>", body, re.S | re.I):
        heads.append((body.count("\n", 0, m.start()), int(m.group(1)), m.group(2)))
    for i, line in enumerate(prose):  # <summary> titles act as headings
        for m in re.finditer(r"<summary[^>]*>(.*?)</summary>", line, re.I):
            heads.append((i, 4, m.group(1)))
    clean = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>|!\[[^\]]*\]\([^)]*\)|\]\([^)]*\)|[\[\]*_`]", " ", s)).strip()
    heads = sorted((i, lv, clean(t)) for i, lv, t in heads)

    # Images: markdown inline, reference style, and HTML.
    refs = {m.group(1).lower(): m.group(2) for m in re.finditer(r"^\s*\[([^\]]+)\]:\s*<?(\S+?)>?(\s|$)", body, re.M)}
    images = []  # (line, url, alt)
    for i, line in enumerate(prose):
        line = re.sub(r"`[^`]*`", " ", line)
        for m in re.finditer(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)", line):
            images.append((i, m.group(2), m.group(1)))
        for m in re.finditer(r"!\[([^\]]*)\]\[([^\]]*)\]", line):
            images.append((i, refs.get((m.group(2) or m.group(1)).lower(), m.group(2)), m.group(1)))
    for m in re.finditer(r"<(img|source)\b[^>]*?\b(?:src|srcset)\s*=\s*[\"']?([^\"'\s>]+)[^>]*>", body_nc, re.I):
        if m.group(1).lower() == "source":
            continue
        alt = re.search(r"\balt\s*=\s*[\"']([^\"']*)", m.group(0), re.I)
        images.append((body_nc.count("\n", 0, m.start()), m.group(2), alt.group(1) if alt else ""))
    images.sort()
    badges = [im for im in images if BADGE_URL.search(im[1])]
    content_imgs = [im for im in images if not BADGE_URL.search(im[1]) and not NOT_CONTENT_IMG.search(im[1] + " " + im[2])]
    return {"text": text, "lines": lines, "prose": prose, "code": "\n".join(code_lines),
            "blocks": blocks, "heads": heads, "images": images, "badges": badges,
            "content_imgs": content_imgs, "body": body, "body_nc": body_nc}


def plain(line: str) -> str:
    s = re.sub(r"!\[[^\]]*\](\([^)]*\)|\[[^\]]*\])", " ", line)
    s = re.sub(r"\[([^\]]*)\](\([^)]*\)|\[[^\]]*\])", r"\1", s)
    s = re.sub(r"<[^>]+>|https?://\S+|^\s*\[[^\]]+\]:.*$|[*_`>#|]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def measure(name: str, raw: str) -> dict:
    p = parse(name, raw)
    prose, heads, n = p["prose"], p["heads"], max(len(p["lines"]), 1)
    pos = lambda i: round(i / n, 3)
    out: dict = {}
    words = len(re.findall(r"[A-Za-z0-9\u00C0-\u024F\u0400-\u04FF'’-]+|[\u3040-\u30ff\u4e00-\u9fff]",
                           " ".join(plain(l) for l in prose)))
    out["words"] = words
    out["headings"] = len(heads)
    out["code_blocks"] = len(p["blocks"]) + len(re.findall(r"<pre\b", p["body"], re.I))
    out["badge_count"] = len(p["badges"])
    out["emoji_headings"] = sum(bool(re.search(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]", t)) for _, _, t in heads)

    def put(feature, line):
        out["has_" + feature] = line is not None
        out["pos_" + feature] = "" if line is None else pos(line)

    put("badges", p["badges"][0][0] if p["badges"] else None)

    # End of the introduction: first section heading that is not the title.
    section_heads = [h for k, h in enumerate(heads) if not (k == 0 and h[0] < 25) and h[1] <= 3 and h[0] > 0]
    intro_end = next((i for i, lv, t in section_heads
                      if any(re.search(rx, t.lower()) for rx in SECTIONS.values()) or i > 30), min(n, 60))
    intro_end = max(intro_end, 8)

    hero = next((im for im in p["content_imgs"]
                 if (im[0] <= intro_end and im[0] < 45)), None)
    put("hero_image", hero[0] if hero else None)

    # One-line description: first real sentence in the introduction.
    desc = None
    for i, line in enumerate(prose[:max(intro_end + 3, 30)]):
        if re.match(r"^\s*(#|[-*+] |\d+\. |\||\[!|<h\d)", line):
            continue
        s = plain(line.lstrip("> "))
        cjk = len(re.findall(r"[\u4e00-\u9fff]", s))
        if (len(s.split()) >= 4 or cjk >= 8) and not re.match(r"(?i)^(english|note|warning|important|\W*$)", s) and s.count(" | ") == 0 and s.count("·") < 2:
            desc = i
            break
    if desc is None:  # many READMEs put the sentence in an <h3> or bold tag under the title
        for i, lv, t in heads[:4]:
            if i < 30 and lv >= 2 and len(t.split()) >= 6:
                desc = i
                break
    put("description", desc)
    store = re.search(r"\]\(\s*https?://(apps\.apple\.com|play\.google\.com/store|f-droid\.org/packages)|href=[\"']https?://(apps\.apple\.com|play\.google\.com/store|f-droid\.org)", p["body_nc"], re.I)

    # Screenshot / GIF / video.
    demo = None
    for i, url, alt in p["content_imgs"]:
        label = (url.rsplit("/", 1)[-1] + " " + alt).lower()
        if re.search(r"\.svg(\?|$)", url) and not re.search(r"demo|screenshot|preview", label):
            continue
        if not re.search(r"demo|screenshot|preview", label) and re.search(
                r"logo|icon|banner|header|wordmark|mascot|avatar|\bqr|wechat|discord|twitter", label):
            continue
        demo = i
        break
    vid_text = "\n".join("" if re.match(r"\s*([-*+] |\d+\. |\|)", l) else l for l in p["body_nc"].split("\n"))
    vid = VIDEO.search(vid_text)
    if vid:
        vline = vid_text.count("\n", 0, vid.start())
        demo = vline if demo is None else min(demo, vline)
    put("visual_demo", demo)
    out["has_video"] = bool(vid)
    out["has_gif"] = any(re.search(r"\.gif(\?|$)", u, re.I) for _, u, _ in p["content_imgs"])
    out["has_animated_svg_hint"] = any(re.search(r"typing-svg|readme-typing|animat[^/]*\.svg|\.svg\?[^ ]*animat", u, re.I) for _, u, _ in p["images"])
    out["has_picture_darklight"] = bool(re.search(r"<picture\b|#gh-(dark|light)-mode-only|prefers-color-scheme", p["body_nc"], re.I))
    out["has_details"] = "<details" in p["body_nc"].lower()

    tables = [m for m in re.finditer(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$", p["body"], re.M)]
    html_t = re.search(r"<table\b", p["body_nc"], re.I)
    table_lines = [p["body"].count("\n", 0, m.start()) for m in tables]
    if html_t:
        table_lines.append(p["body_nc"].count("\n", 0, html_t.start()))
    put("table", min(table_lines) if table_lines else None)

    mer = next((i for i, lang in p["blocks"] if lang == "mermaid"), None)
    out["has_mermaid"] = mer is not None

    for feat, rx in SECTIONS.items():
        hit = next((i for i, lv, t in heads if re.search(rx, t.lower()) and i > (0 if feat not in ("support", "security") else 1)
                    and not (lv == 1 and i < 5)
                    and not (feat == "usage" and re.search(r"test|contribut|develop", t.lower()))), None)
        if feat in CONTENT:
            crx, where = CONTENT[feat]
            hay = {"prose": p["body_nc"], "code": p["code"], "all": p["text"]}[where]
            m = re.search(crx, hay, re.I if feat not in ("env_vars",) else 0)
            if m:
                ln = hay.count("\n", 0, m.start() + 1)
                hit = ln if hit is None else min(hit, ln)
        put(feat, hit)

    if store:
        sl = p["body_nc"].count("\n", 0, store.start())
        if not out["has_install"] or pos(sl) < out["pos_install"]:
            put("install", sl)

    if mer is not None and (not out["has_architecture"] or pos(mer) < out["pos_architecture"]):
        put("architecture", mer)
    arch_img = next((i for i, u, a in p["content_imgs"] if re.search(r"architecture|diagram|workflow|pipeline|flow[-_ ]?chart", u + " " + a, re.I)), None)
    if arch_img is not None and not out["has_architecture"]:
        put("architecture", arch_img)

    # "Quick start / usage": a usage-like heading, or at least one non-install code block with a language.
    if not out["has_usage"]:
        k = next((i for i, lang in p["blocks"] if lang in ("python", "py", "js", "javascript", "ts", "typescript", "go", "rust", "java", "kotlin", "swift", "c", "cpp", "tsx", "jsx")), None)
        put("usage", k)

    # Table of contents.
    toc = next((i for i, lv, t in heads if re.fullmatch(r"\W*(table of contents|contents|toc|目录)\W*", t.lower())), None)
    if toc is None:
        anchors = [i for i, l in enumerate(prose[:int(n * 0.4) + 40]) if re.search(r"\]\(#[^)]+\)|href=[\"']#", l)]
        links = sum(len(re.findall(r"\]\(#[^)]+\)|href=[\"']#", prose[i])) for i in anchors)
        if links >= 4 and (anchors[-1] - anchors[0]) <= links * 3 + 5:
            toc = anchors[0]
    put("toc", toc)
    tr = next((i for i, l in enumerate(prose) if re.search(
        r"README[._-](zh|cn|ja|jp|ko|kr|es|fr|de|pt|ru|tr|hi|ar|it|vi)[\w-]*\.(md|rst)|(简体中文|繁體中文|日本語|한국어)\s*(\]\(|</a>)|"
        r"\[(English|Español|Français|Deutsch|Português|Русский|Türkçe)\]\([^)#]*(readme|i18n|docs)[^)]*\)", l, re.I)), None)
    put("translations", tr)
    return out


# --------------------------------------------------------------------------- report

def summarise(rows: list[dict]) -> dict:
    keys = [k for k in rows[0] if k.startswith(("has_", "file_"))]

    def block(rs):
        n = len(rs)
        med = lambda k: sorted(r[k] for r in rs)[n // 2]
        lic: dict[str, int] = {}
        for r in rs:
            lic[r["license_spdx"]] = lic.get(r["license_spdx"], 0) + 1
        return {
            "n": n,
            "percent": {k: round(100 * sum(bool(r[k]) for r in rs) / n) for k in keys},
            "median": {k: med(k) for k in ("words", "headings", "code_blocks", "badge_count", "emoji_headings", "stars")},
            "median_first_position": {
                k[4:]: sorted(v)[len(v) // 2]
                for k in rs[0] if k.startswith("pos_")
                if (v := [r[k] for r in rs if r[k] != ""])},
            "license_spdx_counts": dict(sorted(lic.items(), key=lambda kv: -kv[1])),
        }

    return {
        "scan_date": dt.date.today().isoformat(),
        "percent_means": "share of READMEs (or repos, for file_*) where the heuristic fired",
        "position_means": "line of first hit divided by README length, 0 = top; median over repos that have it",
        "all": block(rows),
        "by_type": {t: block([r for r in rows if r["type"] == t]) for t in TYPES},
        "by_star_band": {b: block([r for r in rows if r["band"] == b]) for b in BANDS},
    }


def check_view(rows: list[dict], per_type: int, seed: int) -> None:
    rng = random.Random(seed)
    for t in TYPES:
        for r in rng.sample([r for r in rows if r["type"] == t], per_type):
            name, raw = readme(r["repo"])
            p = parse(name, raw)
            flags = [k[4:] for k in r if k.startswith("has_") and r[k]]
            print(f"\n######## {r['repo']} [{t}] {name} lines={len(p['lines'])} words={r['words']} badges={r['badge_count']}")
            print("FIRED:", " ".join(flags))
            print("HEADS:", " | ".join(f"{i}:{h[:40]}" for i, _, h in p["heads"][:45]))
            print("IMGS:", " | ".join(f"{i}:{u[-55:]}({a[:20]})" for i, u, a in p["content_imgs"][:12]))
            print("TOP:")
            for i, l in enumerate(p["lines"][:45]):
                if l.strip() and not BADGE_URL.search(l):
                    print(f"  {i}: {l.strip()[:110]}")
            rx = r"licen[sc]|contribut|\btest|require|prerequisit|roadmap|cite|@article|@misc|acknowledg|thanks|secur|deploy|docker|\.env|support|discord|limitation|benchmark|feature|architect|<video|youtu|user-attachments|readme[._-]\w\w"
            hits = [(i, l) for i, l in enumerate(p["lines"]) if i >= 45 and re.search(rx, l, re.I)]
            print("MATCHES:")
            for i, l in hits[:28]:
                print(f"  {i}: {l.strip()[:100]}")


def main() -> None:
    global CACHE, REFRESH
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=pathlib.Path, default=CACHE)
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--check", type=int, default=0)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    CACHE, REFRESH = a.cache, a.refresh
    CACHE.mkdir(parents=True, exist_ok=True)

    repos = sample()
    meta = repo_meta(repos)
    rows, skipped = [], []
    for k, r in enumerate(repos):
        got = readme(r["repo"])
        if not got or not got[1].strip():
            skipped.append(r["repo"])
            continue
        rows.append({**r, "readme_file": got[0], **measure(*got), **community(meta.get(r["repo"]))})
        if k % 50 == 0:
            print(f"measured {k}/{len(repos)}", file=sys.stderr)

    if a.check:
        check_view(rows, a.check, a.seed)
        return
    with open(HERE / "projects.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary = summarise(rows)
    summary["skipped_no_readme"] = skipped
    (HERE / "projects-summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    print(f"rows={len(rows)} skipped={len(skipped)}")


if __name__ == "__main__":
    main()
