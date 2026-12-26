import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills/readmath/scripts"))
from readmath import render, themes
from readmath.things import KINDS, architecture


class Things(unittest.TestCase):
    def test_every_thing_draws_without_a_background(self):
        nodes = {k: (k, k, "note", i % 6, i // 6) for i, k in enumerate(KINDS)}
        with tempfile.TemporaryDirectory() as d:
            tag = render(architecture(nodes, [("phone", "browser", "asks"), ("phone", "photo")]), "a", themes("#336699"), (860, 850), d, "all things", (740, 850))
            self.assertIn("prefers-color-scheme", tag)
            for f in Path(d).glob("*.svg"): self.assertNotIn('<rect x="0" y="0"', f.read_text(encoding="utf-8"))

    def test_unknown_thing_names_the_known_ones(self):
        with self.assertRaisesRegex(ValueError, "phone"), tempfile.TemporaryDirectory() as d:
            render(architecture({"a": ("dragon", "A", "", 0, 0)}, []), "a", themes("#336699"), (200, 200), d, "x")


if __name__ == "__main__": unittest.main()
