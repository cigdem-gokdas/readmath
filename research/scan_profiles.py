#!/usr/bin/env python3
"""Measure GitHub profile READMEs. Stdlib plus the `gh` CLI (read-only calls).

Writes aggregates only (profiles-summary.json). Raw data stays in --cache,
which must be outside the repository because it holds usernames and README text.

    python3 -I scan_profiles.py --cache /path/outside/repo [--seed 20261226]
"""
import argparse, concurrent.futures as cf, datetime as dt, html, ipaddress
import json, os, pathlib, random, re, socket, ssl, statistics, subprocess, sys
import threading, time, unicodedata, urllib.error, urllib.parse, urllib.request

CURATED_LISTS = ["abhisheknaiidu/awesome-github-profile-readme"]
TARGET = {"curated": 200, "highly_followed": 150, "ordinary": 200}
UA = "Mozilla/5.0 (compatible; readme-research/1.0)"

# ---------- GitHub access ----------

def gh(args, tries=4):
    for attempt in range(tries):
        p = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
        if p.returncode == 0:
            return p.stdout
        err = p.stderr + p.stdout[:500]
        if re.search(r"rate limit|abuse|HTTP 5\d\d|timeout", err, re.I):
            time.sleep(30 * (attempt + 1)); continue
        if '"data"' in p.stdout:  # GraphQL partial errors (renamed or deleted users)
            return p.stdout
        raise RuntimeError(err[:300])
    raise RuntimeError("gh api: gave up")

def cached(path, fn):
    if path.exists():
        return json.loads(path.read_text())
    val = fn()
    path.write_text(json.dumps(val))
    return val

def curated_logins():
    out = []
    for repo in CURATED_LISTS:
        md = gh([f"repos/{repo}/readme", "-H", "Accept: application/vnd.github.raw"])
        body = md.split("## Categories", 1)[-1].split("## Tools", 1)[0]
        out += re.findall(r"https?://github\.com/([A-Za-z0-9-]{1,39})(?=[/)\s\"#?]|$)", body)
    return list(dict.fromkeys(out))

def search_users(q, page, sort=None):
    args = ["-X", "GET", "search/users", "-f", f"q={q}", "-f", "per_page=100", "-f", f"page={page}"]
    if sort:
        args += ["-f", f"sort={sort}", "-f", "order=desc"]
    time.sleep(2.2)  # search API allows 30 requests a minute
    return [u["login"] for u in json.loads(gh(args))["items"]]

def followed_logins():
    out = []
    for page in range(1, 11):
        out += search_users("followers:>1000 type:user", page, "followers")
    return out

def ordinary_logins(rng, pages=60):
    out = []
    ranges = ["0..2", "3..10", "11..50"]
    for i in range(pages):
        day = dt.date(2015, 1, 1) + dt.timedelta(days=rng.randrange(0, 4000))
        q = f"type:user followers:{ranges[i % 3]} repos:>=3 created:{day}..{day + dt.timedelta(days=2)}"
        out += search_users(q, 1)
    return out

FIELDS = """__typename ... on User { login name createdAt followers { totalCount }
 repositories(privacy: PUBLIC) { totalCount }
 profile: repository(name: %s) { isPrivate pushedAt
  a: object(expression: "HEAD:README.md") { ... on Blob { text } }
  b: object(expression: "HEAD:readme.md") { ... on Blob { text } }
  c: object(expression: "HEAD:Readme.md") { ... on Blob { text } } } }"""

def fetch_batch(logins):
    parts = [f"u{i}: repositoryOwner(login: {json.dumps(l)}) {{ {FIELDS % json.dumps(l)} }}"
             for i, l in enumerate(logins)]
    data = json.loads(gh(["graphql", "-f", "query={" + " ".join(parts) + "}"]))["data"]
    out = []
    for i, login in enumerate(logins):
        u = data.get(f"u{i}")
        if not u or u["__typename"] != "User":
            out.append({"login": login, "user": False}); continue
        repo = u.get("profile") or {}
        text = next((repo[k]["text"] for k in "abc" if repo.get(k) and repo[k].get("text")), None)
        out.append({"login": u["login"], "user": True, "name": u.get("name"),
                    "followers": u["followers"]["totalCount"], "repos": u["repositories"]["totalCount"],
                    "pushedAt": repo.get("pushedAt"), "readme": text})
    return out

def collect(group, logins, cache, rng, seen):
    def run():
        pool = [l for l in dict.fromkeys(logins) if l.lower() not in seen]
        rng.shuffle(pool)
        got, users = [], 0
        for i in range(0, len(pool), 25):
            for rec in fetch_batch(pool[i:i + 25]):
                users += rec["user"]
                if rec.get("readme") and rec["readme"].strip():
                    got.append(rec)
            print(group, len(got), "of", users, "users", file=sys.stderr)
            if len(got) >= TARGET[group]:
                break
        return {"records": got, "users_checked": users}
    val = cached(cache / f"group-{group}.json", run)
    seen.update(r["login"].lower() for r in val["records"])
    return val

# ---------- README heuristics ----------

EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
GH_HOSTS = {"github.com", "raw.githubusercontent.com", "user-images.githubusercontent.com",
            "private-user-images.githubusercontent.com", "camo.githubusercontent.com",
            "avatars.githubusercontent.com", "github.githubassets.com"}
COUNTER = re.compile(r"komarev|visit|hits?(?![a-z])|hit-?counter|counter|views|viewcount|getloli|"
                     r"moe-?count|profile-count|seeyou|count\.|/count/|\bcnt\b|page_id", re.I)
