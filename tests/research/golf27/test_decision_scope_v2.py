import unittest
from b2d.lab.golf27.decision_scope_v2 import as_of

class AsOfEvidence(unittest.TestCase):
    def test_later_batch_never_changes_earlier_history(self):
        rows=[dict(batch='G001-audit-v2'),dict(batch='G003'),dict(batch='G006')]
        self.assertEqual([r['batch'] for r in as_of(rows,'G003')],['G001-audit-v2','G003'])
        self.assertEqual(as_of(rows,'G006'),rows)

if __name__=='__main__':unittest.main()
