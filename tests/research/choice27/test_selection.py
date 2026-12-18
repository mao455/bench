import unittest
from b2d.lab.choice27.state import eligibility,family
from b2d.lab.choice27.joints import window
import numpy as np

class SelectionTests(unittest.TestCase):
    def setUp(self):self.m=dict(goal='deliver golf while preserving pingpong',first_failure='approach',decision='palm descent',inputs=['RGB','q'],freedoms=['right palm trajectory'],ownership='right arm',assumptions=['rigid shape'],trigger='before descent')
    def test_anomaly_revokes_success_attribution(self):
        success=dict(family=family(self.m),native=True,strict=True)
        self.assertTrue(eligibility(self.m,[success])['eligible'])
        result=eligibility(self.m,[dict(success,severe_unexplained_joint_anomaly=True,visual_command_changes=0)])
        self.assertFalse(result['eligible']);self.assertFalse(result['visual_benefit_attributable']);self.assertEqual(result['priority'],'upstream_execution')
    def test_id_swap_does_not_restore_family(self):
        evidence=[dict(family=family(self.m),batch=str(i),complete_batch=True,arrivals=0) for i in (1,2)]
        self.assertFalse(eligibility(dict(self.m,name='renamed'),evidence)['eligible'])
        evidence.reverse();self.assertFalse(eligibility(dict(self.m,name='other'),evidence)['eligible'])
    def test_tip_changes_priority(self):self.assertEqual(eligibility(self.m,[dict(family=family(self.m),final_box_tip=True)])['priority'],'box_preservation')
    def test_effective_failure_requires_new_evidence(self):
        es=[dict(family=family(self.m),batch=i,complete_batch=True,arrivals=1,effective=True,first_failure='approach') for i in (0,1)]
        self.assertFalse(eligibility(self.m,es)['eligible']);es[-1]['new_discrimination']=True;self.assertTrue(eligibility(self.m,es)['eligible'])
    def test_bounded_joint_not_wrapped(self):
        q=np.array([[0.],[-7.]])
        r=window(q,np.zeros_like(q),np.array([-1.]),np.array([1.]),['finger'],1e-4)
        self.assertEqual(r['status'],'fail');self.assertEqual(r['max_excess_rad'],6.)
    def test_nonfinite_unknown(self):self.assertEqual(window(np.array([[np.nan]]),np.zeros((1,1)),np.array([-1]),np.array([1]),['finger'],1e-4)['status'],'unknown')
if __name__=='__main__':unittest.main()
