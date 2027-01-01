"""Check the inversion policy independently of the Lean implementation."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from compare import HERE, alloy


class InversionTests(unittest.TestCase):
    def test_policy(self):
        expected = {'remote', 'ordinary', 'invertedEllipsis', 'shared',
                    'mixed', 'weakCoordination'}
        checks = {'remoteBlocked', 'allCovered', 'extraBlocked', 'wrongReading'}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'results'
            subprocess.run(['java', '-Xmx1g', '-jar', str(alloy()), 'exec',
                            '-q', '-t', 'xml', '-s', 'sat4j', '-c', '*',
                            '-o', str(out), str(HERE / 'inversion.als')],
                           check=True, timeout=120)
            rows = json.loads((out / 'receipt.json').read_text())['commands']
            self.assertEqual(set(rows), expected | checks)
            for name, row in rows.items():
                self.assertEqual(row['overall'], 4)
                self.assertEqual(bool(row.get('solution')), name in expected, name)
