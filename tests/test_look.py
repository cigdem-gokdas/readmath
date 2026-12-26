import base64, json, sys, tempfile, unittest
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
    def api(self, **files):
        class A:
            def get(self, path, data=None):
                for name, text in files.items():
                    if path == f"repos/ada/ada/contents/tools/readme_{name}": return {"content": base64.b64encode(text.encode()).decode()}
                raise look.Missing(path)
        return A()

    def test_states(self):
        both = {"style.py": "X = 1", "taste.md": "- Never: çerçeve"}
        self.assertEqual(look.style("ada", api=self.api())["state"], "first time")
        self.assertEqual(look.style("ada", api=self.api(**{"style.py": "X = 1"}))["state"], "no taste notes")
        self.assertEqual(look.style("ada", api=self.api(**{"taste.md": "a"}))["state"], "no style file")
        r = look.style("@ada", api=self.api(**both)); self.assertEqual((r["state"], r["taste"]), ("ready", "- Never: çerçeve"))

    def test_copy_does_not_replace_another_file(self):
        with tempfile.TemporaryDirectory() as d:
            look.style("ada", d, self.api(**{"style.py": "X = 1"})); f = Path(d) / "tools/readme_style.py"; self.assertEqual(f.read_text(encoding="utf-8"), "X = 1")
            with self.assertRaises(look.LookError): look.style("ada", d, self.api(**{"style.py": "X = 2"}))
            self.assertEqual(f.read_text(encoding="utf-8"), "X = 1")

    def test_a_failure_is_not_a_first_time(self):
        api = self.api(); api.get = mock.Mock(side_effect=look.RateLimited("GitHub rate limit reached."))
        with self.assertRaises(look.RateLimited): look.style("ada", api=api)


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
