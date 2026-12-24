"""Integration tests using the pinned Alloy solver, without corpus dependencies."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from corpus import classify, decode, freeze, instrument
from interact import CHANGES, MODEL, RULES, run, solve


class SharedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as td, redirect_stdout(StringIO()):
            cls.rows = run(MODEL.read_text(), CHANGES, 12, Path(td))

    def test_independence(self):
        self.assertEqual([len(self.rows["omit_"+r]["tree"]) for r in RULES],
                         [3, 2, 4, 2, 3, 4, 3, 6, 5, 5, 4])
        self.assertTrue(all(v["tree"] for k,v in self.rows.items()
                            if k.startswith(("control_", "mix_", "joint_", "revised_"))))

    def test_directions(self):
        empty = {k for k,v in self.rows.items() if not v["tree"]}
        self.assertEqual(empty, {"after_branching", "after_layers", "before_precedence"})
        for k in empty:
            self.assertEqual(self.rows[k]["through"], 12)
        for k,n in dict(before_branching=7, before_layers=7, after_precedence=6,
                        late_integrated=6, late_supplement=6, joint_coordinatedObject=12).items():
            self.assertEqual(len(self.rows[k]["tree"]), n)

    def test_order_and_secondary_edges(self):
        for row in self.rows.values():
            tree = row["tree"] or []
            for i,(_,role,parent,host) in enumerate(tree):
                self.assertLess(parent, i)
                if host >= 0:
                    self.assertTrue(role.endswith("-Head"))
                    while parent >= 0 and parent != host:
                        parent = tree[parent][2]
                    self.assertEqual(parent, host)
        self.assertIn("Obj_dir", {r for _,r,_,_ in self.rows["joint_coordinatedObject"]["tree"]})

    def test_graph_alternatives(self):
        self.assertEqual(classify({None, "fusion"}), "allowed")
        self.assertEqual(classify({"fusion", "layers"}), "fusion+layers")

    def test_edit_and_replacement(self):
        # The same NP can be relabeled as an unpaired indirect object.
        shape = (("VP","",-1), ("V","Head",0), ("NP","Obj",0),
                 ("Nom","Head",2), ("N","Head",3))
        model = instrument(MODEL.read_text()+"\npred unrestricted { some Node }\n",
                           {"objects":"unrestricted"})
        (_, instances), = solve(model, {"testSeed":(5,freeze(shape))}, 0, decode)
        found = set()
        for tree, failed, passes in instances:
            self.assertEqual([(c,p) for c,_,p,_ in tree], [(c,p) for c,_,p in shape])
            delta = [i for i,(_,r,_,_) in enumerate(tree) if r != shape[i][1]]
            self.assertIn(delta, [[],[1],[2]])
            found.add((tree[2][1],failed, bool(passes)))
        self.assertIn(("Obj",None,True), found)
        self.assertIn(("Obj_ind","objects",True), found)
        self.assertIn(("Obj_dir","objects",True), found)


if __name__ == "__main__":
    unittest.main()
