import unittest,importlib.util
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/golf_history_v31/golf_memory.py';s=importlib.util.spec_from_file_location('memory_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class GolfMemoryTests(unittest.TestCase):
 def point(self,x):return dict(center=[x,0.,0.],pixel=[10,10,5],radius_m=.021)
 def test_requires_three_samples_and_expires(self):
  g=m.SphereMemory()
  self.assertIsNone(g.update(0,[self.point(0)],np.zeros(3)));self.assertIsNone(g.update(5,[self.point(.001)],np.zeros(3)));self.assertIsNotNone(g.update(10,[self.point(.002)],np.zeros(3)))
  self.assertIsNotNone(g.select(30,np.zeros(3)));self.assertIsNone(g.select(31,np.zeros(3)))
 def test_new_observation_corrects_center_instead_of_only_recording_conflict(self):
  g=m.SphereMemory()
  for t,x in [(0,0),(5,.001),(10,.002),(15,.010)]:r=g.update(t,[self.point(x)],np.zeros(3))
  self.assertAlmostEqual(r['center'][0],.010);self.assertEqual(r['age_ticks'],0)
 def test_long_gap_or_large_identity_jump_needs_new_confirmation(self):
  g=m.SphereMemory()
  for t in (0,5,10):g.update(t,[self.point(0)],np.zeros(3))
  self.assertIsNone(g.update(35,[self.point(0)],np.zeros(3)));self.assertIsNone(g.update(40,[self.point(.1)],np.zeros(3)))
 def test_old_history_outside_current_capture_region_not_selected(self):
  g=m.SphereMemory()
  for t in (0,5,10):g.update(t,[self.point(0)],np.zeros(3))
  self.assertIsNone(g.select(10,np.array([.3,0,0])))
