import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills/readmath/scripts"))
from readmath.check import check


def run(text, **k):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "README.md"; f.write_text(text, encoding="utf-8")
        return [x["message"] for x in check(f, k.pop("kind", "profile"), **k)]


class Repeats(unittest.TestCase):
    def test_contributions_in_any_style(self):
        for alt in ("My GitHub contributions in the last 12 months, one flower a day", "210 contributions in bloom", "Current streak"):
            self.assertTrue(any("repeats the page" in m for m in run(f"![{alt}](https://x.dev/a.svg)")), alt)
    def test_projects_belong_in_their_own_readme(self):
        card = "[![tool](https://x.dev/a.svg)](https://github.com/ada/tool)"
        self.assertTrue(any("their own repos" in m for m in run(card, pinned=["ada/tool"])))
        self.assertTrue(any("introduces projects" in m for m in run("## Projelerim\n\nx"))); self.assertTrue(any("introduces projects" in m for m in run("## Featured projects\n\nx")))
        self.assertFalse(any("own repos" in m for m in run("I wrote a module for [looms](https://github.com/bob/looms).", pinned=["ada/tool"])))
    def test_person(self):
        self.assertTrue(any("little about the person" in m for m in run("# Ada\n\nPython, Go")))
        self.assertFalse(any("little about the person" in m for m in run("I build looms. I studied at a university, moved from weaving, and I am learning Rust because I love patterns.")))
    def test_tech_stack_is_required(self):
        self.assertTrue(any("no tech stack" in m for m in run("I build looms.")))
        self.assertFalse(any("no tech stack" in m for m in run("![Tech stack. Languages: Python, C++. Mobile: React Native.](https://x.dev/a.svg)")))
        self.assertFalse(any("no tech stack" in m for m in run("# tool", kind="project")))
    def test_project(self):
        self.assertTrue(any("repeats the page" in m for m in run("![stars](https://img.shields.io/github/stars/a/b)", kind="project")))
