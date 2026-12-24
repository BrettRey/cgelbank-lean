"""Check distinct anchor assignments on identical ordered trees."""
import unittest
from unittest.mock import patch
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory
from pathlib import Path
import json

from bounds import series
import interact
import links
import projection


class ExtensionTests(unittest.TestCase):
    def test_timeout(self):
        with TemporaryDirectory() as tmp, patch.object(interact,"solve",side_effect=TimeoutExpired("java",1)):
            d = Path(tmp)
            series(("trial","model","condition",None),d,16,20,1,"sat4j")
            self.assertEqual([p.name for p in d.iterdir()],["trial-16.json"])
            row = json.loads((d/"trial-16.json").read_text())
            self.assertEqual(row["status"],"timeout")
            self.assertNotIn("witnesses",row)

    def test_assignment_sets(self):
        cases = {}
        for job,n in links.jobs():
            name,model,expr,decode = job
            if name in {"copula","swapped","twins","crossed","combinedFixed","objectsFixed"}:
                cases[name] = (n,expr)
        rows = dict(interact.solve(model,cases,repeat=0,decode=decode))
        for name,hits in rows.items():
            # A negated universal may have two failing witnesses (Skolems)
            # in one and the same ordered tree and link assignment.
            self.assertEqual(len({json.dumps(hit,sort_keys=True) for hit in hits}),1,name)
        for a,b in [("copula","swapped"),("twins","crossed")]:
            self.assertEqual(rows[a][0]["tree"],rows[b][0]["tree"])
            self.assertNotEqual(rows[a][0]["links"],rows[b][0]["links"])
        self.assertEqual(rows["copula"][0]["links"],[[11,4],[12,1]])
        self.assertEqual(rows["twins"][0]["links"],[[12,3],[14,5]])
        self.assertEqual(rows["combinedFixed"][0]["links"],[[10,4],[17,1],[19,1]])

    def test_projection(self):
        queries = {name:(6,expr) for name,_,expr,_ in projection.jobs()}
        model = (interact.HERE/"spine.als").read_text()
        rows = dict(interact.solve(model,queries,decode=projection.decode))
        self.assertEqual({k for k,v in rows.items() if not v},{"pathLabel","pathHost","oneHost"})


if __name__ == "__main__":
    unittest.main()
