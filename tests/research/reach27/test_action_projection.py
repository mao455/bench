import importlib.util,unittest
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/act_progress_v16/action_projection.py';spec=importlib.util.spec_from_file_location('act_progress_projection',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Geometry:
 def __init__(self,predicate):self.predicate=predicate;self.seen=[]
 def check(self,q):self.seen.append(dict(q));return dict(intersections=[['a','b']] if self.predicate(q) else [])
class ActionProjectionTest(unittest.TestCase):
 def setUp(self):self.layout=SimpleNamespace(names=['hand','left','right'],groups={'left_arm':['left'],'right_arm':['right']});self.last=np.array([.6,0.,0.]);self.nominal=np.array([.68,.04,.04])
 def test_clear_original_is_unchanged(self):
  target,record=m.project(self.layout,Geometry(lambda q:False),self.last,self.last,self.nominal);np.testing.assert_array_equal(target,self.nominal);self.assertEqual(record['selected'],'synchronous')
 def test_hold_fingers_and_change_arm_progress(self):
  g=Geometry(lambda q:q['left']>.025);target,record=m.project(self.layout,g,self.last,self.last,self.nominal);self.assertTrue(record['changed']);self.assertAlmostEqual(target[0],.6);self.assertAlmostEqual(target[1],.02);self.assertAlmostEqual(target[2],.04)
 def test_no_clear_alternative_is_unknown_not_pass(self):
  target,record=m.project(self.layout,Geometry(lambda q:True),self.last,self.last,self.nominal);self.assertIsNone(target);self.assertIsNone(record['selected'])
 def test_path_interior_and_measured_start_checked(self):
  g=Geometry(lambda q:.011<q['left']<.029);valid,pairs,n=m.checked_path(g,self.layout.names,self.last,self.nominal);self.assertFalse(valid);self.assertGreater(n,3);self.assertAlmostEqual(g.seen[0]['hand'],.6)
 def test_no_arm_progress_cannot_use_finger_only_repair(self):
  nominal=self.last.copy();nominal[0]=.68;target,record=m.project(self.layout,Geometry(lambda q:q['hand']>.65),self.last,self.last,nominal);self.assertIsNone(target)
