"""Check a README against what GitHub really renders, and against what the reader needs.

check(path) returns findings: {"level": "error"|"warn"|"note", "line", "message", "why", "fix"}.
Add <!-- readmath: off --> and <!-- readmath: on --> around text that quotes bad wording on purpose.
"""
import os, re, time, unicodedata, urllib.error, urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
from . import look

# English and Turkish phrases that claim something and show nothing. (pattern, what to write instead)
SLOP = [
    (r"seamless(ly)?", "say which step the reader no longer has to do"), (r"cutting[- ]edge", "name the technique"), (r"state[- ]of[- ]the[- ]art", "give the benchmark and number"),
    (r"empower(s|ing)?", "say what the reader can now do"), (r"leverag(e|es|ed|ing)", "write 'uses'"), (r"revolutioni[sz](e|es|ed|ing)", "say what changes, concretely"),
    (r"revolutionary", "say what is different from the usual way"), (r"game[- ]chang(er|ing)", "describe the difference"), (r"next[- ]gen(eration)?", "name what is new"),
    (r"world[- ]class", "show a result instead"), (r"robust and scalable", "give the load it handles, or cut it"), (r"unlock(s|ing)? the (full )?(power|potential)", "say what it does"),
    (r"harness(es|ing)? the power", "write 'uses'"), (r"elevate your", "say what gets better"), (r"delve|dive into the world", "start with the fact"),
    (r"in today'?s (fast[- ]paced|digital) (world|age|landscape)", "delete the sentence"), (r"passionate (developer|software|programmer|engineer|about)", "show one thing you built"),
    (r"tech enthusiast", "name what you build"), (r"effortless(ly)?", "show the one command"), (r"supercharg(e|es|ed|ing)", "say what gets faster, by how much"),
    (r"one[- ]stop (shop|solution)", "list what it does"), (r"comprehensive solution", "list what it covers"), (r"innovative solutions?", "describe the solution"),
    (r"synergy", "say which parts work together"), (r"look no further", "delete it"), (r"yenilikçi (bir )?çözüm(ler)?", "çözümün ne yaptığını yazın"),
    (r"tutkulu (bir )?(yazılım(cı)?|geliştirici|mühendis)", "yaptığınız bir şeyi gösterin"), (r"son teknoloji", "tekniğin adını yazın"), (r"çığır aç(an|ıcı)", "neyin değiştiğini yazın"),
    (r"devrim niteliğinde", "farkı somut olarak yazın"), (r"kusursuz", "neyin çalıştığını yazın"), (r"sorunsuz (bir )?deneyim", "hangi adımın kalktığını yazın"),
    (r"bir (adım|üst seviyeye) (öteye|taşı\w*)", "neyin iyileştiğini yazın"), (r"yeni nesil", "yeni olanın adını yazın"), (r"güçlü ve ölçeklenebilir", "kaldırdığı yükü sayıyla yazın"),
    (r"teknoloji meraklısı", "ne yaptığınızı yazın"), (r"hayallerinizi gerçeğe", "somut çıktıyı yazın"), (r"sınırları zorla\w*", "silin"), (r"kullanıcı dostu", "kolay olan adımı gösterin"),
]
CLAIMS = r"blazing(ly)?[- ]fast|lightning[- ]fast|super[- ]?fast|ultra[- ]fast|highly (performant|optimi[sz]ed|scalable)|the fastest|production[- ]ready|battle[- ]tested|enterprise[- ]grade|çok hızlı|ışık hızında|en hızlı"
BADGE = re.compile(r"img\.shields\.io|badgen\.net|/badge\.svg|badge\.fury\.io|forthebadge\.com|/badges?/|badge\?|skillicons\.dev|codecov\.io/.*graph", re.I)
STATS = re.compile(r"github-readme-stats|streak-stats|github-profile-trophy|github-profile-summary-cards|github-readme-activity-graph|komarev\.com|profile-views|visitor-badge|capsule-render|readme-typing-svg", re.I)
STRIPPED = {"script", "style", "iframe", "frame", "object", "embed", "form", "button", "link", "meta", "base", "svg", "audio", "textarea", "select"}
SECRETS = [r"\bsk-(ant-|proj-)?[A-Za-z0-9_-]{24,}", r"\bgh[pousr]_[A-Za-z0-9]{30,}", r"\bgithub_pat_\w{40,}", r"\bAKIA[0-9A-Z]{16}\b", r"\bAIza[0-9A-Za-z_-]{35}\b",
           r"\bxox[abprs]-[A-Za-z0-9-]{20,}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"\bhf_[A-Za-z0-9]{30,}"]
LEFTOVER = [(r"\b(TODO|FIXME|TBD|XXX)\b(?![- ]?(list|app))", "unfinished marker", 0), (r"lorem ipsum", "filler text", re.I),
            (r"\byour[-_ ]?(username|user-name|name here|email|repo(sitory)?-?name|project[- ]name|github)\b|<(your|insert)[^>\n]{0,30}>|\[(your|insert) [^\]]{0,30}\](?!\()", "template placeholder", re.I),
            (r"^#{1,3}\s*(👋\s*)?(hi|hello|hey)( there)?\s*(👋|!|,)?\s*$|hi there 👋", "GitHub's default profile template", re.I),
            (r"i[’']m currently (working on|learning) *(\.\.\.|…)|🔭 I[’']m currently", "default profile template line", re.I),
            (r"\]\(\s*(#|link|url|)\s*\)|href=\"(#|)\"|\]\(https?://(www\.)?(example\.com|link\.com)[^)]*\)", "placeholder link", re.I)]
# What a reader needs, by kind and type. name: (pattern over headings and text, level, why)
NEED = {
    "what": None,
    "install": (r"\binstall|\bsetup|\bset up|getting started|quick ?start|\busage\b|kurulum|\bpip (3 )?install|\bnpm (i|install|ci)\b|\bnpx |cargo (add|install|build)|go (get|install)|flutter pub|docker (compose|run|build)|git clone|/plugin", "warn", "A reader cannot try it without knowing how to get it."),
    "usage": (r"\busage|example|quick ?start|how (to|do)|\brun\b|kullanım|örnek|çalıştır", "warn", "Show the first successful use."),
    "licence": (r"licen[cs]|lisans|\bMIT\b|Apache|GPL", "warn", "Without a licence nobody may legally reuse the work."),
    "code": (r"```|~~~|<pre", "warn", "A library is judged by its first code example."),
    "screenshot": (r"<img |!\[", "warn", "People decide by looking. Show the real thing."),
    "endpoints": (r"endpoint|\bGET /|\bPOST /|openapi|swagger|\broutes?\b|\bapi reference", "note", "An API reader needs the routes or a link to them."),
    "env": (r"environment|\benv\b|\.env|api[ _-]?key|token|config|ortam değiş|anahtar|(?-i:\b[A-Z][A-Z0-9]*_[A-Z0-9_]{2,}\b)", "note", "Say which keys and settings are needed."),
    "data": (r"data(set)?\b|corpus|veri", "warn", "Say what data it comes from."), "evaluation": (r"evaluat|benchmark|accuracy|metric|results?|\bf1\b|score|measured|sonuç|ölçüldü", "warn", "A model without numbers cannot be judged."),
    "limitations": (r"limitation|^#+ .*\blimits?\b|cannot do|sınırlar|yapamadı|bias|known issues|out[- ]of[- ]scope|caveat|sınırlılık|kısıt", "note", "Say where it fails."),
    "format": (r"format|schema|fields?|columns?|structure", "warn", "Say what one record looks like."), "source": (r"source|collect|provenance|derived from|kaynak|toplan", "warn", "Say where the data came from and if it may be used."),
    "controls": (r"controls?|how to play|keys?\b|click|tap|arrow|nasıl oynanır|kontrol", "note", "Say how to play."),
    "prerequisites": (r"prerequisite|requirement|you (will )?need|gereksinim|önkoşul", "note", "Say what must exist first."),
    "cost": (r"cost|pricing|destroy|tear ?down|clean ?up|maliyet", "note", "Infrastructure costs money; say how much and how to remove it."),
    "citation": (r"cit(e|ation)|bibtex|@article|@inproceedings|doi\.org|arxiv|atıf", "warn", "Research needs a way to be cited."),
    "parts": (r"parts|bill of materials|\bBOM\b|components|materials|malzeme", "warn", "A builder needs the parts list."), "wiring": (r"wiring|schematic|pinout|\bpins?\b|bağlantı şeması", "note", "Show how it is connected."),
    "tokens": (r"token|colou?rs?|typograph|component", "note", "Show what the system provides."), "learn": (r"you('ll| will) learn|goals?|objectives?|contents|syllabus|öğren|içindekiler", "note", "Say what the reader will learn."),
    "who": None, "projects": (r"github\.com/[\w-]+/[\w.-]+|project|proje", "warn", "A profile should lead to the work."),
    "contact": (r"linkedin|mailto:|@[\w.-]+\.\w{2,}|twitter\.com|x\.com/|portfolio|contact|website|iletişim|https?://[\w-]+\.github\.io", "note", "Give one way to reach you."),
}
BY_TYPE = {"library": "install code licence", "cli": "install usage", "web app": "install screenshot", "mobile": "install screenshot", "api": "install endpoints env",
           "ai model": "data evaluation limitations licence", "agent/llm": "install usage env", "dataset": "format source licence", "game": "screenshot controls install",
           "infra": "prerequisites env cost", "research": "citation evaluation install", "design system": "screenshot install tokens", "hardware": "parts wiring screenshot licence", "learning": "learn prerequisites"}


# What GitHub itself shows beside the README. Repeating it costs the reader time and says nothing new.
ON_PROFILE = [(r"contribution(s)? (graph|calendar|field|map|in (the )?(last|12))|\d+ contributions|contributions? in |commit (activity|calendar|graph)|activity[- ]graph|github-readme-activity|contribution-grid|snake\.svg|katkı (takvimi|grafiği)", "contributions", "the contribution calendar"),
              (r"streak|github[- ]stats|readme-stats|total (stars|commits)|profile-trophy|profile[- ]?views|visitor[- ]?(count|badge)|komarev|\bfollowers\b(?=[^.\n]{0,20}(badge|count|shields))|github/followers", "account numbers", "followers, stars and achievements"),
              (r"top[- ]langs|most used languages|languages? by (bytes|share)", "language shares", "the language of each repository")]
ON_PROJECT = [(r"star-history|starchart|github/(stars|forks|watchers|languages|last-commit|contributors|commit-activity|repo-size|issues)", "repository numbers", "stars, forks, languages, contributors and last commit"), (r"contrib\.rocks", "contributor faces", "the contributor list")]
# Things about a person that GitHub does not show. A profile README needs some of them.
PERSON = {"what they do, in their words": r"\bI (build|make|write|work|study|design|teach|research|help|lead|maintain|run)|yapıyorum|geliştiriyorum|çalışıyorum|üretiyorum|tasarlıyorum|yazıyorum",
          "now or next": r"\b(now|currently|these days|this year|next|learning|exploring|looking for|open to)\b|şu an|şu sıralar|öğreniyorum|arıyorum|sırada",
          "background": r"\b(studied|study|degree|university|college|school|bootcamp|intern(ship)?|worked|before|used to|switched|moved from|engineer(ing)? (at|student)|student)\b|üniversite|staj|mezun|geçtim|öğrenci|okuyorum",
          "why or interests": r"\b(because|why|love|like|curious|interested|interests?|believe|care about)\b|çünkü|seviyorum|ilgi(leniyorum| alan)|merak",
          "outside code": r"\b(outside|away from|off the keyboard|music|books?|reading|games?|film|art|photography|travel|sport|hobb(y|ies)|cook(ing)?)\b|müzik|kitap|oyun|sinema|sanat|fotoğraf|kod dışında",
          "results": r"\b(won|winner|finalist|prize|award(ed)?|(1st|2nd|3rd|first|second|third) place|published|talk(s)? (at|on)|speaker|scholarship)\b|ödül|birincilik|ikincilik|üçüncülük|burs|yayın"}

TOOLS = re.compile(r"(?<![\w.])(python|typescript|javascript|java|kotlin|swift|dart|go|rust|ruby|php|scala|julia|matlab|r|c\+\+|c#|sql|flutter|react( native)?|vue|svelte|angular|next\.js|node\.js|express|django|flask|fastapi|spring|rails|laravel|postgres(ql)?|mysql|sqlite|mongodb|redis|supabase|firebase|docker|kubernetes|terraform|aws|gcp|azure|git|linux|pytorch|tensorflow|scikit-learn|numpy|pandas|ollama|langchain|mcp|figma|blender|unity|unreal|godot|tailwind|html|css|prisma|graphql)(?![\w+#])", re.I)


def check(readme_path, kind="project", types=None, online=False, pinned=()):
    readme = Path(readme_path).resolve()
    text = readme.read_text(encoding="utf-8", errors="replace")
    c = Checker(readme, text, kind, types or [], online)
    c.pinned = [x.lower() for x in pinned]; c.run()
    seen, out = set(), []
    for f in sorted(c.findings, key=lambda f: (("error", "warn", "note").index(f["level"]), f["line"])):
        k = (f["line"], f["message"])
        if k not in seen: seen.add(k); out.append(f)
    return out


def slug(heading, seen):
    """GitHub's anchor for a heading."""
    t = re.sub(r"<[^>]+>|!\[[^\]]*\]\([^)]*\)", "", heading)
    t = re.sub(r"\[([^\]]*)\](\([^)]*\)|\[[^\]]*\])", r"\1", t).replace("`", "")
    t = re.sub(r"(?<!\w)(\*\*?|__?)(?=\S)|(?<=\S)(\*\*?|__?)(?!\w)", "", t).strip().lower()
    s = "".join(c for c in t if c in "-_ " or unicodedata.category(c)[0] in "LMN").replace(" ", "-")
    n = seen.get(s, 0); seen[s] = n + 1
    return f"{s}-{n}" if n else s


def mask(text):
    """(text without code blocks and comments, the code blocks). Line numbers stay the same."""
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m[0].count("\n"), text, flags=re.S)
    lines, blocks, fence, cur = text.split("\n"), [], None, None
    for i, ln in enumerate(lines):
        m = re.match(r"\s{0,8}(?:>\s?)*(`{3,}|~{3,})\s*([\w+-]*)", ln)
        if fence:
            if m and m[1][0] == fence[0] and len(m[1]) >= len(fence) and not m[2]: fence = None
            else: cur["lines"].append((i + 1, ln))
            lines[i] = ""
        elif m:
            fence, cur = m[1], {"lang": m[2].lower(), "line": i + 1, "lines": []}; blocks.append(cur); lines[i] = ""
    return "\n".join(lines), blocks


