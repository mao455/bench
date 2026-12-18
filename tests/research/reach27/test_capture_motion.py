import unittest,importlib.util
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/capture_motion_v28/capture_motion.py';s=importlib.util.spec_from_file_location('capture_motion_tests',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class CaptureMotionTests(unittest.TestCase):
 def seq(self,ball_speed,palm_speed,noise=0):
  g=m.CaptureMotion();rows=[];origin=np.array([.05,0.,.05])
  for t in range(8):
   P=np.eye(4);P[2,3]=palm_speed*t;C=origin+np.array([noise*(t%2),0.,ball_speed*t]);rows.append(g.update(t,C,P,origin))
  return g,rows
 def test_common_motion_accepts_unlisted_local_pose(self):
  _,rows=self.seq(.005,.005);self.assertTrue(rows[-1]['eligible']);self.assertFalse(rows[-1]['fixed_prior_required'])
 def test_empty_hand_lift_does_not_accept_static_sphere(self):
  _,rows=self.seq(0,.005);self.assertFalse(any(r['eligible'] for r in rows))
 def test_ball_motion_without_hand_does_not_certify_hold(self):
  _,rows=self.seq(.005,0);self.assertFalse(any(r['eligible'] for r in rows))
 def test_slipping_relative_motion_is_rejected(self):
  _,rows=self.seq(.009,.003);self.assertFalse(rows[-1]['eligible'])
 def test_missing_or_noncontiguous_frames_break_witness(self):
  g,rows=self.seq(.005,.005);self.assertTrue(rows[-1]['eligible']);self.assertFalse(g.update(9,np.array([.05,0,.1]),np.eye(4),np.zeros(3))['eligible']);g.update(10,None,np.eye(4),np.zeros(3));self.assertEqual(g.history,[])
 def test_stationary_nearby_sphere_is_not_hold_evidence(self):
  _,rows=self.seq(0,0);self.assertFalse(any(r['eligible'] for r in rows))
 def test_large_identity_jump_is_rejected(self):
  _,rows=self.seq(.005,.005,.04);self.assertFalse(rows[-1]['eligible'])
