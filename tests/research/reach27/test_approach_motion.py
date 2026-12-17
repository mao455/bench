import importlib.util,unittest
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/observed_support_v19/approach_motion.py';s=importlib.util.spec_from_file_location('approach_motion_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class ApproachMotionTest(unittest.TestCase):
 def pose(self,t):
  P=np.eye(4);P[0,3]=-.1+.005*t;return P
 def test_stationary_ball_relative_approach(self):
  a=m.ApproachMotion()
  for t in range(11):r=a.update(t,np.zeros(3),self.pose(t))
  self.assertTrue(r['noncarried']);self.assertEqual(r['window_intervals'],10)
 def test_carried_ball_never_allows_opening(self):
  a=m.ApproachMotion()
  for t in range(11):P=self.pose(t);r=a.update(t,P[:3,3]+[0,0,.1],P)
  self.assertFalse(r['noncarried'])
 def test_stationary_held_pause_not_evidence(self):
  a=m.ApproachMotion()
  for t in range(11):r=a.update(t,np.zeros(3),self.pose(0))
  self.assertFalse(r['noncarried'])
 def test_missing_frame_discards_old_evidence(self):
  a=m.ApproachMotion()
  for t in range(11):a.update(t,np.zeros(3),self.pose(t))
  a.update(11,None,self.pose(11));r=a.update(12,np.zeros(3),self.pose(12));self.assertFalse(r['noncarried']);self.assertEqual(r['samples'],1)
 def test_motion_not_assumed_from_noise(self):
  a=m.ApproachMotion()
  for t in range(11):r=a.update(t,np.array([0,.02*(t%2),0]),self.pose(t))
  self.assertFalse(r['noncarried'])
