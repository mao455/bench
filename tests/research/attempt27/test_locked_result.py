import unittest
from b2d.lab.attempt27.qualification import locked_blocks_result

class LockedResultTest(unittest.TestCase):
 def setUp(self):
  self.ids=[str(i) for i in range(20)];self.lock=dict(blocks=[self.ids[:10],self.ids[10:]],candidate_hash='frozen',required_per_block=8)
  self.cards={i:dict(candidate_hash='frozen',episodes=[100+int(i)]) for i in self.ids}
  self.scores={i:dict(Q1='pass' if int(i)%10<8 else 'fail',M='pass',J400='pass',Jfull='fail',native=False,strict=False,strict_status='fail') for i in self.ids}
 def result(self):return locked_blocks_result(self.lock,self.cards,self.scores)
 def test_joint_failure_does_not_change_count_gate(self):
  self.scores['0']['J400']='fail';d=self.result();self.assertEqual(d['Q1_M_blocks'],[8,8]);self.assertTrue(d['Q1_M_count_gate']);self.assertFalse(d['prefix_qualified'])
 def test_missing_result_not_dropped(self):
  self.scores.pop('19');d=self.result();self.assertEqual(d['allocated'],20);self.assertEqual(d['missing'],['19']);self.assertFalse(d['Q1_M_count_gate'])
 def test_cannot_pool_blocks(self):
  self.scores['8']['Q1']='pass';self.scores['17']['Q1']='fail';self.assertEqual(self.result()['Q1_M_blocks'],[9,7]);self.assertFalse(self.result()['Q1_M_count_gate'])
 def test_version_and_layout_must_be_frozen(self):
  self.cards['1']['candidate_hash']='different';self.assertFalse(self.result()['prefix_qualified']);self.cards['1']['candidate_hash']='frozen';self.cards['1']['episodes']=self.cards['0']['episodes'];self.assertFalse(self.result()['prefix_qualified'])
 def test_native_unknown_is_not_strict(self):
  self.scores['0'].update(native=True,strict=False,strict_status='unknown');d=self.result();self.assertEqual(d['native'],1);self.assertEqual(d['native_and_strict'],0);self.assertEqual(d['strict_unknown'],['0']);self.assertFalse(d['full_task_qualified'])

if __name__=='__main__':unittest.main()