BADGE = re.compile(r"shields\.io|badgen\.net|badge\.fury|forthebadge|skillicons\.dev|devicons?[/.@-]|"
                   r"simpleicons|github/explore/[^ ]*topics|icons8|vectorlogo|techstack-generator|go-skill-icons|/badge[./?]|badge\.svg", re.I)
CARDS = {
    "readme_stats": r"github-readme-stats|/api\?username=|/api/top-langs|/api/pin",
    "streak": r"streak-stats|github-readme-streak",
    "trophies": r"profile-trophy|github-trophies",
    "activity_graph": r"activity-graph",
    "summary_or_metrics": r"profile-summary-cards|lowlighter|metrics\.lecoq\.io|gitranks|metrics\.svg|github-metrics|profile-details",
    "typing_svg": r"readme-typing-svg|typing-svg",
    "snake": r"snake[^/]*\.(svg|gif)|contribution-grid",
    "capsule_render": r"capsule-render",
}
SOCIAL = re.compile(r"linkedin\.|twitter\.com|//x\.com|mastodon|bsky\.app|t\.me/|telegram|discord|instagram|"
                    r"youtube|medium\.com|dev\.to|hashnode|stackoverflow|kaggle|orcid|scholar\.google|"
                    r"dribbble|behance|twitch|facebook|reddit|substack|huggingface|zhihu|bilibili|weibo", re.I)
TECH = ("python javascript typescript java kotlin swift rust golang c++ c# php ruby scala haskell elixir dart "
        "flutter react vue angular svelte next.js node django flask fastapi spring rails laravel docker kubernetes "
        "aws azure gcp linux git postgres postgresql mysql mongodb redis tensorflow pytorch pandas numpy html css "
        "tailwind sql terraform graphql unity android ios figma blender matlab julia solidity").split()
TEMPLATE_IDEAS = ["currently working on", "currently learning", "looking to collaborate", "looking for help",
                  "ask me about", "how to reach me", "pronouns", "fun fact"]

def strip_comments(s):
    return re.sub(r"<!--.*?(-->|$)", " ", s, flags=re.S)

