import unittest
from types import SimpleNamespace
import numpy as np
from b2d.lab.attempt27.phase_guard import corner_failures,select,coupled_clear
from b2d.lab.attempt27.execution_gap_scan import geometry_events
from b2d.lab.attempt27.problems import select_problem

class Geometry:
 def check(self,q):return {'intersections':[['right','left']] if q['ra']>.03 and q['la']<.01 else []}
class PhaseGuardTest(unittest.TestCase):
 def setUp(self):
  self.layout=SimpleNamespace(names=['ra','rh','la','lh'],groups=dict(right_arm=['ra'],right_hand=['rh'],left_arm=['la'],left_hand=['lh']),lower=np.full(4,-2.),upper=np.full(4,2.));self.g=Geometry()
 def test_coupled_path_misses_independent_phase(self):
  q=np.zeros(4);target=np.full(4,.04);self.assertTrue(coupled_clear(self.g,self.layout.names,q,target));self.assertTrue(corner_failures(self.g,self.layout.names,self.layout.groups,q,target))
 def test_brake_respects_existing_path_and_limits(self):
  q=np.zeros(4);last=np.zeros(4);nominal=np.full(4,.04);target,r=select(self.layout,self.g,q,last,nominal);self.assertTrue(r['changed']);self.assertTrue(coupled_clear(self.g,self.layout.names,q,target));self.assertFalse(corner_failures(self.g,self.layout.names,self.layout.groups,q,target));self.assertEqual(target[1],nominal[1]);self.assertEqual(target[3],nominal[3])
 def test_extra_protection_cannot_be_bypassed(self):
  q=np.zeros(4);nominal=np.full(4,.04);target,r=select(self.layout,self.g,q,q,nominal,lambda t:False);np.testing.assert_array_equal(target,nominal);self.assertFalse(r['changed']);self.assertTrue(r['arrived'])
 def test_clear_nominal_unchanged(self):
  q=np.zeros(4);nominal=np.full(4,.02);target,r=select(self.layout,self.g,q,q,nominal);np.testing.assert_array_equal(target,nominal);self.assertFalse(r['arrived'])
 def test_discovery_does_not_require_objects_or_named_cases(self):
  e=geometry_events(dict(frames=[dict(tick=7,intersections=[['a','b']])],command_intersections=[]));r=select_problem([dict(run='arbitrary',layout=9,events=e)]);self.assertEqual(r['chosen_problem'],'joint_compliance');self.assertEqual(geometry_events(dict(frames=[dict(tick=7,intersections=[])])),[])
if __name__=='__main__':unittest.main()
