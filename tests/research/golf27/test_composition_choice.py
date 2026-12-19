import unittest
from b2d.lab.golf27.composition_followup import kind
class EvidenceChoice(unittest.TestCase):
 def test_real_witness_and_history_each_change_next_method(self):
  o=dict(any_joint_second=False,history_requires_entry_repair=False,current_posture_reentry_prefix_verified=True,source_repair_prefix_verified=True)
  self.assertEqual(kind(o),'composition');self.assertEqual(kind(dict(o,current_posture_reentry_prefix_verified=False)),'source');self.assertEqual(kind(dict(o,history_requires_entry_repair=True)),'source');self.assertEqual(kind(dict(o,any_joint_second=True)),'validation')
if __name__=='__main__':unittest.main()
