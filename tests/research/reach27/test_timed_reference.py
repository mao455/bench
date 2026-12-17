import importlib.util,unittest
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/timed_transport_v17/timed_reference.py';spec=importlib.util.spec_from_file_location('time_allocation',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class TimedReferenceTest(unittest.TestCase):
 def test_missing_hold_never_accelerates_reference(self):
  a=m.TimedReference();r,info=a.advance(np.zeros(3),np.zeros(3),np.ones(3),1.,50,False);np.testing.assert_array_equal(r,np.zeros(3));self.assertFalse(info['feedback_ok'])
 def test_measured_lag_pauses_reference(self):
  a=m.TimedReference();ref=np.array([.03,0,0]);r,info=a.advance(ref,np.zeros(3),np.ones(3),1.,50,True);np.testing.assert_array_equal(r,ref)
 def test_more_time_and_harder_path_change_choice(self):
  a=m.TimedReference();b=m.TimedReference();_,x=a.advance(np.zeros(3),np.zeros(3),np.ones(3),.4,200,True);_,y=b.advance(np.zeros(3),np.zeros(3),np.ones(3),.4,60,True);self.assertGreater(y['selected_step_m'],x['selected_step_m']);self.assertLessEqual(y['selected_step_m'],.006)
 def test_terminal_reference_does_not_overshoot(self):
  a=m.TimedReference();goal=np.array([.002,0,0]);r,info=a.advance(np.zeros(3),np.zeros(3),goal,.002,45,True);np.testing.assert_allclose(r,goal)
 def test_impossible_time_capacity_is_reported(self):
  a=m.TimedReference();r,info=a.advance(np.zeros(3),np.zeros(3),np.ones(3),2.,35,True);self.assertFalse(info['within_registered_rate_capacity']);self.assertLessEqual(info['selected_step_m'],.012)