def attr(tag, name):
    m = re.search(rf"""(?<![\w-]){name}\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", tag, re.I)
    return None if not m else html.unescape(next(g for g in m.groups() if g is not None))

def images_of(src, login):
    refs = {k.lower(): v for k, v in re.findall(r"^ {0,3}\[([^\]]+)\]:\s*<?([^\s>]+)", src, re.M)}
    out = []
    for alt, url in re.findall(r"!\[((?:[^\[\]]|\[[^\]]*\])*)\]\(\s*<?([^)\s>]+)", src):
        out.append((url, alt.strip()))
    for alt, ref in re.findall(r"!\[([^\]]*)\]\[([^\]]*)\]", src):
        url = refs.get((ref or alt).lower())
        if url:
            out.append((url, alt.strip()))
    for tag in re.findall(r"<img\b[^>]*>", src, re.I | re.S):
        url = attr(tag, "src")
        if url:
            out.append((url, (attr(tag, "alt") or "").strip()))
    extra = []  # <source srcset> variants: checked for links, not counted for alt text
    for tag in re.findall(r"<source\b[^>]*>", src, re.I | re.S):
        s = attr(tag, "srcset")
        if s:
            extra.append((s.split()[0].rstrip(","), None))
    base = f"https://raw.githubusercontent.com/{login}/{login}/HEAD/"
    res = []
    for url, alt in out + extra:
        url = html.unescape(url.strip())
        rel = not re.match(r"^([a-z][a-z0-9+.-]*:|//)", url, re.I)
        if url.startswith("//"):
            url = "https:" + url
        url = re.sub(r"^(https?://github\.com/[^/]+/[^/]+)/blob/", r"\1/raw/", url)
        if rel:
            url = base + urllib.parse.quote(url.lstrip("./").lstrip("/"), safe="/%?=&#:+,;@")
        if url.lower().startswith(("http://", "https://")):
            res.append({"url": url, "alt": alt, "relative": rel})
    return res

def host_of(url):
    try:
        return (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""

def visible_text(src):
    s = re.sub(r"```.*?```", " ", src, flags=re.S)
    s = re.sub(r"<(style|script)\b.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"!\[(?:[^\[\]]|\[[^\]]*\])*\](\([^)]*\)|\[[^\]]*\])", " ", s)
    s = re.sub(r"^ {0,3}\[[^\]]+\]:.*$", " ", s, flags=re.M)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\[([^\]]*)\](\([^)]*\)|\[[^\]]*\])", r"\1", s)
    s = re.sub(r"https?://\S+", " ", s)
    # NFKC folds the "math alphabet" letters some people use as fonts
    return unicodedata.normalize("NFKC", html.unescape(s))

def words(text):
    return re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]|[^\W_\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af][\w'’+#.-]*", text)

def analyse(rec):
    login, raw = rec["login"], rec["readme"]
    src = strip_comments(raw)
    text = visible_text(src)
    w = words(text)
    top = " ".join(w[:80]).lower()
    imgs = images_of(src, login)
    counted = [i for i in imgs if i["alt"] is not None]
    urls = " ".join(i["url"] for i in imgs)
    own = f"/{login}/{login}/".lower()
    ext = [i for i in imgs if not i["relative"] and host_of(i["url"]) not in GH_HOSTS]
    badges = 0
    for i in counted:
        if "skillicons.dev" in i["url"] or "go-skill-icons" in i["url"]:
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(i["url"]).query)
            badges += len((q.get("i") or [""])[0].split(","))
        elif BADGE.search(i["url"]) and not COUNTER.search(i["url"].split("?")[0]):
            badges += 1
    links = re.findall(r"(?<!!)\[(?:!\[[^\]]*\]\([^)]*\)|[^\]])*\]\(\s*<?([^)\s>]+)", src)
    links += [attr(t, "href") or "" for t in re.findall(r"<a\b[^>]*>", src, re.I | re.S)]
    links += re.findall(r"^ {0,3}\[[^\]]+\]:\s*(\S+)", src, re.M)
    links += re.findall(r"(?<![(\"'=<\[])\bhttps?://[^\s)<>\"'\]]+", src)
    img_urls = {i["url"] for i in imgs}
    links = {l for l in links if l and l not in img_urls}
    repos = set()
    for l in links:
        m = re.match(r"https?://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+)", l, re.I)
        if m and m[1].lower() not in ("sponsors", "users", "orgs", "apps", "marketplace") \
                and m[2].lower().removesuffix(".git") != m[1].lower() \
                and not re.search(r"readme-stats|github-stats|streak|trophy|typing-svg|capsule-render|skill-icons|activity-graph", m[2], re.I):
            repos.add((m[1] + "/" + m[2]).lower())
    labelled = re.findall(r"\[((?:!\[[^\]]*\]\([^)]*\)|[^\]])*)\]\(\s*<?([^)\s>]+)", src)
    labelled += [(inner, attr("<a " + a + ">", "href") or "")
                 for a, inner in re.findall(r"<a\b([^>]*)>(.*?)</a>", src, re.I | re.S)]
    contact = any(l.startswith("mailto:") or SOCIAL.search(l) for l in links) \
        or any(re.match(r"https?://", u) and host_of(u) not in GH_HOSTS and
               re.search(r"web ?site|portfolio|blog|e-?mail|contact|homepage|my site|personal site|resume|\bcv\b", label + " " + u, re.I)
               for label, u in labelled) \
        or bool(re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", text, re.I))
    name_tokens = [t.lower() for t in re.findall(r"\w{3,}", rec.get("name") or "")] + [login.lower()]
    names_self = any(re.search(rf"(?<!\w){re.escape(t)}(?!\w)", top) for t in name_tokens) \
        or bool(re.search(r"\b(my name is|i am [a-z]{3,},|i'm [a-z]{3,},)", top.replace("’", "'")))
    role = bool(re.search(r"\b(developer|engineer|student|researcher|designer|founder|scientist|maintainer|programmer|"
                          r"professor|lecturer|architect|consultant|analyst|freelancer|hacker|creator|writer|teacher|"
                          r"cto|ceo|phd|dev|enthusiast|author)s?\b|开发|工程师|学生|개발자", top))
    early = " ".join(text.split()[:200]).lower().replace("’", "'")
    now = bool(re.search(r"\b(currently|working (on|at|as|with|for)|i work|i maintain|i'?m building|i'?m (at|a|an) |"
                         r"founder of|maintainer of|studying)\b|\b(engineer|developer|student|researcher|scientist|"
                         r"designer|founder|lead|professor|lecturer|manager|fellow|staff|ceo|cto)\b[^.|\n]{0,20}?"
                         r"(\bat\b|\bof\b|@)", early))
    heads = re.findall(r"^ {0,3}#{1,6}\s+(.*)$", src, re.M) + re.findall(r"<h[1-6][^>]*>(.*?)</h[1-6]>", src, re.I | re.S)
    low = text.lower()
    tech_hits = {t for t in TECH if re.search(rf"(?<![\w+#.]){re.escape(t)}(?![\w+#])", low)}
    vis_lines = [l.strip().lower() for l in src.splitlines()]
    unfilled = sum(1 for l in vis_lines if any(k in l for k in TEMPLATE_IDEAS) and re.search(r"(\.\.\.|…|:)\s*$", l)
                   and re.match(r"[-*]\s*\W", l))
    cards = {k: bool(re.search(p, urls, re.I)) for k, p in CARDS.items()}
    cards["view_counter"] = any(COUNTER.search(i["url"].split("?")[0]) or "page_id=" in i["url"] for i in ext)
    anim = bool(re.search(r"\.gif(\?|#|$| )|giphy|readme-typing-svg|typing-svg|animation=|snake", urls, re.I))
    lines_top = text.strip().lower()[:200]
    return {
        "words": len(w),
        "names_self_top": names_self,
        "role_line_top": role,
        "who_i_am_top": names_self or role,
        "current_work": now,
        "repo_links": len(repos),
        "any_repo_link": bool(repos),
        "contact_link": contact,
        "tech_text_3plus": len(tech_hits) >= 3,
        "badge_icons": badges,
        "badge_wall_8plus": badges >= 8,
        **{"card_" + k: v for k, v in cards.items()},
        "uses_public_readme_stats_host": "//github-readme-stats.vercel.app" in urls,
        "any_third_party_card": any(v for k, v in cards.items() if k != "capsule_render"),
        "images": len(counted),
        "ext_image_hosts": len({host_of(i["url"]) for i in ext}),
        "images_missing_alt": sum(1 for i in counted if not i["alt"]),
        "self_hosted_svg": any(re.search(r"\.svg(\?|#|$)", i["url"], re.I) and
                               (i["relative"] or (own in i["url"].lower() and host_of(i["url"]) in GH_HOSTS)) for i in imgs),
        "dark_light": bool(re.search(r"prefers-color-scheme|#gh-(dark|light)-mode-only", src, re.I)),
        "animated_image": anim,
        "details_summary": bool(re.search(r"<details\b", src, re.I)),
        "emoji_heading": any(EMOJI.search(h) or re.search(r":[a-z_]+:", h) for h in heads),
        "greeting_opening": bool(re.search(r"(\bhi\b|\bhello\b|\bhey\b|👋|welcome to my)", lines_top + " " +
                                           " ".join(a["alt"] for a in counted[:2]).lower())),
        "template_comment_left": bool(re.search(r"<!--.*?(special.{0,10}repository|Here are some ideas).*?(-->|$)", raw, re.S)),
        "template_visible_unfilled": unfilled >= 2,
        "no_visible_text": len(w) < 5,
    }, imgs

# ---------- content: what does the README add beyond the profile page? ----------

PROFILE_FIELDS = """login name bio company location websiteUrl
 socialAccounts(first: 4) { nodes { url } }
 pinnedItems(first: 6) { nodes { ... on Repository { nameWithOwner } } }"""

def fetch_profiles(logins):
    out = {}
    for i in range(0, len(logins), 40):
        q = "{" + " ".join(f"u{j}: user(login: {json.dumps(l)}) {{ {PROFILE_FIELDS} }}"
                           for j, l in enumerate(logins[i:i + 40])) + "}"
        data = json.loads(gh(["graphql", "-f", "query=" + q]))["data"]
        out.update({u["login"].lower(): u for u in data.values() if u})
    return out

# B: things the profile page does not show. Keyword heuristics, mostly English with some
# Portuguese, Spanish, Turkish and Chinese. Matched against visible text, so text drawn
# inside images is missed.
PERSONAL = {
    "own_words_intro": r"\b(i am|i'm|im a|my name is|about me|who am i|sou |soy |ben )|我是",
    "role_and_employer": r"\b(engineer|developer|designer|manager|consultant|architect|analyst|founder|freelancer|professor|lecturer|scientist|researcher|lead|intern|teacher|cto|ceo)\b[^.\n]{0,60}?(\bat\b|@|\bfor\b|\bwith\b)|\b(i work|working|currently) (at|for)\b",
    "what_i_do_there": r"\b(i (lead|build|develop|design|maintain|manage|run|create|teach|write|work on)|responsible for|my work focus|focus(ed|ing)? on|speciali[sz]|my job)",
    "current_focus": r"\b(currently (working|building|developing|focus|exploring|doing)|working on|now building|i'?m building|recently[, ]+i|these days)\b|atualmente|actualmente|正在",
    "learning": r"\b(learning|studying up|deepening|exploring)\b|aprend|学习",
    "education": r"\b(student|university|college|b\.?sc|m\.?sc|b\.?tech|phd|ph\.d|degree|graduate[ds]?|bootcamp|major|thesis|studying at)\b|universidad|faculdade|estudante|estudiante|大学|üniversite",
    "experience": r"(\d+\+? (years?|yrs)|\bpreviously\b|\bformerly\b|\bex[- ]|\bexperience\b|\bworked (at|for|on|with)\b|\bi'?ve (worked|shipped|built)\b)",
    "work_outside_github": r"\b(client|freelance|consult|my (company|startup|agency|studio|product|app|apps|products|channel|newsletter|podcast|shop)|proprietary|private (project|repo)|saas|play store|app store)\b",
    "story": r"\b(my journey|started (coding|programming|out|as)|got into|fell in love|since (19|20)\d\d|transition(ed)? (from|to|into)|career change|before (becoming|that|i)|grew up|i began)\b",
    "motivation": r"\b(passionate about|i (love|enjoy|like) (to |building|creating|solving|making|helping|teaching|turning|working)|my (goal|mission)|i believe|motivated by|driven by)",
    "interests": r"\b(interest(s|ed in)?|research (area|interest|focus|question)|fascinated|curious about|enthusiast|obsessed with)\b|研究方向|兴趣",
    "results_awards": r"\b(award|winner|won\b|prize|medal|finalist|hackathon|ranked|top \d|patent|scholarship|certified|certification)\b|\d[\d,.]*\s?[km]?\+? (users|downloads|students|subscribers|customers|readers)|专利|竞赛",
    "talks_writing_teaching": r"\b(blog|article|post(s)?\b|talk(s)?\b|speaker|conference|publication|paper(s)?\b|preprint|book|author|course|tutorial|workshop|teach|lecture|youtube|video|podcast|newsletter|i write)\b|论文|博客",
    "communities_volunteering": r"\b(community|communities|organi[sz]er|co-?chair|ambassador|mentor|volunteer|meetup|member of|chapter|gdg|google developer|mvp|steering|working group)\b|社区",
    "collaboration": r"\b(collaborat|open to (help|contribut|pair)|how i work|help(ing)? (with|others)|looking for help|pull requests? (are )?welcome|pair program|async)",
    "ask_me_about": r"\bask me\b|talk to me about|reach out (to me )?(about|for|if)",
    "wants_next": r"\b(open to|looking for (a |an |new )?(job|role|opportunit|position|work|internship)|available for|hire me|seeking|aspiring|my goal is to (become|work)|for freelance)|busca de|oportunidade|招募",
    "spoken_languages": r"\b(i speak|speaks?\b[^.\n]{0,30}(english|spanish|french|german|chinese|japanese|turkish|arabic|hindi|portuguese)|native speaker|fluent in (english|spanish|french|german)|mother tongue|je parle)",
    "life_outside_code": r"\b(hobb|outside (of )?(code|coding|work|tech)|in my (free|spare) time|when i'?m not|play(ing)? (chess|guitar|piano|games|football|music|video)|chess|guitar|music|gaming|gamer|reading|books?\b[^.\n]{0,20}(read|love)|anime|hiking|cycling|photograph|cooking|coffee|football|travel|dogs?\b|cats?\b)",
    "values_quotes": r"\b(i believe|my motto|motto|philosophy|i value|principle)\b|^\s*>?\s*[\"“][^\"”\n]{20,}[\"”]",
    "fun_facts": r"\bfun fact\b|\bfunfact\b|random fact",
    "tools_in_context": r"\b(i (use|used|reach for|prefer|work with|build with)|my (setup|editor|daily driver)|daily:)",
    "support_sponsor": r"\b(sponsor|buy me a coffee|donat|ko-?fi|patreon|support (me|my))|打赏",
}

def visible_without_placeholders(src):
    text = visible_text(src).replace("’", "'")
    return "\n".join(l for l in text.splitlines() if not re.search(r"(\.\.\.|…)\s*$", l.strip()))

def norm_url(u):
    return re.sub(r"^(https?://)?(www\.)?", "", (u or "").strip().lower()).split("?")[0].rstrip("/")

# A: things the profile page already shows
def duplicate_flags(src, imgs, profile, login):
    urls = " ".join(i["url"] for i in imgs).lower()
    text = visible_without_placeholders(src).lower()
    links = {norm_url(u) for u in re.findall(r"https?://[^\s)<>\"'\]]+", src)}
    pins = {n["nameWithOwner"].lower() for n in profile.get("pinnedItems", {}).get("nodes", []) if n}
    repos = {m.lower().removesuffix(".git") for m in re.findall(r"github\.com/([\w.-]+/[\w.-]+)", src, re.I)}
    own = [profile.get("websiteUrl")] + [n["url"] for n in profile.get("socialAccounts", {}).get("nodes", [])]
    company = (profile.get("company") or "").lower().strip(" @")
    place = (profile.get("location") or "").lower().split(",")[0].strip()
    return {
        "contribution_graph_or_snake": bool(re.search(r"activity-graph|snake[^/ ]*\.(svg|gif)|contribution-grid|ghchart|"
                                                      r"contribution.{0,3}(graph|calendar|skyline)|isocalendar|3d-contrib", urls + " " + text)),
        "stats_streak_trophy_cards": bool(re.search(r"github-readme-stats|github-stats|/api\?username=|streak-stats|github-readme-streak|"
                                                    r"profile-trophy|profile-summary-cards|metrics\.lecoq|github-metrics|profile-details", urls)),
        "language_share_card": bool(re.search(r"top-langs|most-commit-language|repos-per-language", urls)),
        "follower_or_star_count": bool(re.search(r"shields\.io/github/(followers|stars/[^/?]+[?\s]|stars/[^/?]+$)", urls)
                                       or re.search(r"\b[\d,]+ followers\b", text)),
        "pinned_repo_repeated": bool(pins & repos) or any("/api/pin" in i["url"] and
                                  any(p.split("/")[1] in i["url"].lower() for p in pins) for i in imgs),
        "profile_link_repeated": any(norm_url(u) in links for u in own if u),
        "company_repeated": len(company) > 2 and company in text,
        "location_repeated": len(place) > 2 and bool(re.search(rf"(?<!\w){re.escape(place)}(?!\w)", text)),
        "bio_repeated": len(profile.get("bio") or "") > 20 and
                        " ".join((profile["bio"]).lower().split())[:40] in " ".join(text.split()),
    }

# cards and graphs: a whole block that only shows what the page shows
HARD_DUP = re.compile(r"activity-graph|snake[^/ ]*\.(svg|gif)|contribution-grid|github-readme-stats|github-stats|/api\?username=|"
                      r"/api/top-langs|/api/pin|streak-stats|github-readme-streak|profile-trophy|profile-summary-cards|"
                      r"metrics\.lecoq|github-metrics|shields\.io/github/(followers|stars)", re.I)

def blocks_of(src):
    s = re.sub(r"(?i)</(p|div|table|details|ul|ol|h[1-6])>|<h[1-6][^>]*>|<br\s*/?>\s*<br\s*/?>", "\n\n", src)
    s = re.sub(r"(?m)^(#{1,6} )", r"\n\n\1", s)
    out, head = [], ""
    for b in re.split(r"\n\s*\n", s):
        if not re.sub(r"<(?!img)[^>]*>|[-*_]{3,}|&nbsp;|\s", "", b):
            continue
        if re.fullmatch(r"\s*#{1,6} [^\n]*", b):
            head = b
            continue
        out.append(head + "\n" + b)
        head = ""
    return out

def block_kind(block, profile, login):
    imgs = images_of(block, login)
    text = visible_without_placeholders(block).lower()
    if any(re.search(p, text, re.I | re.M) for k, p in PERSONAL.items() if k != "support_sponsor"):
        return "personal"
    if any(HARD_DUP.search(i["url"]) for i in imgs):
        return "duplicate"
    if sum(bool(BADGE.search(i["url"])) for i in imgs) >= 3:
        return "badges"
    d = duplicate_flags(block, imgs, profile, login)
    if len(words(text)) <= 25 and (d["profile_link_repeated"] or d["pinned_repo_repeated"]):
        return "duplicate"
    return "other"

def content_of(rec, profile):
    src = strip_comments(rec["readme"])
    text = visible_without_placeholders(src).lower()
    b = {k: bool(re.search(p, text, re.I | re.M)) for k, p in PERSONAL.items()}
    a = duplicate_flags(src, images_of(src, rec["login"]), profile, rec["login"])
    kinds = [block_kind(x, profile, rec["login"]) for x in blocks_of(src)]
    return a, b, kinds

def content_summary(rows):
    n = len(rows)
    cards = ("contribution_graph_or_snake", "stats_streak_trophy_cards", "language_share_card", "follower_or_star_count")
    total = sum(len(k) for _, _, k in rows)
    count = lambda name: sum(k.count(name) for _, _, k in rows)
    real = lambda b: sum(v for k, v in b.items() if k not in ("own_words_intro", "support_sponsor"))
    return {
        "n": n,
        "already_on_page_pct": {k: pct(sum(a[k] for a, _, _ in rows), n) for k in rows[0][0]},
        "not_on_page_pct": {k: pct(sum(b[k] for _, b, _ in rows), n) for k in rows[0][1]},
        "any_repeat_pct": pct(sum(any(a.values()) for a, _, _ in rows), n),
        "any_card_or_graph_pct": pct(sum(any(a[k] for k in cards) for a, _, _ in rows), n),
        "only_repeat_no_personal_pct": pct(sum(any(a.values()) and not any(b.values()) for a, b, _ in rows), n),
        "no_personal_content_pct": pct(sum(not any(b.values()) for _, b, _ in rows), n),
        "personal_categories_median": statistics.median(sum(b.values()) for _, b, _ in rows),
        "fewer_than_2_personal_beyond_intro_pct": pct(sum(real(b) < 2 for _, b, _ in rows), n),
        "blocks": total,
        "block_share_pct": {k: pct(count(k), total) for k in ("personal", "duplicate", "badges", "other")},
    }

# ---------- is it used like a CV? ----------

YEARS = r"(?:19|20)\d\d(?:[./]\d\d)?\s*(?:[-–—~]|\bto\b)\s*(?:(?:[a-z]{3,9}\.?\s+)?(?:19|20)\d\d|present|now|current|至今)"

def cv_flags(rec):
    src = strip_comments(rec["readme"])
    text = visible_without_placeholders(src)
    low = text.lower()
    heads = " | ".join(visible_text(h).lower() for h in re.findall(r"(?m)^ {0,3}#{1,6}\s+(.*)$", src)
                       + [visible_text("".join(x)).lower() for x in
                          re.findall(r"(?is)<h[1-6][^>]*>(.*?)</h[1-6]>|<summary[^>]*>(.*?)</summary>", src)])
    ranges = sum(bool(re.search(YEARS, l)) for l in low.splitlines())
    exp_head = bool(re.search(r"experience|work history|career|employment|经历", heads))
    edu_head = bool(re.search(r"education|academic background|qualification|教育", heads))
    m = analyse(rec)[0]
    b = {k: bool(re.search(p, text, re.I | re.M)) for k, p in PERSONAL.items()}
    dated = ranges >= 2
    return {
        "cv_like": dated or (exp_head and edu_head),
        "dated_job_or_study_list": dated,
        "experience_or_education_heading": exp_head or edu_head,
        "role_in_first_40_words": bool(re.search(r"\b(developer|engineer|student|researcher|designer|founder|scientist|maintainer|"
                                                 r"professor|lecturer|manager|architect|analyst|consultant|freelancer|cto|ceo)\b",
                                                 " ".join(words(text)[:40]).lower())),
        "school_named": bool(re.search(r"\b(university|universit[äéà]\w*|universidad\w*|college|institute of|polytechnic|school of)\b|大学|üniversite", low)),
        "awards_or_numbers": b["results_awards"],
        "says_current_work_or_learning": b["current_focus"] or b["learning"],
        "interests": b["interests"],
        "hobbies_or_life": b["life_outside_code"],
        "tools": m["badge_icons"] >= 3 or m["tech_text_3plus"],
        "contact": m["contact_link"],
        "first_person": bool(re.search(r"\b(i|i'm|i've|my|me)\b", low)),
    }

# order of blocks in READMEs with plenty of personal content and no stat cards or graphs
ORDERED = {"intro": "own_words_intro", "role": "role_and_employer", "what_i_do": "what_i_do_there",
           "current": "current_focus", "learning": "learning", "education": "education", "experience": "experience",
           "interests": "interests", "writing_talks_teaching": "talks_writing_teaching",
           "communities": "communities_volunteering", "collaboration": "collaboration",
           "life": "life_outside_code", "motivation": "motivation"}

def good_personal(rec, a, b):
    cards = ("contribution_graph_or_snake", "stats_streak_trophy_cards", "language_share_card", "follower_or_star_count")
    if sum(v for k, v in b.items() if k not in ("own_words_intro", "support_sponsor")) < 4 or any(a[k] for k in cards):
        return None
    text = visible_without_placeholders(strip_comments(rec["readme"]))
    pos = {}
    for name, key in ORDERED.items():
        m = re.search(PERSONAL[key], text, re.I | re.M)
        if m:
            pos[name] = m.start() / max(len(text), 1)
    return {"words": len(words(text)), "pos": pos}

def good_summary(rows):
    n = len(rows)
    w = sorted(r["words"] for r in rows)
    cats = {}
    for name in ORDERED:
        where = [r["pos"][name] for r in rows if name in r["pos"]]
        cats[name] = {"present_pct": pct(len(where), n),
                      "median_position_0_top_1_end": round(statistics.median(where), 2) if where else None}
    return {"n": n, "words_median": statistics.median(w), "words_p25": w[n // 4], "words_p75": w[3 * n // 4],
            "categories": dict(sorted(cats.items(), key=lambda kv: -kv[1]["present_pct"]))}

# ---------- broken images ----------

def public_host(url):
    h = host_of(url)
    if not h:
        return False
    try:
        return all(ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(h, None))
    except (OSError, ValueError, UnicodeError):
        return None  # does not resolve

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # never follow into a private address or a view counter
        if not newurl.lower().startswith(("http://", "https://")) or not public_host(newurl) \
                or COUNTER.search(newurl.split("?")[0]):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)

_locks, _guard = {}, threading.Lock()

def tls_context():
    """Some python.org installs ship without root certificates; use the system bundle then."""
    ctx = ssl.create_default_context()
    if not ctx.cert_store_stats()["x509_ca"] and os.path.exists("/etc/ssl/cert.pem"):
        ctx.load_verify_locations("/etc/ssl/cert.pem")
    return ctx

TLS = tls_context()

def check_url(url):
    h = host_of(url)
    with _guard:
        lock = _locks.setdefault(h, threading.Lock())
    with lock:
        time.sleep(0.4)
        ok = public_host(url)
        if ok is None:
            return "dns_error"
        if not ok:
            return "skipped_private"
        try:
            url = urllib.parse.quote(url.split("#")[0], safe=":/?=&%+,;@!$'()*[]~-._")
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/*,*/*"})
            with urllib.request.build_opener(SafeRedirect, urllib.request.HTTPSHandler(context=TLS)).open(req, timeout=20) as r:
                ctype = (r.headers.get("Content-Type") or "").lower()
                body = r.read(30000)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                return "rate_limited"
            return "redirect_not_followed" if 300 <= e.code < 400 else f"http_{e.code // 100}xx"
        except (socket.timeout, TimeoutError):
            return "timeout"
        except urllib.error.URLError as e:
            if isinstance(e.reason, ssl.SSLCertVerificationError):
                return "tls_error"
            return "timeout" if "timed out" in str(e.reason) else "connection_error"
        except Exception:
            return "other_error"
    if ctype.startswith(("image/", "video/")) or (ctype.startswith(("application/octet", "text/xml", "application/xml", "text/plain")) and
                                                  (b"<svg" in body or body[:4] in (b"\x89PNG", b"GIF8") or body[:2] == b"\xff\xd8")):
        if b"<svg" in body and re.search(rb"Something went wrong|Could not (fetch|resolve)|rate limit exceeded|"
                                         rb"Failed to fetch|PATs are exhausted|Maximum retries", body, re.I):
            return "error_card"
        return "ok"
    return "not_an_image"

BROKEN = {"tls_error", "dns_error", "connection_error", "http_4xx", "http_5xx", "not_an_image", "error_card", "other_error"}
INCONCLUSIVE = {"rate_limited", "skipped_private", "redirect_not_followed", "timeout"}

def checkable(url):
    return host_of(url) not in ("", "camo.githubusercontent.com") and not COUNTER.search(url.split("?")[0]) \
        and "page_id=" not in url

# ---------- aggregate ----------

def pct(n, d):
    return round(100 * n / d, 1) if d else None

def aggregate(rows):
    n, out = len(rows), {"n": len(rows)}
    for k in rows[0]:
        vals = [r[k] for r in rows]
        if isinstance(vals[0], bool):
            out[k + "_pct"] = pct(sum(vals), n)
        else:
            s = sorted(vals)
            out[k] = {"median": statistics.median(s), "p25": s[n // 4], "p75": s[3 * n // 4], "p90": s[int(n * .9)]}
    ti, tm = sum(r["images"] for r in rows), sum(r["images_missing_alt"] for r in rows)
    out["alt_missing_share_of_all_images_pct"] = pct(tm, ti)
    with_img = [r for r in rows if r["images"]]
    out["profiles_with_images_pct"] = pct(len(with_img), n)
    out["of_those_any_image_missing_alt_pct"] = pct(sum(r["images_missing_alt"] > 0 for r in with_img), len(with_img))
    for lo, hi in ((0, 0), (1, 50), (51, 150), (151, 400), (401, 10**9)):
        out[f"words_{lo}_{hi if hi < 10**9 else 'up'}_pct"] = pct(sum(lo <= r["words"] <= hi for r in rows), n)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True, type=pathlib.Path)
    ap.add_argument("--seed", type=int, default=20261226)
    ap.add_argument("--max-urls", type=int, default=900)
    args = ap.parse_args()
    here = pathlib.Path(__file__).resolve().parent
    cache = args.cache.resolve()
    if here.parent in (cache, *cache.parents):
        sys.exit("--cache must be outside the repository (it holds usernames)")
    cache.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    sources = {
        "curated": lambda: cached(cache / "logins-curated.json", curated_logins),
        "highly_followed": lambda: cached(cache / "logins-followed.json", followed_logins),
        "ordinary": lambda: cached(cache / "logins-ordinary.json", lambda: ordinary_logins(random.Random(args.seed))),
    }
    seen, groups = set(), {}
    for g, src in sources.items():
        groups[g] = collect(g, src(), cache, random.Random(args.seed), seen)

    rows, urls_by_group, per_profile = {}, {}, []
    for g, data in groups.items():
        rows[g] = []
        for rec in data["records"]:
            m, imgs = analyse(rec)
            rows[g].append(m)
            u = [i["url"] for i in imgs if checkable(i["url"])]
            urls_by_group.setdefault(g, {}).update(dict.fromkeys(u))
            per_profile.append({"group": g, "login": rec["login"], "metrics": m, "urls": u})

    # equal random sample of distinct image URLs from every group
    sample = []
    for g, u in urls_by_group.items():
        u = list(u)
        rng.shuffle(u)
        sample += u[: args.max_urls // len(urls_by_group)]
    sample = list(dict.fromkeys(sample))

    def check_all():
        with cf.ThreadPoolExecutor(12) as ex:
            return dict(zip(sample, ex.map(check_url, sample)))
    status = cached(cache / "url-status.json", check_all)
    good = sum(s == "ok" for s in status.values())
    if good < len(status) / 4:
        sys.exit("fewer than 1 in 4 image URLs loaded: check the network or certificates, then delete url-status.json")
    cached_checked_at = dt.date.fromtimestamp((cache / "url-status.json").stat().st_mtime).isoformat()
    (cache / "per-profile.json").write_text(json.dumps(per_profile))

    def url_stats(urls):
        st = [status[u] for u in urls if u in status]
        dec = [s for s in st if s not in INCONCLUSIVE]
        third = [status[u] for u in urls if u in status and host_of(u) not in GH_HOSTS and status[u] not in INCONCLUSIVE]
        return {"checked": len(st), "conclusive": len(dec), "broken_pct": pct(sum(s in BROKEN for s in dec), len(dec)),
                "broken_pct_without_public_readme_stats_host": pct(
                    sum(status[u] in BROKEN for u in urls if u in status and status[u] not in INCONCLUSIVE
                        and host_of(u) != "github-readme-stats.vercel.app"),
                    sum(1 for u in urls if u in status and status[u] not in INCONCLUSIVE
                        and host_of(u) != "github-readme-stats.vercel.app")),
                "third_party_conclusive": len(third), "third_party_broken_pct": pct(sum(s in BROKEN for s in third), len(third)),
                "outcomes": {k: st.count(k) for k in sorted(set(st))}}

    out = {"date": dt.date.today().isoformat(), "seed": args.seed, "url_check_date": cached_checked_at, "groups": {}}
    for g in rows:
        a = aggregate(rows[g])
        a["users_checked_to_reach_n"] = groups[g]["users_checked"]
        a["share_of_checked_users_with_profile_readme_pct"] = pct(a["n"], groups[g]["users_checked"])
        a["image_links"] = url_stats(urls_by_group[g])
        mine = [p for p in per_profile if p["group"] == g]
        withc = [p for p in mine if any(u in status and status[u] not in INCONCLUSIVE for u in p["urls"])]
        a["profiles_with_a_broken_image_pct_lower_bound"] = pct(
            sum(any(status.get(u) in BROKEN for u in p["urls"]) for p in withc), len(withc))
        a["profiles_with_a_broken_image_without_public_readme_stats_pct_lower_bound"] = pct(sum(
            any(status.get(u) in BROKEN and host_of(u) != "github-readme-stats.vercel.app" for u in p["urls"])
            for p in withc), len(withc))
        out["groups"][g] = a
    # content: compare each README with what that account's profile page already shows
    profiles = cached(cache / "profile-fields.json",
                      lambda: fetch_profiles([r["login"] for d in groups.values() for r in d["records"]]))
    content = {g: [content_of(r, profiles.get(r["login"].lower(), {})) for r in d["records"]]
               for g, d in groups.items()}
    content["all"] = [x for rows_ in list(content.values()) for x in rows_]
    out["content"] = {g: content_summary(v) for g, v in content.items()}
    cv = {g: [cv_flags(r) for r in d["records"]] for g, d in groups.items()}
    cv["all"] = [x for rows_ in list(cv.values()) for x in rows_]
    out["cv_like"] = {g: {"n": len(v), **{k + "_pct": pct(sum(r[k] for r in v), len(v)) for k in v[0]}}
                      for g, v in cv.items()}
    good = {g: [x for x in (good_personal(r, *content_of(r, profiles.get(r["login"].lower(), {}))[:2])
                            for r in d["records"]) if x] for g, d in groups.items()}
    good["all"] = [x for rows_ in list(good.values()) for x in rows_]
    out["good_personal"] = {g: good_summary(v) for g, v in good.items()}
    vals = list(profiles.values())
    out["profile_fields_filled_pct"] = {
        **{k: pct(sum(bool(u.get(k)) for u in vals), len(vals)) for k in ("bio", "company", "location", "websiteUrl")},
        "social_accounts": pct(sum(bool(u["socialAccounts"]["nodes"]) for u in vals), len(vals)),
        "pinned_items": pct(sum(bool(u["pinnedItems"]["nodes"]) for u in vals), len(vals))}
    out["all"] = aggregate([m for g in rows for m in rows[g]])
    out["all"]["image_links"] = url_stats(sample)

    hosts = {}
    for u in sample:
        if status[u] not in INCONCLUSIVE:
            h = host_of(u)
            hosts.setdefault(h, [0, 0])
            hosts[h][0] += 1
            hosts[h][1] += status[u] in BROKEN
    # publish a host only if 5+ different profiles use it, so personal domains never appear
    users_of = {}
    for p in per_profile:
        for u in p["urls"]:
            users_of.setdefault(host_of(u), set()).add(p["login"])
    out["broken_by_host"] = {h: {"checked": c, "broken": b, "broken_pct": pct(b, c)}
                             for h, (c, b) in sorted(hosts.items(), key=lambda x: -x[1][0])
                             if c >= 8 and len(users_of[h]) >= 5}
    (here / "profiles-summary.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
