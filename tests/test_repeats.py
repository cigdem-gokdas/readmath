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
    def test_pinned_card_but_not_a_story(self):
        card = "[![tool](https://x.dev/a.svg)](https://github.com/ada/tool)"
        story = "I wrote [tool](https://github.com/ada/tool) because my grandmother could not read her pill box, and now two clinics near her use it every day."
        self.assertTrue(any("pinned" in m for m in run(card, pinned=["ada/tool"]))); self.assertFalse(any("pinned" in m for m in run(story, pinned=["ada/tool"])))
    def test_person(self):
        self.assertTrue(any("little about the person" in m for m in run("# Ada\n\nPython, Go")))
        self.assertFalse(any("little about the person" in m for m in run("I build looms. I studied at a university, moved from weaving, and I am learning Rust because I love patterns.")))
    def test_project(self):
        self.assertTrue(any("repeats the page" in m for m in run("![stars](https://img.shields.io/github/stars/a/b)", kind="project")))
