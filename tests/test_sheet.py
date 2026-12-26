import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills/readmath/scripts"))
from readmath import themes
from readmath.svg import Sheet, picture


class SheetTest(unittest.TestCase):
    def faint(self, **k):
        s = Sheet(300, 80, themes("#0f766e")["light"], "x"); s.rect(0, 0, 300, 80, "#220011"); s.text("pale", 20, 40, 16, "#ffe9ee", **k)
        return any("faint" in p for p in s.problems())
    def test_contrast_uses_what_is_under_the_text(self): self.assertFalse(self.faint(on="#220011")); self.assertTrue(self.faint(on="#ffffff"))
    def test_picture_starts_at_the_margin(self): self.assertTrue(picture("a", "b", 860).startswith("<picture>"))