class Tags(HTMLParser):
    def __init__(self):
        super().__init__(); self.tags, self.pictures, self._pic = [], [], None

    def handle_starttag(self, tag, attrs):
        line, a = self.getpos()[0], dict(attrs)
        self.tags.append((tag, a, line))
        if tag == "picture": self._pic = {"line": line, "sources": [], "img": None}; self.pictures.append(self._pic)
        elif self._pic is not None and tag == "source": self._pic["sources"].append(a)
        elif self._pic is not None and tag == "img": self._pic["img"] = a

    def handle_endtag(self, tag):
        if tag == "picture": self._pic = None


def parse(text):
    """Links, images, tags, headings and anchors of a Markdown file."""
    body, blocks = mask(text)
    nocode = re.sub(r"(`+)(?!`).+?(?<!`)\1(?!`)", lambda m: "·" * len(m[0]), body)
    line_of = lambda pos: nocode.count("\n", 0, pos) + 1
    links, images, headings = [], [], []  # (url, line), (url, alt, line, linked), (level, raw text, line)
    refs = {m[1].lower(): m[2] for m in re.finditer(r"^ {0,3}\[([^\]^]+)\]:\s*<?([^\s>]+)>?", nocode, re.M)}
    for m in re.finditer(r"(!?)\[((?:[^\[\]]|!?\[(?:[^\[\]]|\[[^\]]*\])*\](?:\([^()]*\)|\[[^\]]*\])?)*)\](?:\(\s*<?((?:[^()\s<>]|\([^()\s]*\))*)>?(?:\s+[\"'][^)]*)?\)|\[([^\]]*)\])", nocode):
        url = m[3] if m[3] is not None else refs.get((m[4] or m[2]).lower())
        if url is None: continue
        ln = line_of(m.start())
        if m[1]: images.append((url, m[2], ln))
        else:
            links.append((url, ln))
            for n in re.finditer(r"!\[([^\]]*)\](?:\(\s*<?([^\s)>]*)>?[^)]*\)|\[([^\]]*)\])", m[2]):
                u = n[2] or refs.get((n[3] or n[1]).lower())
                if u: images.append((u, n[1], ln))
    tags = Tags()
    tags.feed(re.sub(r"<((https?|mailto):[^>\s]*)>", lambda m: " " * len(m[0]), nocode))
    for tag, a, ln in tags.tags:
        if tag == "a" and a.get("href") is not None: links.append((a["href"], ln))
        if tag == "img": images.append((a.get("src") or "", a.get("alt"), ln))
        if tag == "source":
            for u in (a.get("srcset") or "").split(","):
                if u.strip(): links.append((u.split()[0], ln))
    lines = body.split("\n")
    for i, ln in enumerate(lines):
        m = re.match(r" {0,3}(#{1,6})\s+(.*?)\s*#*\s*$", ln)
        if m: headings.append((len(m[1]), m[2], i + 1))
        elif re.match(r" {0,3}(=+|-+)\s*$", ln) and i and lines[i - 1].strip() and not re.match(r"\s*([-*+>|#<]|\d+\.)", lines[i - 1]):
            headings.append((1 if "=" in ln else 2, lines[i - 1].strip(), i))
    for m in re.finditer(r"<h([1-6])\b[^>]*>(.*?)</h\1>", nocode, re.S | re.I): headings.append((int(m[1]), " ".join(m[2].split()), line_of(m.start())))
    headings.sort(key=lambda h: h[2])
    seen = {}
    anchors = {slug(h[1], seen) for h in headings} | {a.get(k) for _, a, _ in tags.tags for k in ("id", "name") if a.get(k)}
    return {"body": body, "nocode": nocode, "blocks": blocks, "links": links, "images": images, "headings": headings, "anchors": anchors, "tags": tags}


