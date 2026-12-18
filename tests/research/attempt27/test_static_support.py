import unittest
from b2d.lab.attempt27.static_support import support_domain
class StaticSupportTests(unittest.TestCase):
 def test_age_expiry_cannot_restore_unsafe_descent(self):
  r=support_domain([.012,.3],[-.036,.3],11,.004,500,.01);self.assertEqual(r['decision'],'raise_reference');self.assertTrue(r['static_model_prediction']);self.assertFalse(r['latest_observation_fresh']);self.assertEqual(r['plane_age_ticks'],11)
 def test_missing_conflicting_and_future_model_still_abstain(self):
  for age,spread in [(None,None),(11,.02),(-1,.004)]:
   r=support_domain([.012,.3],[-.036,.3],age,spread,500,.01);self.assertFalse(r['observation_sufficient']);self.assertFalse(r['static_model_prediction'])
 def test_clear_proposal_unchanged(self):
  r=support_domain([.03,.3],[.02,.3],50,.004,500,.01);self.assertTrue(r['allow']);self.assertEqual(r['decision'],'retain_checked_parent')
if __name__=='__main__':unittest.main()
