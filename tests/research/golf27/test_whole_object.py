import sys,unittest
import numpy as np
from b2d.lab.core import PROJECT
sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'))
sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1'))
from whole_object import components,small_body

class WholeBody(unittest.TestCase):
    def test_large_body_is_not_cut_into_a_small_low_patch(self):
        height=np.zeros((100,160));height[20:70,20:70]=.12;height[60:80,40:60]=.025;height[30:50,110:130]=.03;valid=np.ones_like(height,dtype=bool)
        count,labels,_,_=components(height,valid);yy,xx=np.indices(height.shape);accepted=[]
        for label in range(1,count):
            mask=(labels==label)&(height>.007);points=np.c_[xx[mask]*.001,yy[mask]*.001,height[mask]]
            ok,report=small_body(points,height[mask]);accepted.append(ok)
        self.assertEqual(count-1,2);self.assertEqual(sum(accepted),1)
    def test_missing_depth_not_a_sphere(self):
        self.assertFalse(small_body(np.zeros((3,3)),np.zeros(3))[0])

if __name__=='__main__':unittest.main()
