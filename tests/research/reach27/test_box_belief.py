import unittest,sys
import numpy as np
from b2d.lab.core import PROJECT
sys.path.insert(0,str(PROJECT/'research/work/reach27/B/rep1/tennis_box_v15'))
from box_belief import BoxBelief
class BoxBeliefTest(unittest.TestCase):
    def proposal(self,x=0,dims=(.4,.28)):return dict(center=np.array([x,0,.2]),dimensions_m=dims)
    def initialized(self):
        b=BoxBelief()
        for t in range(3):b.observe(self.proposal(),t)
        return b
    def test_memory_needs_clearance_and_expires(self):
        b=self.initialized();b.observe(None,10);self.assertTrue(b.assess(10,True)['usable']);self.assertFalse(b.assess(10,False)['usable']);self.assertFalse(b.assess(43,True)['usable'])
    def test_real_position_change_is_revised(self):
        b=self.initialized();b.observe(self.proposal(.2),3);self.assertFalse(b.assess(3,True)['usable'])
        b.observe(self.proposal(.2),4);b.observe(self.proposal(.2),5);self.assertAlmostEqual(b.center[0],.2);self.assertTrue(b.assess(5,True)['fresh'])
    def test_partial_footprint_does_not_move_box(self):
        b=self.initialized();b.observe(self.proposal(.2,(.22,.13)),3);self.assertAlmostEqual(b.center[0],0);self.assertEqual(b.last_reason,'footprint_changed_or_partly_occluded')
