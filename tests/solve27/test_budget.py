import unittest,time
from unittest.mock import patch
from b2d.lab.solve27 import state
class BudgetTests(unittest.TestCase):
 def check(self,used,split='probe',episodes=1,steps=300,freeze=False,deadline=None):
  card={'deadline':time.time()+1000 if deadline is None else deadline}
  rows=[{'metadata':{'study':'solve27','split':s,'allocated_episodes':n,'allocated_steps':d}} for s,n,d in used]
  def read(p):return card if p.name=='study.json' else {'freeze_started':freeze,'locked':freeze}
  with patch.object(state,'read',side_effect=read),patch.object(state,'entities',return_value=rows):return state.budget_check('solve27',split,episodes,steps)
 def test_reserves_final_sixteen(self):
  with self.assertRaisesRegex(RuntimeError,'reserved'):self.check([('probe',80,24000)])
 def test_validation_is_locked(self):
  with self.assertRaisesRegex(RuntimeError,'freeze'):self.check([],split='validation')
 def test_all_failures_and_retries_are_charged(self):
  with self.assertRaisesRegex(RuntimeError,'cap'):self.check([('paired',96,100)],freeze=True)
 def test_training_reservation_includes_eval(self):
  with self.assertRaisesRegex(RuntimeError,'Training'):self.check([('train',10,59900)],split='train',steps=128)
 def test_wall_never_resets(self):
  with self.assertRaisesRegex(RuntimeError,'wall'):self.check([],deadline=time.time()-1)
 def test_training_does_not_consume_nontraining(self):self.assertEqual(self.check([('train',10,50000)])['nontrain_reserved'],0)
if __name__=='__main__':unittest.main()