def external(url): return bool(re.match(r"([a-z][a-z0-9+.-]*:|//)", url, re.I))


def exact(path, root):
    """True if the path exists with this exact letter case: GitHub is case sensitive, macOS is not."""
    try: parts = path.relative_to(root).parts
    except ValueError: return path.exists()
    cur = root
    for p in parts:
        try: names = os.listdir(cur)
        except OSError: return False
        if p not in names and unicodedata.normalize("NFC", p) not in [unicodedata.normalize("NFC", n) for n in names]: return False
        cur = cur / p
    return True


def other_case(path, root):
    """True if the path exists when letter case is ignored (Linux tells them apart, macOS and Windows do not)."""
    try: parts = path.relative_to(root).parts
    except ValueError: return False
    at = root
    for part in parts:
        if part == "..": at = at.parent; continue
        at = next((c for c in at.iterdir() if c.name.lower() == part.lower()), None) if at.is_dir() else None
        if at is None: return False
    return True


def svg_problems(path):
    """[(level, message, why, fix)] for an SVG shown in a README."""
    out, size = [], path.stat().st_size
    if size > 1_000_000: out.append(("warn", f"is {size // 1024} KB", "Large pictures load slowly, most of all on phones.", "Fewer points; reuse shapes with <use>."))
    s = path.read_text(encoding="utf-8", errors="replace")[:5_000_000]
    for pat, level, msg, why, fix in (
            (r"<script[\s>]", "error", "contains <script>", "GitHub shows SVG as an image; scripts never run and it is unsafe to ship.", "Remove the script; animate with CSS."),
            (r"<[^>]+\son[a-z]+\s*=", "error", "has an event handler attribute", "Handlers do not run in images.", "Remove it."),
            (r"<foreignObject", "warn", "uses <foreignObject>", "HTML inside SVG renders differently between browsers and may break.", "Draw text as paths or <text>."),
            (r"<(image|use|feImage)\b[^>]*\b(xlink:)?href\s*=\s*[\"'](https?:)?//", "error", "loads an external file", "An SVG shown as an image cannot fetch anything: it will be blank.", "Embed it as a data: URI or draw it."),
            (r"@import\s|url\(\s*[\"']?(https?:)?//", "error", "loads an external font or stylesheet", "Images cannot load web fonts; the reader sees a fallback.", "Turn text into paths."),
            (r"<a\b[^>]*href\s*=\s*[\"'](https?:)?//", "note", "has links inside", "Links inside an image cannot be clicked.", "Wrap the <img> in a link instead.")):
        if re.search(pat, s, re.I): out.append((level, msg, why, fix))
    moving = re.search(r"@keyframes|<animate(Transform|Motion)?[\s>]|<set\s", s)
    if moving and "prefers-reduced-motion" not in s:
        out.append(("warn", "is animated and ignores reduced motion", "Motion makes some readers ill.", "Add @media(prefers-reduced-motion:reduce){*{animation:none!important}}"))
    elif re.search(r"<animate(Transform|Motion)?[\s>]", s):
        out.append(("note", "uses SMIL animation, which CSS reduced-motion cannot stop", "Readers who turn motion off still see it.", "Prefer CSS animation."))
    return out


