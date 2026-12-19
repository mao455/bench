import sys,unittest,numpy as np
from b2d.lab.core import PROJECT
sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_short_route_v1'))
from path_progress import advance

class CheckedLine(unittest.TestCase):
    def test_unequal_joint_distances_keep_same_planned_fraction(self):
        start=np.zeros(3);goal=np.array([2.,.2,.6]);last=start.copy();q=start.copy();fraction=0.
        for _ in range(80):
            target,new,ok=advance(start,goal,last,q,fraction,np.array([.04,.08,.08]),np.array([.08,.12,.12]));self.assertTrue(ok);self.assertGreaterEqual(new,fraction);np.testing.assert_allclose(target,start+new*(goal-start),atol=1e-12);self.assertTrue(np.all(abs(target-last)<=np.array([.04,.08,.08])+1e-9));self.assertTrue(np.all(abs(target-q)<=np.array([.08,.12,.12])+1e-9));q=.3*q+.7*target;last=target;fraction=new
        self.assertAlmostEqual(fraction,1.)
    def test_off_path_tracking_cannot_create_unchecked_sideways_command(self):
        target,progress,ok=advance(np.zeros(2),np.array([1.,0]),np.zeros(2),np.array([0.,.3]),0.,np.array([.04,.08]),np.array([.08,.12]));self.assertFalse(ok);np.testing.assert_array_equal(target,np.zeros(2));self.assertEqual(progress,0)
