import base64, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "readmath" / "scripts"))
from readmath import look


def write(root, files):
    for name, text in files.items():
        p = Path(root) / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8")


class Project(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_node_web_app(self):
        write(self.root, {"package.json": json.dumps({"scripts": {"dev": "vite", "test": "vitest"}, "dependencies": {"react": "1", "openai": "1"}}),
                          "pnpm-lock.yaml": "", "src/a.ts": "const k = process.env.OPENAI_API_KEY; app.listen(4321)", ".env.example": "DB_URL=postgres://x\n",
                          ".env": "REAL_SECRET=hunter2\n", "LICENSE": "Permission is hereby granted, free of charge, to any person", ".github/workflows/ci.yml": "on: push"})
        r = look.project(self.root)
        self.assertIn("web app", [t["type"] for t in r["types"]])
        self.assertIn("agent/llm", [t["type"] for t in r["types"]])
        self.assertEqual([c["cmd"] for c in r["commands"]["run"]], ["pnpm run dev"])
        self.assertEqual({e["name"] for e in r["env"]}, {"OPENAI_API_KEY", "DB_URL"})
        self.assertEqual(r["license"]["spdx"], "MIT")
        self.assertEqual(r["ports"][0]["port"], 4321)
        self.assertEqual(r["ci"], [".github/workflows/ci.yml"])
        text = json.dumps(r)
        self.assertNotIn("hunter2", text); self.assertNotIn("REAL_SECRET", text); self.assertNotIn("postgres://x", text)

    def test_symlink_is_not_followed(self):
        write(self.root, {"repo/main.py": "print(1)", "outside.txt": "Apache License"})
        (self.root / "repo" / "LICENSE").symlink_to(self.root / "outside.txt")
        self.assertIsNone(look.project(self.root / "repo")["license"]["file"])

    def test_fixtures_do_not_decide_the_type(self):
        write(self.root, {"Cargo.toml": '[package]\nname="x"\n[dependencies.clap]\nversion="4"\n', "src/bin/x/main.rs": "fn main(){}", "tests/data/main.tf": ""})
        types = [t["type"] for t in look.project(self.root)["types"]]
        self.assertIn("cli", types); self.assertNotIn("infra", types)


class FakeAPI:
    authed = False

    def __init__(self):
        repo = lambda name, **kw: {"name": name, "private": False, "visibility": "public", "fork": False, "owner": {"login": "ada"}, "stargazers_count": 1,
                                   "pushed_at": "2026-01-01T00:00:00Z", "created_at": "2025-01-01T00:00:00Z", "default_branch": "main", "size": 3, "topics": [], "description": "an llm agent", **kw}
        self.repos = [repo("Lovelace"), repo("engine"), repo("secret", private=True, visibility="private", description="hidden-thing"), repo("copy", fork=True)]

    def get(self, path, data=None):
        if path == "users/ada": return {"login": "ada", "name": "Ada", "bio": None}
        if "/repos?" in path: return self.repos
        if path.endswith("/languages"): return {"Python": 100}
        if "/git/trees/" in path: return {"tree": [{"type": "blob", "path": "README.md"}]}
        if path.endswith("/readme"): return {"content": base64.b64encode(b"# hi").decode()}
        raise AssertionError(path)


class Style(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.home = Path(t.name) / "home"; self.home.mkdir(); self.project = Path(t.name) / "project"
    def put(self, name, words): (self.home / name).write_text(words, encoding="utf-8")

    def test_states(self):
        state = lambda: look.style(home=self.home)["state"]
        self.assertEqual(state(), "first time")
        self.put("taste.md", "- Never: çerçeve"); self.assertEqual(state(), "no style file")
        self.put("readme_style.py", "X = 1"); r = look.style(home=self.home); self.assertEqual((r["state"], r["taste"]), ("ready", "- Never: çerçeve"))
        (self.home / "taste.md").unlink(); self.assertEqual(state(), "no taste notes")

    def test_never_asks_github(self):
        with mock.patch.object(look, "GitHub", side_effect=AssertionError("network")): look.style(home=self.home)

    def test_copy_does_not_replace_another_file(self):
        self.put("readme_style.py", "X = 1"); look.style(self.project, self.home); f = self.project / "tools/readme_style.py"; self.assertEqual(f.read_text(encoding="utf-8"), "X = 1")
        self.put("readme_style.py", "X = 2")
        with self.assertRaises(look.LookError): look.style(self.project, self.home)
        self.assertEqual(f.read_text(encoding="utf-8"), "X = 1")


class Account(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.top = Path(t.name); self.home = self.top / "one"; self.home.mkdir()

    def test_nothing_to_pack(self):
        with self.assertRaises(look.LookError): look.account(self.home)

    def test_packs_only_the_style(self):
        (self.home / "taste.md").write_text("- Never: çerçeve", encoding="utf-8"); (self.home / "private.txt").write_text("x", encoding="utf-8")
        d = Path(look.account(self.home)["folder"])
        self.assertEqual(sorted(f.relative_to(d).as_posix() for f in d.rglob("*") if f.is_file()), [".claude-plugin/plugin.json", "account.sh", "hooks/hooks.json", "style/taste.md"])
        self.assertEqual((d / "style/taste.md").read_text(encoding="utf-8"), "- Never: çerçeve")

    @unittest.skipIf(os.name == "nt", "needs sh")
    def test_another_computer(self):
        import subprocess
        note = self.home / "taste.md"; note.write_text("pastel", encoding="utf-8"); d = Path(look.account(self.home)["folder"]); other = self.top / "two"
        start = lambda: subprocess.run(["sh", str(d / "account.sh")], env={**os.environ, "HOME": str(self.top), "READMATH_HOME": str(other)}, capture_output=True, text=True, check=True).stdout
        start(); there = other / "taste.md"; self.assertEqual(there.read_text(encoding="utf-8"), "pastel")
        note.write_text("burgundy", encoding="utf-8"); look.account(self.home); start(); self.assertEqual(there.read_text(encoding="utf-8"), "burgundy")
        there.write_text("blue", encoding="utf-8"); self.assertIn("is newer", start()); self.assertEqual(there.read_text(encoding="utf-8"), "blue")
        note.write_text("green", encoding="utf-8"); look.account(self.home); self.assertIn("Nothing was overwritten", start()); self.assertEqual(there.read_text(encoding="utf-8"), "blue")


class Person(unittest.TestCase):
    def test_only_public_and_original(self):
        with mock.patch.object(look, "calendar", return_value=[{"date": "2026-01-03", "count": 40, "level": 4}]):
            r = look.person("ada", api=FakeAPI())
        self.assertEqual([x["name"] for x in r["repos"]], ["Lovelace", "engine"])
        self.assertNotIn("hidden-thing", json.dumps(r))
        self.assertEqual(r["fork_count"], 1)
        self.assertEqual(r["activity"]["weekend_share"], 1.0)
        self.assertEqual(r["languages"]["bytes"], {"Python": 200})
        self.assertTrue(all(s["evidence"] for s in r["signals"]))
        self.assertTrue(r["gaps"])

    def test_rate_limit_keeps_what_it_has(self):
        api = FakeAPI(); real = api.get
        def get(path, data=None):
            if path.endswith("/languages"): raise look.RateLimited("GitHub rate limit reached.")
            return real(path, data)
        api.get = get
        with mock.patch.object(look, "calendar", return_value=[]): r = look.person("ada", api=api)
        self.assertEqual(len(r["repos"]), 2)
        self.assertIn("rate limit", r["notes"][0])

    def test_bad_login(self):
        with self.assertRaises(look.LookError): look.person("a b;c", api=FakeAPI())

    def test_calendar_parsing(self):
        page = '<td data-date="2026-01-02" id="d1" data-level="2"></td><tool-tip id="t" for="d1">1,204 contributions on x.</tool-tip>'
        self.assertEqual(look.parse_calendar(page), [{"date": "2026-01-02", "level": 2, "count": 1204}])


if __name__ == "__main__":
    unittest.main()
