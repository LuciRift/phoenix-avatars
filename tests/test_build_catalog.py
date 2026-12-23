import datetime, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from build_catalog import build

HEAD = "id,name,creator,category,tags,devices,about,added\n"
DAY = datetime.date(2026, 12, 22)
def aid(n): return f"avtr_{n:08x}-0000-4000-8000-{n:012x}"
def line(n, name="Fox", by="Someone", cat="Animal", tags="", on="pc", about="", added="2026-12-01"): return f'{aid(n)},{name},{by},{cat},{tags},{on},{about},{added}\n'

class Catalog(unittest.TestCase):
    def problems(self, text, **settings): return build(HEAD + text, settings, DAY)[1]
    def good(self, text, **settings):
        c, bad = build(HEAD + text, settings, DAY); self.assertEqual(bad, []); return c
    def test_empty(self): self.assertEqual(self.good("")["avatars"], [])
    def test_sorted_and_newest(self):
        c = self.good(line(1, "zebra", added="2026-01-01") + line(2, "Ape", added="2026-02-01") + line(3, "moth", added="2026-03-01"))
        self.assertEqual([a["name"] for a in c["avatars"]], ["Ape", "moth", "zebra"]); self.assertEqual(c["newest"], [1, 0, 2])
    def test_link_works_as_id(self): self.assertEqual(self.good(line(5).replace(aid(5), "https://vrchat.com/home/avatar/" + aid(5)))["avatars"][0]["id"], aid(5))
    def test_devices(self): self.assertEqual([a["on"] for a in self.good(line(1, "a", on="pc") + line(2, "b", on="quest") + line(3, "c", on="pc quest"))["avatars"]], [1, 2, 3])
    def test_mistakes_are_reported(self):
        for text, word in ((line(1).replace("avtr_", "x"), "no avatar ID"), (line(1) + line(1), "same avatar"), (line(1, by=""), "credit"), (line(1, name=""), "name is missing"), (line(1, on="xbox"), "devices"), (line(1, on=""), "devices"), (line(1, added="1.2.26"), "added"), (line(1, name="<b>x"), "not allowed"), (line(1, about="a,b"), "too many columns"), (line(1, "a", cat="Robot") + line(2, "b", cat="robot"), "two ways"), ("".join(line(i, cat=f"C{i}") for i in range(9)), "categories")):
            with self.subTest(word): self.assertTrue(any(word in p for p in self.problems(text)), self.problems(text))
    def test_missing_column(self): self.assertIn("missing column", build("id,name\n", {}, DAY)[1][0])
    def test_blocked_is_left_out(self): self.assertEqual(self.good(line(1) + line(2, "b"), blocked=[aid(1)])["avatars"][0]["name"], "b")
    def test_featured_must_exist(self): self.assertTrue(self.problems(line(1), featured=[aid(2)])); self.good(line(1), featured=[aid(1)])
    def test_large(self): self.assertEqual(len(self.good("".join(line(i, f"Avatar {i}") for i in range(5000)))["newest"]), 5000)

if __name__ == "__main__": unittest.main()