class Checker:
    def __init__(self, path, text, kind, types, online):
        self.path, self.dir, self.text, self.kind, self.types, self.online, self.findings = path, path.parent, text, kind, types, online, []
        self.root = next((p for p in [self.dir, *self.dir.parents] if (p / ".git").exists() and p != Path.home()), self.dir)
        self.d = parse(text)

    def add(self, level, line, message, why, fix):
        self.findings.append({"level": level, "line": line, "message": message, "why": why, "fix": fix})

    def run(self):
        for f in (self.size, self.links, self.pictures, self.images, self.html, self.headings, self.leftovers, self.wording, self.intro, self.commands, self.project_facts, self.private, self.repeats, self.required):
            f()
        if self.online: self.external_links()

    def size(self):
        n = len(self.text.encode())
        if n > 500 * 1024: self.add("error", 1, f"README is {n // 1024} KiB", "GitHub cuts off a README after 500 KiB.", "Move detail into docs/.")

    def local(self, url):
        """The file a relative URL means, or None when it is not about a file."""
        u = unquote(url.split("#")[0].split("?")[0])
        if not u or external(url) or re.match(r"(\.\./)+(\.\./)?(issues|pulls?|wiki|releases|discussions|actions|security|compare|commits?|graphs|stargazers|network|projects|blob|tree)\b", u): return None
        p = Path(os.path.normpath(self.root / u.lstrip("/") if u.startswith("/") else self.dir / u))
        if p != self.root and self.root not in p.parents and u.startswith(".."): return None  # a page of the GitHub site
        return p

    def links(self):
        imgs = {(u, ln) for u, _, ln in self.d["images"]}
        for url, ln in [*self.d["links"], *[(u, l) for u, _, l in self.d["images"]]]:
            what = "image" if (url, ln) in imgs else "link"
            if re.search(r"[<>{}$]|^\.\.\.", url) or not url: continue
            if re.match(r"(file:|[A-Za-z]:\\|/Users/|/home/)|https?://(localhost|127\.0\.0\.1)", url) and (what == "image" or not url.startswith("http")):
                self.add("error", ln, f"{what} points at your own computer: {url}", "Nobody else can open it.", "Commit the file and use a relative path."); continue
            if url.startswith("#"):
                if len(url) > 1 and unquote(url[1:]).removeprefix("user-content-") not in self.d["anchors"] and not re.match(r"#(gh-(dark|light)-mode-only|readme|top)$|#L\d", url):
                    self.add("error", ln, f"anchor {url} matches no heading", "The click does nothing.", "Use GitHub's slug: lowercase, spaces to hyphens, punctuation removed.")
                continue
            if re.search(r"github\.com/[^/]+/[^/]+/blob/.*\.(png|jpe?g|gif|svg|webp)$", url) and what == "image":
                self.add("error", ln, f"image uses a /blob/ page: {url}", "That address returns a web page, not a picture.", "Use a relative path, or add ?raw=true.")
            p = self.local(url)
            if p is None: continue
            if not p.exists() and not other_case(p, self.root): self.add("error", ln, f"{what} to a file that does not exist: {url}", "It shows as broken on GitHub.", "Fix the path or add the file.")
            elif not exact(p, self.root): self.add("error", ln, f"{what} differs in letter case from the file: {url}", "GitHub is case sensitive, so this breaks there.", "Match the file name exactly.")
            elif "#" in url and p.suffix.lower() == ".md" and p.is_file():
                a = unquote(url.split("#", 1)[1])
                if a and not re.match(r"L\d", a) and a not in parse(p.read_text(encoding="utf-8", errors="replace"))["anchors"]:
                    self.add("warn", ln, f"no heading #{a} in {url.split('#')[0]}", "The link lands at the top of the file.", "Fix the anchor.")

    def pictures(self):
        for p in self.d["tags"].pictures:
            if not p["img"]: self.add("error", p["line"], "<picture> without an <img>", "Nothing is shown.", "Add the fallback <img> last.")
            media = [s.get("media") or "" for s in p["sources"]]
            if p["img"] and any("light" in m for m in media) and not any("dark" in m for m in media) and "dark" not in (p["img"].get("src") or ""):
                self.add("warn", p["line"], "<picture> has a light source and no dark one", "Dark-mode readers may get the wrong picture.", "Add a (prefers-color-scheme: dark) source.")
            for i, a in enumerate(media):
                if "max-width" in a and "color-scheme" not in a and any("color-scheme" in b and "max-width" in b for b in media[i + 1:]):
                    self.add("warn", p["line"], "a width-only <source> comes before a width-and-theme one", "The first match wins, so the later one never shows.", "Put the most specific sources first.")

    def images(self):
        badges, done = [], set()
        for url, alt, ln in self.d["images"]:
            if BADGE.search(url): badges.append(ln)
            if STATS.search(url): self.add("warn", ln, f"third-party card: {url.split('/')[2] if '//' in url else url}", "These services rate-limit and break, and every profile looks the same.", "Draw the figure yourself and commit the SVG.")
            if alt is None: self.add("error", ln, f"image without alt text: {url}", "Screen readers read the file name; a broken image shows nothing.", "Say what the picture shows.")
            elif not alt.strip():
                self.add("note" if re.search(r"<img[^>]*alt=([\"'])\1", self.text) else "warn", ln, f"empty alt text: {url}", "Empty alt means decoration only.", "Describe it, unless it really is decoration.")
            elif re.search(r"\.(png|jpe?g|gif|svg|webp)$", alt.strip(), re.I) or re.fullmatch(r"(image|img|screen ?shot|photo|picture|banner|alt text|logo|demo)[-_ ]*\d*|[\w-]*_[\w-]*", alt.strip(), re.I):
                self.add("warn", ln, f"alt text {alt!r} does not describe the picture", "It is what a screen reader says.", "Say what is shown, in a sentence.")
            p = self.local(url)
            if p and p.suffix.lower() == ".svg" and p.is_file(): done.add((p, ln, url))
        for url, ln in self.d["links"]:  # <source srcset> files
            p = self.local(url)
            if p and p.suffix.lower() == ".svg" and p.is_file() and any(u == url for t, a, _ in self.d["tags"].tags if t == "source" for u in [(a.get("srcset") or "").split(" ")[0]]): done.add((p, ln, url))
        seen = set()
        for p, ln, url in sorted(done, key=lambda x: x[1]):
            if p in seen: continue
            seen.add(p)
            for level, msg, why, fix in svg_problems(p): self.add(level, ln, f"{url} {msg}", why, fix)
        if len(badges) > 5: self.add("warn", badges[0], f"{len(badges)} badges", "A wall of badges hides what the project is.", "Keep at most 3 to 5 that answer a reader's question (build, version, licence).")

    def html(self):
        for tag, a, ln in self.d["tags"].tags:
            if tag in STRIPPED: self.add("error", ln, f"GitHub removes <{tag}>", "It will not appear.", "Use Markdown, <img> or an SVG file.")
            if tag == "video" and "githubusercontent" not in (a.get("src") or ""): self.add("warn", ln, "<video> only plays for files uploaded to GitHub", "Other sources are removed.", "Drag the video into the GitHub editor, or use a GIF.")
            for k in a:
                if k in ("style", "class") or k.startswith("on"): self.add("warn", ln, f"GitHub strips the {k}= attribute on <{tag}>", "The layout you see locally will differ.", "Use align, width, height, or draw it into an SVG.")

    def headings(self):
        hs, prev = self.d["headings"], 0
        for level, t, ln in hs:
            if prev and level > prev + 1: self.add("warn", ln, f"heading jumps from h{prev} to h{level}", "The outline and screen-reader navigation break.", f"Use h{prev + 1}.")
            prev = level
            if re.match(r"\s*[\U0001F000-\U0001FAFF\u2600-\u27BF]", t): self.add("warn", ln, f"emoji heading: {t[:40]}", "Decoration that readers must skip, and awkward anchors.", "Write the word alone.")
        if sum(h[0] == 1 for h in hs) > 1: self.add("note", [h for h in hs if h[0] == 1][1][2], "more than one h1", "A page has one title.", "Demote later ones to h2.")

    def leftovers(self):
        for i, ln in enumerate(self.d["nocode"].split("\n"), 1):
            for pat, what, flags in LEFTOVER:
                m = re.search(pat, ln, flags)
                if m: self.add("warn", i, f"{what}: {m[0].strip()[:50]!r}", "It shows the page was not finished.", "Write the real value or remove it.")
        for b in self.d["blocks"]:
            for i, ln in b["lines"]:
                if re.search(r"github\.com[/:](your[-_]?user(name)?|username|yourname)/", ln, re.I):
                    self.add("warn", i, "placeholder user name in a command", "Copying the command fails.", "Put the real repository address.")

    def wording(self):
        keep = True
        src = []  # prose lines, with the switched-off regions blanked
        for raw, ln in zip(self.text.split("\n"), self.d["nocode"].split("\n")):
            if "readmath: off" in raw: keep = False
            src.append(ln if keep else "")
            if "readmath: on" in raw: keep = True
        for i, ln in enumerate(src, 1):
            prose = re.sub(r"\]\([^)]*\)|https?://\S+", " ", ln)
            prose = re.sub(r"\b(src|srcset|href)=\"[^\"]*\"", " ", prose)
            for pat, fix in SLOP:
                for m in re.finditer(rf"(?<![\w-])(?:{pat})(?![\w-])", prose, re.I):
                    if m.start() and prose[m.start() - 1] in "\"'“‘«": continue  # quoting the word, not using it
                    self.add("warn", i, f"empty claim: {m[0]!r}", "It tells the reader nothing they can check.", fix)
            for m in re.finditer(rf"(?<![\w\"“-])(?:{CLAIMS})(?![\w-])", prose, re.I):
                lo, hi = i - 1, i - 1
                while lo and src[lo - 1].strip(): lo -= 1
                while hi + 1 < len(src) and src[hi + 1].strip(): hi += 1
                if not re.search(r"\d", " ".join(src[lo:hi + 1])):
                    self.add("warn", i, f"claim without evidence: {m[0]!r}", "A speed or quality claim needs a number or a link.", "Give the measurement, or cut the claim.")

    def intro(self):
        body = self.d["nocode"]
        subs = [h for h in self.d["headings"] if h[0] >= 2]
        head = "\n".join(body.split("\n")[: (subs[0][2] - 1) if subs else None])
        alts = " ".join(a for _, a, ln in self.d["images"] if a and len(a.split()) >= 5 and ln <= head.count("\n") + 1)
        t = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>|^\s{0,3}#.*$|^\s*\|.*$|^\s*\[[^\]]+\]:.*$|^\s*[-=]{3,}\s*$", " ", head, flags=re.M)
        t = re.sub(r"\[([^\]]*)\](\([^)]*\)|\[[^\]]*\])", r"\1", t)
        words = re.sub(r"[*_>`·]", " ", t).split()
        intro = " ".join(words[:60])
        if len(words) < 5 and not alts:
            self.add("warn", 1, "no opening sentence says what this is", "A reader decides in seconds whether to stay.", "Under the title, say what it is and for whom, in one sentence.")
        elif re.match(r"(welcome to|this is (my|a|the) (project|repo\w*)\b|this (repo\w*|project) (contains|is for)|hello|hi\b|merhaba|hoş ?geldin)", intro, re.I):
            self.add("warn", 1, f"vague opening: {intro[:60]!r}", "The first words should name the thing and what it does.", "Start with '<Name> is a ... that ...'.")

    def commands(self):
        files = look.files_of(self.root)
        scripts, targets, bases = set(), set(), {f.rsplit("/", 1)[-1] for f in files}
        pkgs = [f for f in files if f.endswith("package.json")]
        for f in pkgs: scripts |= set((look.loads(look.read(self.root, f)).get("scripts") or {}))
        makes = [f for f in files if f.rsplit("/", 1)[-1] in ("Makefile", "makefile", "GNUmakefile")]
        for f in makes: targets |= set(re.findall(r"^([A-Za-z0-9_][\w./-]*)\s*:(?!=)", look.read(self.root, f), re.M))
        for b in self.d["blocks"]:
            if b["lang"] not in ("", "bash", "sh", "shell", "console", "zsh", "shellsession"): continue
            cwd, elsewhere = self.dir, False
            for ln, raw in b["lines"]:
                if b["lang"] in ("console", "shellsession") and not raw.lstrip().startswith("$"): continue
                for cmd in re.split(r"&&|\|\||;|\|", re.sub(r"(^|\s)#.*", "", raw)):
                    w = cmd.strip().lstrip("$").split()
                    while w and (re.match(r"\w+=", w[0]) or w[0] in ("sudo", "time")): w = w[1:]
                    if not w: continue
                    if re.search(r"[<>{}$*]|\.\.\.", " ".join(w[:4])): continue
                    if w[0] == "cd" and len(w) > 1:
                        n = cwd / w[1]
                        cwd, elsewhere = (n, False) if n.is_dir() else (self.dir, False)
                    elif w[0] in ("git", "npx", "degit") and len(w) > 2 and w[1] in ("clone", "create"): elsewhere = False
                    elif w[0] in ("npm", "pnpm", "yarn", "bun") and len(w) > 1:
                        if w[1] in ("create", "init"): elsewhere = True; continue
                        if "-g" in w or "--prefix" in w or "-w" in w or "--filter" in w: continue
                        name = w[2] if w[1] in ("run", "run-script") and len(w) > 2 else w[1] if w[1] in ("start", "dev", "build", "test") and not (w[0] == "bun" and w[1] in ("test", "build")) else None
                        if name and not name.startswith("-") and pkgs and name not in scripts and name != "start" and not elsewhere:
                            self.add("error", ln, f"{w[0]} script {name!r} is not in package.json", "The command fails when copied.", "Use one of: " + (", ".join(sorted(scripts)[:12]) or "none declared"))
                    elif w[0] == "make" and len(w) > 1 and not w[1].startswith("-") and "=" not in w[1]:
                        if makes and w[1] not in targets: self.add("warn", ln, f"make target {w[1]!r} is not in the Makefile", "The command may fail when copied.", "Check the target name.")
                    else:
                        f = None
                        if w[0] in ("python", "python3", "node", "bash", "sh", "deno", "ruby") and len(w) > 1 and re.fullmatch(r"[\w./-]+\.(py|js|mjs|ts|sh|rb)", w[1]): f = w[1]
                        elif w[0].startswith("./") and len(w[0]) > 2: f = w[0]
                        elif w[0] in ("pip", "pip3") and "-r" in w and w.index("-r") + 1 < len(w): f = w[w.index("-r") + 1]
                        if f and not elsewhere and not re.search(r"(^|/)(build|dist|out|target|bin|\.venv|venv|node_modules)/|^~|^/|://", f) and not (cwd / f).exists() and not (self.root / f).exists():
                            if f.rsplit("/", 1)[-1] in bases: self.add("note", ln, f"{f} is not at this path", "Readers run commands from the top of the repo.", "Add the cd, or give the full path.")
                            else: self.add("error", ln, f"command runs a file that does not exist: {f}", "It fails when copied.", "Fix the name, or show the step that creates it.")

    def project_facts(self):
        if self.kind != "project" or self.dir != self.root: return
        files = look.files_of(self.root)
        used, _ = look.env_names(self.root, files)
        missing = [k for k in sorted(used) if not re.search(rf"(?<![A-Z0-9_]){k}(?![A-Z0-9_])", self.text)]
        documented = [f for f in files if re.search(r"(^|/)(\.env\.(example|sample)|env\.example|docs/.*(config|env)[\w-]*\.md)$", f, re.I)]
        linked = any(d in self.text for d in documented)
        if missing and not linked:
            self.add("note" if len(used) > 12 else "warn", 1, "environment variables used in code but not in the README: " + ", ".join(missing[:10]) + (f" and {len(missing) - 10} more" if len(missing) > 10 else ""),
                     "Setup fails without them.", "Add a table: name, what it is for, where to get it, required or not.")
        lic = [f for f in files if re.fullmatch(r"(licen[cs]e|copying|unlicense)([-.][\w.-]+)?", f, re.I)]
        sec = re.search(r"^#{1,4}\s*(licen[cs]e|lisans)\b.*\n((?:.*\n?){1,6})|licen[cs]ed under[^\n]*(\n[^\n]+)?", self.d["body"], re.I | re.M)
        if not lic:
            self.add("warn", 1, "no LICENSE file", "Without one, others may not legally use, copy or change the code.", "Add a LICENSE file (choosealicense.com) and name it in the README.")
        elif sec:
            named = lambda t: {n for n, p in (("MIT", r"\bMIT\b"), ("Apache", r"\bApache\b"), ("AGPL", r"\bAGPL|Affero"), ("GPL", r"(?<![AL])\bGPL|(?<!Lesser )(?<!Affero )General Public"), ("BSD", r"\bBSD\b"), ("MPL", r"\bMPL\b|Mozilla Public")) if re.search(p, t)}
            said = named(sec[0])
            have = set().union(*[named(look.spdx(look.read(self.root, f))) for f in lic])
            if said and have and not said & have:
                self.add("error", self.d["body"].count("\n", 0, sec.start()) + 1, f"README says {', '.join(sorted(said))} but the LICENSE file is {', '.join(sorted(have))}", "The reader cannot know the real terms.", "Make them agree.")

    def private(self):
        for i, ln in enumerate(self.text.split("\n"), 1):
            for pat in SECRETS:
                m = re.search(pat, ln)
                if m and not re.search(r"x{6,}|\.\.\.|example|your", m[0], re.I):
                    self.add("error", i, f"looks like a secret key: {m[0][:8]}…", "A published key is used by strangers within minutes.", "Remove it, revoke the key, and clean the history.")
            m = re.search(r"(?<![\w.+-])[\w.+-]+@(?!example\.|users\.noreply|noreply)[\w-]+(\.[\w-]+)*\.(com|org|net|edu|io|dev|tr|co|me|ai|uk|de)(?![\w/.-])", ln)
            if m and not re.search(r"git@|ssh ", ln): self.add("note", i, f"e-mail address on the page: {m[0]}", "Spam robots collect addresses.", "Keep it only if you mean it to be public.")
            m = re.search(r"(?<![\w/.])\+\d{1,3}[ .-]?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{2}[ .-]?\d{2}(?!\d)", ln)
            if m: self.add("note", i, f"phone number on the page: {m[0]}", "It will be copied and indexed.", "Remove it unless you mean it.")

    def repeats(self):
        """Blocks that show what GitHub already shows on the same page."""
        prof = self.kind == "profile"; rules = ON_PROFILE if prof else ON_PROJECT; where = "profile" if prof else "repository page"
        for url, alt, ln in self.d["images"]:
            for pat, what, shown in rules:
                if re.search(pat, f"{url} {alt or ''}", re.I): self.add("error" if prof else "warn", ln, f"repeats the page: {what}", f"GitHub already shows {shown} on the same {where}.", "Remove it, drawn or not. Use the space for something the page does not show."); break
        for level, t, ln in self.d["headings"]:
            for pat, what, shown in rules:
                if prof and re.search(pat, t, re.I): self.add("error", ln, f"repeats the page: {what}", f"GitHub already shows {shown} on the same {where}.", "Remove the section."); break
        if not prof: return
        for level, t, ln in self.d["headings"]:
            if re.search(r"^\W*((my|some|featured|selected|recent|other|top|öne çıkan|bazı|son) )?(open[- ]source )?(projects?|repos(itories)?|projeler(im|imden)?|repolar(ım)?)\b", t, re.I):
                self.add("error", ln, f"introduces projects: {t[:40]}", "The profile is about the person. A project is introduced in its own README.", "Remove the section. Say in one sentence what kind of things they make.")
        owners = {x.split("/")[0] for x in self.pinned}; repos = {}
        for u, ln in [*self.d["links"], *[(u, l) for u, _, l in self.d["images"]]]:
            m = re.match(r"https?://github\.com/([\w-]+)/([\w.-]+)/?$", u)
            if m and (m[1].lower() in owners or f"{m[1]}/{m[2]}".lower() in self.pinned): repos.setdefault(m[2].lower(), ln)
        if repos:
            self.add("error" if len(repos) > 2 else "warn", min(repos.values()), f"points at {len(repos)} of their own repos: {', '.join(sorted(repos))}", "Pins already show them, and each project has its own README.", "Write about the person here. Move the introduction to the project's README.")

    def required(self):
        """Is the information a reader needs here? Looks at the README and the alt text of its pictures."""
        if self.kind == "profile": 
            need = ["who", "contact"]; words = re.sub(r"https?://\S+", " ", self.text)
            have = [k for k, pat in PERSON.items() if re.search(pat, words, re.I)]
            if len(have) < 3:
                self.add("warn", 1, "says little about the person" + (f" (found only: {', '.join(have)})" if have else ""), "A profile README is the one place for what GitHub does not show.", "Ask them. Missing: " + ", ".join(k for k in PERSON if k not in have) + ".")
            tools = {m[0].lower() for m in TOOLS.finditer(words)}
            if len(tools) < 3: self.add("warn", 1, "no tech stack" + (f" (found only: {', '.join(sorted(tools))})" if tools else ""), "People who hire or team up look for it, and language bars do not show frameworks, databases or AI tools.", "Draw one card with the tools they really used, grouped by job, and name them in the alt text.")
        else:
            need = ["what", "install", "licence"] + ([] if self.types else ["usage"])
            for t in self.types:
                if t not in BY_TYPE: self.add("note", 1, f"unknown type {t!r}", "No checklist for it.", "Use one of: " + ", ".join(BY_TYPE))
                need += BY_TYPE.get(t, "").split()
            if "dataset" in self.types or "learning" in self.types and "library" not in self.types: need = [n for n in need if n not in ("install", "usage")]
        for n in dict.fromkeys(need):
            if n in ("what", "who"):
                if n == "who" and len(re.findall(r"\w{3,}", re.sub(r"<[^>]+>|\([^)]*\)", " ", self.d["nocode"]) + " ".join(a or "" for _, a, _ in self.d["images"]))) < 12:
                    self.add("warn", 1, "the profile does not say who you are or what you do", "Pictures without words say nothing to search and screen readers.", "Write one sentence, or give the hero image a full alt text.")
                continue
            pat, level, why = NEED[n]
            if not re.search(pat, self.text, re.I | re.M):
                self.add(level, 1, f"missing: {n}", why, f"Add a short '{n}' section." if n not in ("screenshot", "code") else f"Add a {n if n == 'screenshot' else 'code example'}.")

    def external_links(self):
        urls = {}
        for u, ln in [*self.d["links"], *[(u, l) for u, _, l in self.d["images"]]]:
            if u.startswith("http") and not re.search(r"//(localhost|127\.|0\.0\.0\.0|10\.|192\.168\.|\[)|[<>{}$]|/issues/new", u): urls.setdefault(u, ln)
        for i, (u, ln) in enumerate(urls.items()):
            if i >= 60: self.add("note", ln, f"only 60 of {len(urls)} external links were checked", "To be polite to servers.", "Check the rest by hand."); break
            code = status(u)
            if code in (404, 410): self.add("error", ln, f"dead link ({code}): {u}", "The reader hits an error page.", "Update or remove it.")
            elif code is None or code >= 500: self.add("note", ln, f"could not check: {u}", "The server did not answer.", "Open it by hand.")
            time.sleep(.3)


def status(url):
    for method in ("HEAD", "GET"):
        try:
            with look.urlopen(urllib.request.Request(url, method=method, headers={"User-Agent": "readmath-link-check"}), 10) as r: return r.status
        except urllib.error.HTTPError as e:
            if method == "GET": return e.code
        except (OSError, ValueError): return None
