import sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "readmath" / "scripts"))
from readmath.check import check, slug
from readmath import preview

GOOD = """# tool

tool turns a CSV file into a chart from the command line.

## Install

```sh
npm install
npm run build
```

## Usage

Run `make chart`. See [the licence](LICENSE) and [install](#install).

## Licence

MIT
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.write("LICENSE", "Permission is hereby granted, free of charge")
        self.write("package.json", '{"scripts": {"build": "x"}}')

    def write(self, name, text):
        p = self.root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8"); return p

    def messages(self, text, level=None, **kw):
        return " | ".join(f["message"] for f in check(self.write("README.md", text), **kw) if level in (None, f["level"]))


class Check(Base):
    def test_good_readme_is_clean(self):
        self.assertEqual(self.messages(GOOD, types=["cli"]), "")

    def test_broken_links_anchors_and_case(self):
        m = self.messages(GOOD + "\n[a](nope.md) [b](#nowhere) [c](license) ![d chart of sales](img/x.png)\n", "error")
        for part in ("nope.md", "#nowhere", "letter case", "img/x.png"): self.assertIn(part, m)

    def test_links_inside_code_are_ignored(self):
        self.assertEqual(self.messages(GOOD + "\n```md\n[a](nope.md) seamless <script>\n```\nUse `[b](gone)` here.\n"), "")

    def test_github_pages_are_not_files(self):
        self.assertEqual(self.messages(GOOD + "\n[bugs](../../issues) [new](../../issues/new?title=a)\n", "error"), "")

    def test_images_svg_and_picture(self):
        self.write("a.svg", '<svg><script>1</script><style>@keyframes k{}</style><image href="https://e.com/x.png"/></svg>')
        m = self.messages(GOOD + '\n<img src="a.svg">\n<picture><source media="(prefers-color-scheme: dark)" srcset="dark.svg"><img src="a.svg" alt="image_1"></picture>\n')
        for part in ("without alt", "<script>", "external file", "reduced motion", "dark.svg", "does not describe"): self.assertIn(part, m)

    def test_slop_and_claims_in_two_languages(self):
        m = self.messages(GOOD + "\nA seamless, cutting-edge tool.\n\nYenilikçi çözümler sunar.\n\nIt is blazing fast.\n", "warn")
        for part in ("seamless", "cutting-edge", "Yenilikçi çözümler", "without evidence"): self.assertIn(part, m)
        self.assertEqual(self.messages(GOOD + '\nIt is blazing fast: 3 ms.\n\nWe ban "seamless".\n\n<!-- readmath: off -->\nsynergy\n<!-- readmath: on -->\n'), "")

    def test_commands(self):
        m = self.messages(GOOD + "\n```bash\nnpm run deploy\npython3 gone.py\ncd repo && npm run build\n```\n", "error")
        self.assertIn("'deploy'", m); self.assertIn("gone.py", m); self.assertNotIn("'build'", m)

    def test_env_licence_secrets(self):
        self.write("app.py", "import os\nos.getenv('SERVICE_TOKEN')")
        m = self.messages(GOOD.replace("MIT", "Apache-2.0") + "\nkey: ghp_" + "a1B2" * 9 + "\n")
        for part in ("SERVICE_TOKEN", "LICENSE file is MIT", "secret key"): self.assertIn(part, m)

    def test_intro_headings_leftovers(self):
        m = self.messages("# x\n\n## 🚀 Features\n\n#### deep\n\nTODO\n")
        for part in ("no opening sentence", "emoji heading", "jumps", "unfinished", "missing: install"): self.assertIn(part, m)

    def test_type_and_profile_requirements(self):
        self.assertIn("missing: evaluation", self.messages(GOOD, types=["ai model"]))
        hero = '<img src="h.svg" alt="I write programs for the analytical engine. I was a student of mathematics in London and I love how looms and numbers meet. Tech stack: Python, SQL, Docker.">\n\n[engine](https://github.com/ada/engine) [mail](https://linkedin.com/in/ada)\n'
        self.write("h.svg", "<svg/>")
        self.assertEqual(self.messages(hero, kind="profile"), "")

    def test_slug(self):
        seen = {}
        self.assertEqual(slug("Voice and `consent`!", seen), "voice-and-consent")
        self.assertEqual(slug("Voice and consent", seen), "voice-and-consent-1")
        self.assertEqual(slug("Kurulum & Çalıştırma", {}), "kurulum--çalıştırma")


class Preview(Base):
    def test_picture_follows_theme_and_width(self):
        body = ('<picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="md.svg"><source media="(prefers-color-scheme: dark)" srcset="d.svg">'
                '<img src="l.svg" alt="x"></picture>')
        for theme, width, want in (("dark", 390, "md.svg"), ("dark", 1012, "d.svg"), ("light", 390, "l.svg")):
            self.assertIn("/" + want, preview.adapt(body, theme, width, self.root, self.root))

    def test_untrusted_html_is_defused(self):
        out = preview.adapt('<script>x()</script><img src="../../etc/passwd" onerror="x()">', "light", 1012, self.root, self.root)
        self.assertNotIn("script", out); self.assertNotIn("onerror", out); self.assertNotIn("passwd", out)

    def test_offline_markdown(self):
        body, who = preview.render_markdown("# T\n\n- [x] a\n\n| a | b |\n|---|---|\n| 1 | **2** |\n\n<picture><img src='a.svg'></picture>\n", offline=True)
        self.assertEqual(who, "local")
        for part in ("<h1>T</h1>", "☑ a", "<td><strong>2</strong></td>", "<picture>"): self.assertIn(part, body)


if __name__ == "__main__":
    unittest.main()
