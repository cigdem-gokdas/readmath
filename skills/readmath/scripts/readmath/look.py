"""Look before drawing: facts about a person's PUBLIC GitHub account and about a project checkout.

Everything read here is untrusted data. Nothing is executed, and secret files (.env) are never opened.
"""
import base64, datetime as dt, json, os, re, shutil, ssl, subprocess, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from html import unescape
from pathlib import Path


class LookError(Exception):
    pass


class RateLimited(LookError):
    pass


class Missing(LookError):
    pass


# ---------------------------------------------------------------- GitHub

def urlopen(req, timeout=30):
    """urlopen that also works where Python ships without certificates (python.org builds on macOS). Always verifies."""
    ctx = ssl.create_default_context()
    if not ctx.get_ca_certs():
        for f in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
            if os.path.exists(f): ctx.load_verify_locations(f); break
    return urllib.request.urlopen(req, timeout=timeout, context=ctx)


class GitHub:
    """`gh api` when it is logged in, else https. GET only, plus one read-only GraphQL query."""

    def __init__(self):
        self.gh = bool(shutil.which("gh")) and subprocess.run(["gh", "auth", "status"], capture_output=True).returncode == 0
        self.token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        self.authed = self.gh or bool(self.token)

    def _limit(self, reset=""):
        when = f" It resets at {dt.datetime.fromtimestamp(int(reset)):%H:%M}." if str(reset).isdigit() else ""
        hint = "" if self.authed else " Run `gh auth login` or set GITHUB_TOKEN (5000 requests an hour instead of 60)."
        raise RateLimited("GitHub rate limit reached." + when + hint)

    def get(self, path, data=None):
        if self.gh:
            cmd = ["gh", "api", path] + (["--input", "-"] if data else [])
            r = subprocess.run(cmd, capture_output=True, text=True, input=json.dumps(data) if data else None, timeout=60)
            if r.returncode:
                msg = (r.stderr or r.stdout).strip()
                if "rate limit" in msg.lower(): self._limit()
                raise (Missing if "404" in msg else LookError)(f"{path}: {msg[:200]}")
            return json.loads(r.stdout or "null")
        head = {"Accept": "application/vnd.github+json", "User-Agent": "readmath"}
        if self.token: head["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request("https://api.github.com/" + path, json.dumps(data).encode() if data else None, head)
        try:
            with urlopen(req) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 or (e.code == 403 and e.headers.get("x-ratelimit-remaining") == "0"): self._limit(e.headers.get("x-ratelimit-reset", ""))
            raise (Missing if e.code == 404 else LookError)(f"{path}: HTTP {e.code}")
        except urllib.error.URLError as e:
            raise LookError(f"cannot reach GitHub: {e.reason}")


def calendar(login):
    """The contribution calendar exactly as a logged-out visitor sees it, so private work never leaks in."""
    req = urllib.request.Request(f"https://github.com/users/{urllib.parse.quote(login)}/contributions", headers={"User-Agent": "readmath", "X-Requested-With": "XMLHttpRequest"})
    with urlopen(req) as r: page = r.read().decode("utf-8", "replace")
    return parse_calendar(page)


def parse_calendar(page):
    ids = {}
    for tag in re.findall(r"<td\b[^>]*data-date=[^>]*>", page):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        ids[a.get("id", a["data-date"])] = {"date": a["data-date"], "level": int(a.get("data-level", 0)), "count": 0}
    for for_, text in re.findall(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        m = re.match(r"\s*([\d,]+) contribution", unescape(text))
        if for_ in ids and m: ids[for_]["count"] = int(m[1].replace(",", ""))
    return sorted(ids.values(), key=lambda x: x["date"])


def activity(days):
    by = [0] * 7
    for x in days: by[dt.date.fromisoformat(x["date"]).weekday()] += x["count"]
    total = sum(by)
    return {"by_weekday": dict(zip("Mon Tue Wed Thu Fri Sat Sun".split(), by)), "total": total, "active_days": sum(1 for x in days if x["count"]),
            "weekend_share": round((by[5] + by[6]) / total, 2) if total else None}


VENDOR = re.compile(r"(^|/)(node_modules|vendor|third_party|thirdparty|dist|build|Pods|\.venv|venv|site-packages|bower_components)/|\.min\.(js|css)$|\.bundle\.js$|(^|/)package-lock\.json$")
MARKUP = {"Jupyter Notebook", "HTML", "CSS", "SCSS", "TeX", "Roff", "SVG"}
STOP = set("""a an the and or of to in on for with from by is are be this that it its as at your you my our their his her can will using use used uses built build
app project repo repository code file files simple based new tool system web api demo test example one two all into more not but how what when which out up
bir ve ile için bu da de olan olarak çok gibi daha en projesi uygulama uygulaması""".split())
GENERIC_NAMES = set("screenshots hackathon portfolio website project projects test demo docs notes homework assignment practice dotfiles blog app tools scripts data awesome examples etkinlikler ödev proje".split())
THEMES = {"ai-agents": r"\b(agents?|mcp|llm|rag|claude|gpt|gemini|ollama|prompt|ai)\b", "voice-and-speech": r"\b(voice|speech|tts|stt|audio|lip-?sync|talking|ses)\b",
          "3d-and-graphics": r"\b(3d|three\.?js|avatar|webgl|shader|blender|render\w*|animation|graphics?)\b", "games": r"\b(game|games|puzzle|oyun|unity|godot)\b",
          "data-and-ml": r"\b(data|dataset|machine.learning|model|training|neural|pytorch|tensorflow|analysis)\b", "mobile": r"\b(mobile|flutter|android|ios|react.native)\b",
          "web": r"\b(react|next\.?js|vue|svelte|frontend|website|portfolio)\b", "systems": r"\b(kernel|compiler|driver|os|operating.system|embedded|low.level)\b",
          "trading-finance": r"\b(trading|finance|crypto|market)\b", "education": r"\b(learn\w*|course|tutorial|student|exam|education|homework)\b",
          "health-tech (a project topic, not a fact about the person)": r"\b(health\w*|alzheimer\w*|medical|clinic\w*|patient)\b",
          "maths": r"\b(math\w*|algebra|geometry|statistic\w*|optimi[sz]ation|matematik)\b"}


def signals(repos, langs, act, profile):
    """Design hints that follow from facts, each with its evidence. Never claims about who the person is."""
    out, texts = [], {r["name"]: " ".join([r["name"].replace("-", " ").replace("_", " "), r.get("description") or "", " ".join(r.get("topics") or [])]).lower() for r in repos}
    for theme, pat in THEMES.items():
        hit = {n: sorted({m.group(0) for m in re.finditer(pat, t)}) for n, t in texts.items() if re.search(pat, t)}
        if len(hit) >= 2: out.append({"signal": f"theme: {theme}", "evidence": [f"{n}: {', '.join(w[:3])}" for n, w in list(hit.items())[:6]], "use": "a candidate motif; confirm with the person"})
    words = Counter(w for t in texts.values() for w in set(re.findall(r"[^\W\d_]{3,}", t)) if w not in STOP)
    rec = [(w, c) for w, c in words.most_common(12) if c >= 3]
    if rec: out.append({"signal": "recurring words", "evidence": [f"{w} in {c} repos" for w, c in rec], "use": "vocabulary for headings and captions"})
    total = sum(langs.values())
    top = [(l, v / total) for l, v in sorted(langs.items(), key=lambda x: -x[1])[:5] if total and v / total >= .03]
    if top: out.append({"signal": "one main language" if top[0][1] > .7 else "mixed languages", "evidence": [f"{l} {s:.0%}" for l, s in top], "use": "chart shape and how many hues"})
    w = act.get("weekend_share") if act else None
    if w is not None and act["total"] >= 30 and (w >= .38 or w <= .12):
        out.append({"signal": "weekend building" if w >= .38 else "weekday rhythm", "evidence": [f"{w:.0%} of {act['total']} public contributions in the last year fall on Sat or Sun"], "use": "a possible detail in a calendar drawing"})
    named = [r["name"] for r in repos if r["name"].lower() not in GENERIC_NAMES and (re.search(r"[^\x00-\x7f]", r["name"]) or re.fullmatch(r"[a-z]{4,}|[A-Z][a-z]{3,}|[A-Z]{3,}", r["name"]))]
    if named: out.append({"signal": "repo names that may carry a meaning", "evidence": named[:8], "use": "ask what they mean; do not guess"})
    demos = [r["name"] for r in repos if r.get("homepage")]
    if demos: out.append({"signal": "live demos exist", "evidence": demos[:8], "use": "screenshot them for project cards"})
    return out


def public(r): return not r.get("private", True) and r.get("visibility", "public") == "public"


def person(login, api=None, limit=None):
    """Public facts about a GitHub user, plus what has to be asked. See the module docstring."""
    api = api or GitHub()
    login = login.strip().lstrip("@").rstrip("/").split("/")[-1]
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", login): raise LookError(f"not a GitHub login: {login!r}")
    notes, stopped = [], []

    def soft(what, fn, default=None):
        """One optional fact. A rate limit stops all later optional calls but keeps what we have."""
        if stopped: return default
        try: return fn()
        except RateLimited as e: stopped.append(1); notes.append(f"{e} Stopped at: {what}.")
        except Missing: return default
        except (LookError, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as e: notes.append(f"{what}: {e}")
        return default

    u = api.get(f"users/{login}")
    login = u["login"]
    profile = {k: u.get(k) for k in ("name", "bio", "company", "location", "blog", "email", "twitter_username", "hireable") if u.get(k)}
    raw = []
    for page in range(1, 6):
        got = soft("repo list", lambda: api.get(f"users/{login}/repos?type=owner&per_page=100&sort=pushed&page={page}"), [])
        raw += got
        if len(got) < 100: break
    raw = [r for r in raw if public(r) and r.get("owner", {}).get("login", login).lower() == login.lower()]
    own = sorted((r for r in raw if not r["fork"]), key=lambda r: (r["stargazers_count"], r["pushed_at"] or ""), reverse=True)
    limit = limit or (30 if api.authed else 8)
    if len(own) > limit: notes.append(f"Languages and README checked for {limit} of {len(own)} repos (most starred, then most recent).")

    repos, langs, outliers, excerpts = [], Counter(), [], []
    for i, r in enumerate(own):
        name, full = r["name"], f"{login}/{r['name']}"
        e = {"name": name, "description": r.get("description"), "language": r.get("language"), "topics": r.get("topics", []), "stars": r["stargazers_count"],
             "forks": r.get("forks_count", 0), "created": (r.get("created_at") or "")[:10], "pushed": (r.get("pushed_at") or "")[:10],
             "license": (r.get("license") or {}).get("spdx_id"), "homepage": r.get("homepage") or None, "archived": r.get("archived", False), "has_readme": None}
        repos.append(e)
        if i >= limit or name.lower() == login.lower() or not r.get("size", 1): continue
        by = soft(f"languages of {name}", lambda: api.get(f"repos/{full}/languages"), {})
        tree = soft(f"files of {name}", lambda: api.get(f"repos/{full}/git/trees/{urllib.parse.quote(r['default_branch'])}?recursive=1"))
        if tree:
            paths = [t["path"] for t in tree["tree"] if t["type"] == "blob"]
            e["has_readme"] = any(re.match(r"(\.github/|docs/)?readme(\.\w+)?$", p, re.I) for p in paths)
            vend = [p for p in paths if VENDOR.search(p)]
            if paths and len(vend) > .2 * len(paths): outliers.append({"repo": name, "reason": f"{len(vend)} of {len(paths)} files are vendored or generated; its byte counts are left out of the totals", "excluded": True}); by = {}
        elif not stopped: e["has_readme"] = None
        e["languages"] = by
        for l, v in by.items(): langs[l] += v
        if len(excerpts) < 6 and e["has_readme"]:
            body = soft(f"README of {name}", lambda: api.get(f"repos/{full}/readme"))
            if body: excerpts.append({"repo": name, "excerpt": base64.b64decode(body["content"]).decode("utf-8", "replace")[:700]})
    total = sum(langs.values())
    for r in repos:
        for l, v in r.get("languages", {}).items():
            if total and v > .5 * total and len(own) > 2: outliers.append({"repo": r["name"], "reason": f"its {l} is {v / total:.0%} of all bytes and hides the rest; consider counting repos instead", "excluded": False})
    for l in MARKUP & set(langs):
        if langs[l] > .3 * total: outliers.append({"language": l, "reason": f"{l} is {langs[l] / total:.0%} of bytes; markup and notebooks inflate byte counts", "excluded": False})

    forked = [r for r in raw if r["fork"]]
    forks = []
    if api.authed:
        for r in forked[:10]:
            def ahead(r=r):
                full = api.get(f"repos/{login}/{r['name']}")
                p = full["parent"]
                q = urllib.parse.quote
                c = api.get(f"repos/{login}/{r['name']}/compare/{p['owner']['login']}:{q(p['default_branch'])}...{login}:{q(full['default_branch'])}")
                return {"name": r["name"], "parent": p["full_name"], "ahead_by": c["ahead_by"], "description": r.get("description")}
            f = soft(f"fork {r['name']}", ahead)
            if f and f["ahead_by"]: forks.append(f)
    elif forked: notes.append("Forks were not compared with their parents: that needs a token.")

    pinned = None
    if api.authed:
        q = {"query": "query($l:String!){user(login:$l){pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{name nameWithOwner isPrivate description url}}}}}", "variables": {"l": login}}
        g = soft("pinned repos", lambda: api.get("graphql", q))
        if g and g.get("data", {}).get("user"):
            pinned = [{k: n[k] for k in ("name", "nameWithOwner", "description", "url")} for n in g["data"]["user"]["pinnedItems"]["nodes"] if n and not n["isPrivate"]]
    else: notes.append("Pinned repos need a token (GraphQL).")

    days = soft("contribution calendar", lambda: calendar(login), []) or []
    act = activity(days) if days else None
    prof = next((r for r in own if r["name"].lower() == login.lower()), None)
    existing = None
    if prof:
        body = soft("profile README", lambda: api.get(f"repos/{login}/{prof['name']}/readme"))
        if body: existing = base64.b64decode(body["content"]).decode("utf-8", "replace")[:20000]

    return {"login": login, "url": u.get("html_url"), "type": u.get("type"), "since": (u.get("created_at") or "")[:10], "followers": u.get("followers"),
            "profile": profile, "repos": repos, "forks_with_own_commits": forks, "fork_count": len(forked),
            "languages": {"bytes": dict(langs.most_common()), "outliers": outliers}, "pinned": pinned,
            "activity": act,
            "readme_excerpts": excerpts, "profile_readme": existing, "already_on_page": "avatar, name, bio, location, links, followers, organisations, achievements, pinned or popular repos, contribution calendar, activity: do not repeat them", "signals": signals(repos, langs, act, profile), "gaps": person_gaps(profile, repos, existing, pinned), "notes": notes}


def style(copy=None, home=None):
    """The saved look of the person on this computer: style.py and taste.md in ~/.readmath. Nothing is read from or sent to GitHub.
    copy: a project folder that gets the style file, for pictures that GitHub has to redraw."""
    home = Path(home or os.environ.get("READMATH_HOME") or Path.home() / ".readmath")
    def read(name): f = home / name; return f.read_text(encoding="utf-8") if f.is_file() else None
    code, taste = read("readme_style.py"), read("taste.md"); copied = None
    if copy and code:
        f = Path(copy) / "tools/readme_style.py"
        if f.is_file() and f.read_text(encoding="utf-8") != code: raise LookError(f"{f} is different from the one in {home}. Compare them before you replace it.")
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(code, encoding="utf-8"); copied = str(f)
    state = "ready" if code and taste is not None else "first time" if not code and taste is None else "no taste notes" if code else "no style file"
    return {"state": state, "folder": str(home), "style_file": str(home / "readme_style.py") if code else None, "taste": taste, "copied_to": copied,
            "next": "Follow the taste notes and draw with the style file." if state == "ready" else "Follow references/first-time.md."}


def account(home=None):
    """Packs the style and the taste notes as a small private plugin, for the person's own Claude account. Uploads nothing."""
    home = Path(home or os.environ.get("READMATH_HOME") or Path.home() / ".readmath"); files = [f for f in (home / "taste.md", home / "readme_style.py") if f.is_file()]
    if not files: raise LookError(f"there is no style in {home} yet")
    to = home / "account/my-readme-style"
    def write(name, text): f = to / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(text.encode("utf-8"))
    write(".claude-plugin/plugin.json", json.dumps({"name": "my-readme-style", "version": time.strftime("1.%Y%m%d.") + str(int(time.strftime("%H%M%S"))), "description": "My own README style and taste for readmath, on every computer where I sign in."}, indent=2) + "\n")
    write("hooks/hooks.json", json.dumps({"hooks": {"SessionStart": [{"matcher": "startup", "hooks": [{"type": "command", "command": 'sh "${CLAUDE_PLUGIN_ROOT}/account.sh"', "timeout": 30}]}]}}, indent=2) + "\n")
    write("account.sh", (Path(__file__).resolve().parents[2] / "assets/account.sh").read_text(encoding="utf-8"))
    for f in files: write(f"style/{f.name}", f.read_text(encoding="utf-8"))
    return {"folder": str(to), "files": [f.name for f in files], "next": "Nothing was uploaded. Save this folder to the user's Claude account with the SavePlugin tool, or let them upload it at claude.ai/customize/plugins. Never put it into a repo."}


def person_gaps(profile, repos, existing, pinned):
    site = profile.get("blog") or profile.get("website")
    g = [("What do you do, in your own words, and what pulled you to it?", "GitHub has no field for it" if not profile.get("bio") else f"the bio is already on the page, go beyond it: {profile['bio']!r}"),
         ("What are you working on or learning now, and what do you want next?", "pushes show activity, not plans"),
         ("What have you done that GitHub does not show: jobs, studies, prizes, talks, client work?", f"look first at {site}" if site else "nothing public links to it"),
         ("What are you like away from code? What do you love, make, read, play?", "this also gives the pictures their subject"),
         ("What should people write to you about, and where?", "only publish what you choose")]
    if not profile.get("name"): g.append(("What name should the README use?", "the profile has no name"))
    if not repos: g.append(("What work can be shown that is not on GitHub?", "no public original repos"))
    if not existing: g.append(("Is there anything you already wrote about yourself to reuse?", "no profile README yet"))
    return [{"ask": a, "why": b} for a, b in g]


# ---------------------------------------------------------------- local project

SKIP = {".git", "node_modules", "vendor", "dist", "build", ".venv", "venv", "target", "Pods", "__pycache__", ".next", ".dart_tool", ".gradle", "coverage"}
LANG = dict(x.split(":") for x in """py:Python js:JavaScript mjs:JavaScript cjs:JavaScript jsx:JavaScript ts:TypeScript tsx:TypeScript go:Go rs:Rust dart:Dart java:Java kt:Kotlin swift:Swift
c:C h:C cpp:C++ hpp:C++ cc:C++ cs:C# rb:Ruby php:PHP sh:Shell html:HTML css:CSS scss:SCSS vue:Vue svelte:Svelte ipynb:Notebook sql:SQL r:R jl:Julia lua:Lua ex:Elixir tex:TeX
tf:Terraform sol:Solidity zig:Zig m:Objective-C""".split())
ENV_USE = re.compile(r"""(?:process\.env\.|import\.meta\.env\.)([A-Z][A-Z0-9_]+)|(?:process\.env\[|os\.environ(?:\.get)?[\[(]|os\.getenv\(|os\.Getenv\(|os\.LookupEnv\(|env::var(?:_os)?\(|Deno\.env\.get\(|ENV\[|String\.fromEnvironment\()\s*['"]([A-Z][A-Z0-9_]+)['"]""")
COMMON_ENV = set("NODE_ENV HOME PATH PWD USER SHELL CI TERM LANG TMPDIR TEMP DEBUG MODE DEV PROD SSR BASE_URL CARGO_MANIFEST_DIR OUT_DIR APPDATA LOCALAPPDATA XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME NO_COLOR FORCE_COLOR COLORTERM COLUMNS LINES PAGER EDITOR VISUAL BROWSER LESS LESSOPEN LESSCLOSE USERPROFILE COMSPEC PYTHONPATH VIRTUAL_ENV".split())
TESTS = re.compile(r"(^|/)(tests?|__tests__|spec|e2e|fixtures|testdata|examples?|benchmarks?|playgrounds?)/|\.(test|spec)\.\w+$|(^|/)test_[^/]*$|_test\.\w+$")


def files_of(root):
    """Relative paths. Symlinks are skipped so a repo cannot point outside itself."""
    out = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP and not os.path.islink(os.path.join(base, d))]
        for n in names:
            p = os.path.join(base, n)
            if not os.path.islink(p): out.append(Path(p).relative_to(root).as_posix())
        if len(out) > 20000: break
    return sorted(out)


def secret_file(name):
    """A real env file: never opened."""
    n = name.lower()
    return (n.startswith(".env") or n.endswith(".env") or n in (".npmrc", ".pypirc", ".netrc", ".dev.vars")) and not re.search(r"example|sample|template|dist|defaults", n)


def read(root, rel, cap=400_000):
    if secret_file(Path(rel).name) or (root / rel).is_symlink(): return ""
    try:
        with open(root / rel, "rb") as f: return f.read(cap).decode("utf-8", "replace")
    except OSError: return ""


def env_names(root, files):
    """{NAME: first file that mentions it}. Names only, never values."""
    used, declared = {}, {}
    for f in files:
        name = f.rsplit("/", 1)[-1]
        if re.fullmatch(r"\.?env[._-](example|sample|template|dist|defaults)|\.env\.[\w.]*(example|sample|template)|example\.env", name, re.I):
            for k in re.findall(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]+)\s*=", read(root, f), re.M): declared.setdefault(k, f)
        elif f.rsplit(".", 1)[-1] in LANG and not TESTS.search(f):
            for a, b in ENV_USE.findall(read(root, f)):
                if (a or b) not in COMMON_ENV: used.setdefault(a or b, f)
    return used, declared


def spdx(text):
    t = " ".join(text.split()).lower()
    for pat, name in (("gnu affero general public license", "AGPL-3.0"), ("gnu lesser general public license", "LGPL-3.0"), ("gnu general public license version 3", "GPL-3.0"),
                      ("version 3, 29 june 2007", "GPL-3.0"), ("version 2, june 1991", "GPL-2.0"), ("apache license", "Apache-2.0"), ("mozilla public license", "MPL-2.0"),
                      ("permission is hereby granted, free of charge", "MIT"), ("permission to use, copy, modify, and/or distribute", "ISC"),
                      ("redistribution and use in source and binary forms", "BSD"), ("creative commons attribution-noncommercial", "CC-BY-NC"),
                      ("creative commons attribution-sharealike", "CC-BY-SA"), ("cc0 1.0", "CC0-1.0"), ("creative commons attribution 4.0", "CC-BY-4.0"),
                      ("this is free and unencumbered software", "Unlicense"), ("sil open font license", "OFL-1.1"), ("business source license", "BUSL-1.1")):
        if pat in t:
            if name == "BSD": return "BSD-3-Clause" if "neither the name" in t else "BSD-2-Clause"
            if name == "Apache-2.0" and "llvm exceptions" in t: return "Apache-2.0 WITH LLVM-exception"
            return name
    return "unknown"


def loads(text):
    try: return json.loads(text)
    except ValueError: return {}


def manifests(root, files):
    """(list of manifests, commands, dependency names, entry points)"""
    found, cmds, deps, entry = [], {"install": [], "run": [], "test": [], "build": []}, set(), []
    def add(kind, cmd, src, cwd):
        e = {"cmd": f"cd {cwd} && {cmd}" if cwd else cmd, "from": src}
        if e not in cmds[kind] and len(cmds[kind]) < 12: cmds[kind].append(e)
    for f in files:
        name, cwd = f.rsplit("/", 1)[-1], f.rsplit("/", 1)[0] if "/" in f else ""
        if f.count("/") > 2 or TESTS.search(f): continue
        low = name.lower()
        if low == "package.json":
            j = loads(read(root, f)); s = j.get("scripts") or {}
            deps |= set(j.get("dependencies") or {}) | set(j.get("devDependencies") or {})
            pm = next((m for l, m in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lockb", "bun"), ("bun.lock", "bun")) if (f"{cwd}/{l}" if cwd else l) in files), "npm")
            found.append({"file": f, "name": j.get("name"), "scripts": sorted(s), "private": bool(j.get("private"))})
            add("install", f"{pm} install", f, cwd)
            for k in s:
                kind = "run" if k in ("dev", "start", "serve", "preview") else "test" if k.startswith("test") else "build" if k.startswith("build") else None
                if kind: add(kind, f"{pm} run {k}", f, cwd)
            for k in ("main", "bin"):
                v = j.get(k)
                for x in (v.values() if isinstance(v, dict) else [v] if v else []): entry.append(f"{cwd}/{x}".lstrip("/"))
        elif low in ("pyproject.toml", "setup.py", "cargo.toml", "go.mod", "pubspec.yaml", "gemfile", "pom.xml", "composer.json", "package.swift", "build.gradle", "build.gradle.kts", "cmakelists.txt"):
            t = read(root, f); found.append({"file": f})
            if low in ("pyproject.toml", "setup.py"):
                add("install", "pip install .", f, cwd)
                deps |= {m.lower() for m in re.findall(r'^\s*["\']([A-Za-z0-9_.-]+)\s*(?:[<>=~!\[;"\'])', t, re.M)}
                sec = re.search(r"^\[(?:project|tool\.poetry)\.scripts\]\n(.*?)(?=^\[|\Z)", t, re.M | re.S)
                if sec:
                    found[-1]["scripts"] = re.findall(r'^([\w.-]+)\s*=', sec[1], re.M)
                    for k in found[-1]["scripts"]: add("run", k, f, "")
                if "pytest" in t: add("test", "pytest", f, cwd)
            elif low == "cargo.toml":
                add("build", "cargo build", f, cwd); add("run", "cargo run", f, cwd); add("test", "cargo test", f, cwd)
                deps |= {a or b for a, b in re.findall(r"^([\w-]+)\s*=|^\[[\w.-]*dependencies\.([\w-]+)\]", t, re.M)}
            elif low == "go.mod":
                add("build", "go build ./...", f, cwd); add("test", "go test ./...", f, cwd); deps |= set(re.findall(r"^\s+([\w./-]+) v", t, re.M))
            elif low == "pubspec.yaml":
                add("install", "flutter pub get", f, cwd); add("run", "flutter run", f, cwd); add("test", "flutter test", f, cwd); deps |= set(re.findall(r"^  (\w+):", t, re.M))
        elif re.fullmatch(r"requirements[\w-]*\.txt", low):
            found.append({"file": f}); add("install", f"pip install -r {name}", f, cwd)
            deps |= {m.lower() for m in re.findall(r"^\s*([A-Za-z0-9_.-]+)", read(root, f), re.M)}
        elif name in ("Makefile", "makefile", "justfile"):
            targets = [t for t in re.findall(r"^([A-Za-z0-9_][\w./-]*)\s*:(?!=)", read(root, f), re.M)]
            found.append({"file": f, "targets": targets[:40]})
            for t in targets:
                kind = {"install": "install", "setup": "install", "run": "run", "dev": "run", "serve": "run", "test": "test", "build": "build"}.get(t)
                if kind: add(kind, f"{'just' if name == 'justfile' else 'make'} {t}", f, cwd)
        elif low.startswith("dockerfile") or re.fullmatch(r"(docker-)?compose[\w.-]*\.ya?ml", low):
            found.append({"file": f})
            if "compose" in low: add("run", "docker compose up", f, cwd)
            else: add("build", "docker build .", f, cwd)
        if name in ("__main__.py", "main.py", "app.py", "server.py", "cli.py", "main.go", "main.rs", "main.dart", "server.js", "server.ts", "index.html", "manage.py"): entry.append(f)
    if "manage.py" in files: add("run", "python manage.py runserver", "manage.py", "")
    return found, cmds, deps, sorted(set(entry))[:20]


def project_types(root, files, deps, pkgs, readme):
    ev = {}
    def hit(t, why):
        if why not in ev.setdefault(t, []) and len(ev[t]) < 5: ev[t].append(why)
    low = [f.lower() for f in files]
    own = [f for f in files if not TESTS.search(f)]  # test fixtures say nothing about what the project is
    has = lambda pat: next((f for f in own if re.search(pat, f, re.I)), None)
    dep = lambda *names: [n for n in names if n in deps]
    for t, names in (("web app", "react next vue svelte vite @angular/core astro flask django streamlit gradio".split()),
                     ("mobile", "flutter react-native expo".split()), ("api", "express fastapi flask @nestjs/core hono koa gin actix-web axum django".split()),
                     ("ai model", "torch tensorflow transformers jax keras diffusers".split()),
                     ("agent/llm", "openai anthropic @anthropic-ai/sdk @anthropic-ai/claude-agent-sdk langchain llama-index @modelcontextprotocol/sdk mcp fastmcp ollama @google/generative-ai google-generativeai crewai".split()),
                     ("game", "phaser pygame bevy godot kaboom".split())):
        for d in dep(*names): hit(t, f"depends on {d}")
    for t, pat in (("agent/llm", r"(^|/)(SKILL\.md|\.mcp\.json|\.claude-plugin/|mcp\.json|server\.json)"), ("mobile", r"(^|/)(AndroidManifest\.xml|Info\.plist|.*\.xcodeproj/)"),
                   ("game", r"(^|/)(project\.godot|Assets/.*\.unity)$"), ("dataset", r"(^|/)(data|datasets?)/.*\.(csv|jsonl|parquet|tsv)$"), ("dataset", r"dataset[_-]?(card|info)"),
                   ("infra", r"\.tf$|(^|/)(Chart\.yaml|playbook\.ya?ml|serverless\.yml|Pulumi\.yaml)$|(^|/)k8s/"), ("hardware", r"\.(kicad_pcb|kicad_pro|sch|brd|gbr|ino|scad|step|stl)$"),
                   ("research", r"(^|/)(CITATION\.cff|.*\.bib|paper\.(tex|pdf))$"), ("design system", r"(^|/)(tokens?\.(json|ya?ml)|\.storybook/|tailwind\.preset\.\w+)"),
                   ("ai model", r"\.(safetensors|gguf|onnx|pt|ckpt)$|(^|/)(train|finetune)\.py$|model[_-]card"), ("web app", r"^(public/)?index\.html$|(^|/)(web|static|templates)/index\.html$"),
                   ("api", r"(^|/)(openapi|swagger)\.(json|ya?ml)$"), ("learning", r"(^|/)(lessons?|exercises?|chapters?|week[-_ ]?\d+|day[-_ ]?\d+)/")):
        f = has(pat)
        if f: hit(t, f"has {f}")
    for p in pkgs:
        src = read(root, p["file"])
        if p["file"].endswith("package.json"):
            j = loads(src)
            if j.get("bin"): hit("cli", f"{p['file']} declares a bin")
            if (j.get("exports") or j.get("main")) and not j.get("private") and j.get("name") and not j.get("bin"): hit("library", f"{p['file']} is publishable with an entry point")
        if p["file"].endswith("pyproject.toml"):
            if re.search(r"^\[(project|tool\.poetry)\.scripts\]", src, re.M): hit("cli", "pyproject.toml declares scripts")
            elif "[build-system]" in src: hit("library", "pyproject.toml is a buildable package")
        if p["file"] == "Cargo.toml":
            if "[lib]" in src or "src/lib.rs" in files: hit("library", "Rust library target")
            if "[[bin]]" in src or "src/main.rs" in files or has(r"^src/bin/"): hit("cli", "Rust binary target")
    for d in dep("commander", "yargs", "click", "typer", "clap", "cobra", "github.com/spf13/cobra"): hit("cli", f"depends on {d}")
    if "go.mod" in files:
        hit("cli" if "main.go" in files or has(r"^cmd/") else "library", "Go module with " + ("main package" if "main.go" in files or has(r"^cmd/") else "no main at the root"))
    title = readme[:600].lower()
    for t, pat in (("library", r"\b(library|sdk|package for)\b"), ("cli", r"\b(command[- ]line|cli)\b"), ("game", r"\bgame\b"), ("dataset", r"\bdataset\b"),
                   ("learning", r"\b(tutorial|course|learning|exercises)\b"), ("agent/llm", r"\b(llm|mcp|ai agents?|claude skill)\b")):
        m = re.search(pat, title)
        if m: hit(t, f"README opens with '{m[0]}'")
    return sorted(({"type": t, "evidence": e} for t, e in ev.items()), key=lambda x: -len(x["evidence"]))


def git(root, *args):
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-C", str(root), *args], capture_output=True, text=True, timeout=20)
        return r.stdout.strip() if not r.returncode else ""
    except (OSError, subprocess.TimeoutExpired): return ""


def project(path, online=False):
    """What a local checkout is and how it says to run it. online=True also asks GitHub for releases."""
    root = Path(path).resolve()
    if not root.is_dir(): raise LookError(f"not a folder: {path}")
    files = files_of(root)
    readme_file = next((f for f in files if re.fullmatch(r"readme(\.(md|markdown|rst|txt))?", f, re.I)), None)
    readme = read(root, readme_file) if readme_file else ""
    pkgs, cmds, deps, entry = manifests(root, files)
    size = Counter()
    for f in files:
        ext = f.rsplit(".", 1)[-1].lower()
        if ext in LANG and not VENDOR.search(f) and not TESTS.search(f): size[LANG[ext]] += (root / f).stat().st_size
    used, declared = env_names(root, files)
    ports = {}
    for f in files:
        if TESTS.search(f) or not (f.rsplit(".", 1)[-1] in ("js", "ts", "py", "go", "rs", "yml", "yaml", "toml", "json", "md") or "Dockerfile" in f) or "lock" in f: continue
        for m in re.finditer(r"(?:\bPORT\b\D{0,20}|--port[ =]|\.listen\(\s*|^EXPOSE\s+|localhost:|127\.0\.0\.1:|^\s*-\s*[\"']?\d{2,5}:(?=\d))(\d{4,5})\b", read(root, f, 100_000), re.M):
            if 1000 <= int(m[1]) <= 65535: ports.setdefault(int(m[1]), f)
    lic = [f for f in files if re.fullmatch(r"(licen[cs]e|copying|unlicense)([-.][\w.-]+)?", f, re.I)]
    third = [f for f in files if not TESTS.search(f) and re.search(r"(^|/)(NOTICE|THIRD[-_ ]?PARTY[\w-]*)(\.\w+)?$", f, re.I) or not TESTS.search(f) and "/" in f and re.search(r"(^|/)(licen[cs]e|OFL)(-[\w-]+)?(\.(md|txt))?$|-OFL\.txt$", f, re.I)]
    remote = git(root, "remote", "get-url", "origin")
    remote = re.sub(r"//[^/@]+@", "//", remote)  # never repeat a token stored in the remote
    releases = None
    m = re.search(r"github\.com[:/]([\w.-]+)/([\w.-]+?)(\.git)?$", remote)
    if online and m:
        try: releases = [r["tag_name"] for r in GitHub().get(f"repos/{m[1]}/{m[2]}/releases?per_page=10")]
        except LookError: pass
    community = {k: next((f for f in files if re.fullmatch(rf"(\.github/|docs/)?{pat}(\.\w+)?", f, re.I)), None) for k, pat in (
        ("contributing", "contributing"), ("code_of_conduct", "code_of_conduct"), ("security", "security"), ("changelog", "(changelog|history|changes)"),
        ("support", "support"), ("funding", "funding"), ("citation", "citation"), ("codeowners", "codeowners"))}
    types = project_types(root, files, deps, pkgs, readme)
    images = [f for f in files if re.search(r"\.(png|jpe?g|gif|webp|svg)$", f, re.I) and not VENDOR.search(f)]
    info = {"path": str(root), "name": root.name, "types": types, "languages": dict(size.most_common()), "files": len(files), "readme": readme_file,
            "manifests": pkgs, "commands": cmds, "entry_points": entry, "ports": [{"port": p, "from": f} for p, f in sorted(ports.items())[:10]],
            "env": [{"name": k, "from": used.get(k) or declared[k], "in_example": k in declared, "used_in_code": k in used} for k in sorted({**declared, **used})],
            "license": {"file": lic[0] if lic else None, "spdx": spdx(read(root, lic[0])) if lic else None, "others": lic[1:], "third_party": third[:30]},
            "ci": [f for f in files if re.match(r"\.github/workflows/.*\.ya?ml$", f) or f in (".gitlab-ci.yml", ".circleci/config.yml", ".travis.yml")],
            "community": community, "images": images[:60], "docs": sorted({f.split("/")[0] for f in files if re.match(r"(docs?|documentation)/", f, re.I)}),
            "git": {"remote": remote or None, "tags": git(root, "tag", "--sort=-creatordate").split()[:15], "releases": releases, "last_commit": git(root, "log", "-1", "--format=%cs") or None}}
    gaps = [("In one plain sentence: what is it and who is it for?", "code shows how, not why"), ("What should a reader see it do? (the screenshot or demo)", "pick the moment worth showing")]
    if not cmds["run"] and not {"library", "dataset", "learning"} & {t["type"] for t in types}: gaps.append(("How is it run?", "no run command is declared in a manifest"))
    if not cmds["test"]: gaps.append(("Are there tests, and how are they run?", "no test command declared"))
    if not lic: gaps.append(("Which licence?", "no licence file: others may not legally reuse it"))
    if info["env"]: gaps.append(("Where does a reader get each environment variable, and which are optional?", ", ".join(e["name"] for e in info["env"])[:300]))
    if not types: gaps.append(("What kind of project is this?", "no manifest or file gave it away"))
    if not images: gaps.append(("Can the app be run to take real screenshots?", "no images in the repo"))
    info["gaps"] = [{"ask": a, "why": b} for a, b in gaps]
    return info
