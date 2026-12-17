import unittest,importlib.util
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/tennis_transport_v14/transport_progress.py'
s=importlib.util.spec_from_file_location('reach27_progress_regression',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class ProgressTest(unittest.TestCase):
    def test_goal_construction_does_not_turn_real_motion_into_stall(self):
        w=m.ProgressWatch();w.update([.01,0,0],[0,0,0],False)
        for i in range(21):r=w.update([.35,0,0],[.005*i,0,0],True)
        self.assertFalse(r['stalled']);self.assertAlmostEqual(r['progress_m'],.1)
    def test_same_goal_measured_stall_is_still_rejected(self):
        w=m.ProgressWatch()
        for _ in range(21):r=w.update([.35,0,0],[0,0,0],True)
        self.assertTrue(r['stalled'])
    def test_target_jump_starts_a_new_comparison(self):
        w=m.ProgressWatch()
        for _ in range(20):w.update([.35,0,0],[0,0,0],True)
        r=w.update([.1,.2,0],[0,0,0],True)
        self.assertFalse(r['stalled']);self.assertTrue(r['goal_reset']);self.assertEqual(r['window_intervals'],0)
    def test_arrival_and_missing_box_are_not_unreachable(self):
        w=m.ProgressWatch()
        for _ in range(21):r=w.update([.01,0,0],[0,0,0],True)
        self.assertFalse(r['stalled']);r=w.update([.4,0,0],[0,0,0],False);self.assertFalse(r['stalled']);self.assertFalse(r['eligible'])
