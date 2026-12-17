import unittest
from b2d.lab.reach27.review import choose_action, next_decision
from b2d.lab.reach27.state import describe_admission

class AdmissionRoutingTests(unittest.TestCase):
 def metrics(self):
  return dict(episodes=5,Q1_count=4,Q1_and_M_count=4,closed_episodes=5,later_policy_decisions=82,max_ordered_stages=1)
 def test_short_prefix_does_not_claim_second_ball_failure(self):
  kind,reason=choose_action([self.metrics()],horizon=400)
  self.assertEqual(kind,'继续');self.assertNotIn('没有第二球',reason)
 def test_full_horizon_still_backtracks_without_second_ball(self):
  kind,reason=choose_action([self.metrics()],horizon=1190)
  self.assertEqual(kind,'回溯');self.assertIn('没有第二球',reason)
 def test_real_basis_routes_to_locked_assessment(self):
  c=dict(id='R055',category='five_new_basis',steps=400,on_refute='inspect')
  kind,reason,cmd=next_decision(c,[self.metrics()],dict(verdict='supported'))
  self.assertEqual(kind,'考核');self.assertTrue(cmd.endswith('assessment begin R055'))
 def test_q1_without_engineering_cannot_route_to_assessment(self):
  m=self.metrics();m['Q1_and_M_count']=3
  c=dict(id='basis',category='five_new_basis',steps=400,on_refute='inspect')
  self.assertEqual(next_decision(c,[m],dict(verdict='supported'))[0],'回溯')
 def test_named_admission_uses_actual_basis_and_batches(self):
  a=dict(record=dict(candidate='/candidate/new_version',basis='B'),batches=[dict(n=10,Q1=8,Q1_and_M=8),dict(n=10,Q1=9,Q1_and_M=9)])
  rows=[dict(card_id='B',Q1='pass' if i<4 else 'fail',Q1_and_M=i<4) for i in range(5)]
  text=describe_admission(a,rows)
  self.assertIn('new_version',text);self.assertIn('4/5、8/10、9/10',text);self.assertNotIn('5/5',text)
