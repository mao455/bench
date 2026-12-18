import unittest
from b2d.lab.attempt27.qualification import first400_gate
class QualificationTests(unittest.TestCase):
 def setUp(self):
  self.cards=[dict(id=str(i),episodes=[i],candidate_hash='same') for i in range(5)]
  self.scores={str(i):dict(Q1='pass',M='pass',J400='pass',Jfull='fail') for i in range(5)}
 def test_prefix_assessment_never_clears_whole_run_failure(self):
  r=first400_gate(self.cards,self.scores,'same');self.assertTrue(r['allowed']);self.assertFalse(r['full_run_qualification']);self.assertEqual(r['suffix_joint_failures_preserved'],5)
 def test_changed_version_duplicate_layout_missing_score_rejected(self):
  self.cards[0]['candidate_hash']='other';self.assertFalse(first400_gate(self.cards,self.scores,'same')['allowed']);self.cards[0]['candidate_hash']='same';self.cards[0]['episodes']=[1];self.assertFalse(first400_gate(self.cards,self.scores,'same')['allowed']);self.cards[0]['episodes']=[0];del self.scores['0'];self.assertFalse(first400_gate(self.cards,self.scores,'same')['allowed'])
 def test_bad_prefix_cannot_use_suffix_exception(self):
  self.scores['0']['J400']='fail';self.assertFalse(first400_gate(self.cards,self.scores,'same')['allowed'])
if __name__=='__main__':unittest.main()
