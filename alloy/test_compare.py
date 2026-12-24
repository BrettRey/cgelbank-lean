"""Regression checks. Run from anywhere with python3 alloy/test_compare.py."""
import re
import unittest

from compare import HERE, search, suite
from display import page


class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = suite(11)
        cls.rows = cls.report["results"]

    def test_minima(self):
        for name, expected in {
            "subject": (4, None, 6), "stranding": (None, 7, 4),
            "dependency": (10, None, 11), "fusion": (9, 10, 10),
            "ordering": (9, None, 7), "collision": (10, None, 7),
            "projection": (None, 8, 5), "paths": (None, 10, 5),
            "objects": (9, None, 8), "supplements": (None, 8, 6),
            "inversion": (11, None, 10), "indexing": (10, None, 10),
            "verbs": (6, None, 7), "numerals": (5, None, 7)
        }.items():
            actual = tuple(min(self.rows[name+"_"+d]["sizes"], default=None)
                           for d in ("removed","added","control"))
            self.assertEqual(actual, expected, name)

    def test_export(self):
        html = page(self.report)
        for name, row in self.rows.items():
            self.assertEqual(bool(row["sizes"]), bool(row["trees"]))
            for tag, tree in row["trees"].items():
                self.assertEqual(tree.count("("), min(row["sizes"]))
                self.assertEqual(tree.count("("), tree.count(")"))
                self.assertIn(f'{name}-{tag}.cgel', html)
        self.assertIn(":Subj (Coordinator", self.rows["subject_removed"]["trees"]["A"])
        self.assertIn(":Marker-Head (Sdr", self.rows["stranding_added"]["trees"]["A"])
        self.assertIn(":Head (x / GAP)", self.rows["dependency_removed"]["trees"]["A"])

    def test_structures(self):
        def tree(name):
            return self.rows[name]["trees"]["A"]
        self.assertIn("# text = from Boston to Providence\n", tree("paths_added"))
        self.assertIn("# text = quickly eat apples\n", tree("projection_added"))
        self.assertIn(":Supplement (AdvP", tree("supplements_added"))
        self.assertIn(":Prenucleus (x / VP", tree("inversion_removed"))
        self.assertEqual(tree("indexing_removed").replace("x / NP", "NP"),
                         tree("inversion_control"))
        for name, text in [("objects", "give Kim books"), ("verbs", "sing and dance")]:
            for suffix in ("_removed", "_control"):
                self.assertIn("# text = " + text + "\n", tree(name + suffix))
        self.assertIn("# text = twenty one\n", tree("numerals_removed"))
        self.assertIn("# text = one hundred one\n", tree("numerals_control"))

    def test_collision(self):
        a,b = self.rows["collision_removed"]["trees"].values()
        self.assertNotEqual(a,b)
        erase = lambda text: re.sub(":(Mod|Det)-Head ", ":Head ", text)
        self.assertEqual(erase(a), erase(b))

    def test_distinct_attachments(self):
        trees = [self.rows[key]["trees"]["A"] for key in
                 ("fusion_removed","fusion_added","fusion_control","ordering_removed")]
        self.assertEqual(len(set(trees)), 4)
        self.assertTrue(all("# text = the living dead\n" in t for t in trees))

    def test_reverse_and_identity(self):
        r = search((HERE/"revisions.als").read_text(), {
            "reverse": ("subjectAfter","subjectBefore","coordinatorSubject","subjectAfter"),
            "same": ("subjectAfter","subjectAfter",None,"subjectAfter")}, 6)["results"]
        self.assertEqual(r["reverse_added"]["sizes"], [4])
        self.assertEqual(r["reverse_removed"]["sizes"], [])
        self.assertEqual(r["same_removed"]["sizes"] + r["same_added"]["sizes"], [])
        self.assertEqual(r["same_control"]["sizes"], [6])


if __name__ == "__main__":
    unittest.main()
