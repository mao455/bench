import importlib.util,unittest
import numpy as np,fcl
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/capture_space_v20/capture_space.py';s=importlib.util.spec_from_file_location('capture_space_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Geometry:
 def __init__(self,position):self.position=position;self.names=['left_finger1_tip_link'];self.models=[fcl.Box(.005,.005,.005)]
 def poses(self,q):
  T=np.eye(4);T[:3,3]=self.position;return {'left_palm_link':np.eye(4),'left_finger1_tip_link':T}
class CaptureSpaceTest(unittest.TestCase):
 def check(self,position,center=np.zeros(3)):return m.corridor(Geometry(position),{},center,[.1,0,0],.01)
 def test_clear_corridor(self):self.assertTrue(self.check([0,.2,0])['clear'])
 def test_middle_blocker_cannot_pass_by_clear_endpoints(self):self.assertFalse(self.check([.05,0,0])['clear'])
 def test_start_blocker_rejects(self):self.assertFalse(self.check([0,0,0])['clear'])
 def test_required_uncertainty_margin(self):self.assertFalse(self.check([.05,.025,0])['clear'])
 def test_missing_observation_is_unknown(self):self.assertEqual(self.check([0,.2,0],None)['reason'],'missing_current_sphere')
