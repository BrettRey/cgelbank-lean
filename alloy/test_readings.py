"""Small shared-model controls. The full search runs separately through 12 nodes."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from readings import run
from roundtrip import has_host


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            cls.rows = run(8, Path(tmp))

    def test_contrasts(self):
        for k in ["two_labels","two_graphs","two_labels_fixed","flat_manner"]:
            self.assertIsNone(self.rows[k]["pair"])
        for key,n in dict(det_head=4, mod_head=5, collision_without_layers=5,
                          hosts_without_layers=6, decoder_disagrees_DP=5, definite_DP=7,
                          flat_manner_no_vp_rule=7, flat_comment=7, layered_manner=8).items():
            self.assertEqual(len(self.rows[key]["pair"][0]), n, key)

    def test_same_image(self):
        a,b = self.rows["collision_without_layers"]["pair"]
        def erase(tree):
            return [(c,"Head" if r in ("Mod-Head","Det-Head") else r,p) for c,r,p,h in tree]
        self.assertNotEqual([n[1] for n in a], [n[1] for n in b])
        self.assertEqual(erase(a),erase(b))
        c,d = self.rows["hosts_without_layers"]["pair"]
        self.assertNotEqual(c,d)
        self.assertEqual([n[:3] for n in c], [n[:3] for n in d])

    def test_occupied_host(self):
        from types import SimpleNamespace as N
        from roundtrip import slots
        outer = N(cat="Nom", parent=None, fn="Head")
        inner = N(cat="Nom", parent=outer, fn="Head")
        dead = N(parent=inner)
        outer.kids = [N(fn="Mod"), inner]
        self.assertTrue(has_host(dead, "Mod-Head"))
        self.assertEqual(list(slots(dead)), [])
        outer.kids = [inner, N(fn="Supplement"), N(fn="Vocative")]
        self.assertEqual(list(slots(dead)), [outer])
        outer.parent = N(cat="Nom", parent=None, fn="Head", kids=[outer])
        self.assertEqual(len(list(slots(dead))), 2)

    def test_host(self):
        from types import SimpleNamespace as N
        np = N(cat="NP",parent=None,fn=None)
        nom = N(cat="Nom",parent=np,fn="Head")
        leaf = N(parent=nom)
        self.assertTrue(has_host(leaf,"Det-Head"))
        self.assertFalse(has_host(leaf,"Mod-Head"))
        leaf.parent = N(cat="Nom",parent=nom,fn="Head")
        self.assertTrue(has_host(leaf,"Mod-Head"))
        leaf.parent.fn = "Mod"
        self.assertFalse(has_host(leaf,"Mod-Head"))


if __name__ == "__main__":
    unittest.main()
