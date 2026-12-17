"""Local integration fixture: real policy/service path, not a physical success test."""
import unittest,os,sys,importlib.util
from pathlib import Path
from unittest.mock import patch
import numpy as np
from b2d.lab.core import PROJECT,LAB,read
from b2d.control import JointLayout
from b2d.lab.service import LabSession
class IndependentPolicy(unittest.TestCase):
 def test_real_loading_named_absolute_action_and_no_ACT(self):
  run=LAB/'runs/20261217_175210_782168c5';obsfile=run/'audit/observations/1624_1.npz'
  if not obsfile.exists():self.skipTest('local original legal-observation fixture unavailable')
  candidate=PROJECT/'research/work/skill27/B/rep1/multiview_v8';cwd=Path.cwd();oldpath=list(sys.path)
  try:
   os.chdir(PROJECT/'data/Bench2Dex');sys.path.insert(0,str(candidate))
   spec=importlib.util.spec_from_file_location('skill27_integration_policy',candidate/'policy.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
   with patch('b2d.lab.act_adapter.OfficialACT.__init__',side_effect=AssertionError('Independent method must not load ACT')):
    p=m.Policy();p.layout=JointLayout.from_dict(read(run/'audit/layout_episode_001624.json'));session=LabSession(p,strict=True);session.dispatch({'command':'reset'})
    with np.load(obsfile) as data:packet={'joint_action':{'qpos':data['q']},'language':'Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.','observation':{c:{'rgb':data[c]} for c in data.files if c!='q'}}
    targets=[]
    for i in range(6):
     a=session.dispatch({'command':'get_action_chunk','observation':packet});targets.append(a[0]);self.assertEqual(a.shape,(1,len(p.layout.names)));self.assertEqual(a.dtype,np.float32);self.assertTrue(np.isfinite(a).all());self.assertTrue((a>=p.layout.lower).all());self.assertTrue((a<=p.layout.upper).all())
    ai=[p.layout.names.index(n) for n in p.layout.groups['right_arm']];li=[p.layout.names.index(n) for n in p.layout.groups['left_arm']]
    self.assertGreater(float(np.max(abs(targets[-1][ai]-targets[0][ai]))),.01)
    self.assertLessEqual(float(np.max(abs(np.diff(np.array(targets)[:,ai],axis=0)))),.04001)
    self.assertTrue(np.array_equal(targets[0][li],targets[-1][li]))
  finally:os.chdir(cwd);sys.path[:]=oldpath
if __name__=='__main__':unittest.main()
