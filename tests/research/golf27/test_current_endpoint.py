import copy
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

root=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_cartesian_v2'
sys.path.insert(0,str(root))
import current_endpoint
import loaded_visibility


class RemainingEndpointGuards(unittest.TestCase):
    def fixture(self):
        layout=SimpleNamespace(names=['arm','finger'],groups={'right_arm':['arm'],'left_arm':[],'right_hand':['finger']})
        p=SimpleNamespace(B=np.zeros(3),layout=layout,routes=SimpleNamespace(geometry=object()),
                          robot=SimpleNamespace(pose=lambda named:np.eye(4)))
        route=dict(center=[0.,0.,0.],box=[0.,0.,0.],orientation=np.eye(3).tolist(),table_z_m=-1.,
                   loaded_phase_arm_step=.015,grasp=dict(center_local_m=[0.,0.,.1],radius_m=.021),
                   waypoints=[dict(name='close',q=[0.,.2]),dict(name='transport_raise',q=[.3,.2]),
                              dict(name='release',q=[.3,0.]),dict(name='withdraw',q=[.4,0.])])
        return p,route

    def test_a_future_segment_failure_rejects_the_whole_proposal(self):
        p,route=self.fixture();before=copy.deepcopy(route)
        with patch.object(current_endpoint,'segment',side_effect=[(True,{}),(False,dict(reason='collision'))]),patch.object(loaded_visibility,'BoxViews',return_value=lambda q:[5,5]):
            valid,report=current_endpoint.check_remaining(p,route,0,np.zeros(2),time.monotonic()+5)
        self.assertFalse(valid)
        self.assertEqual(report['stage'],'transport_raise')
        self.assertEqual(route,before)

    def test_loaded_height_reserve_is_reapplied_after_endpoint_fit(self):
        p,route=self.fixture()
        route.update(loaded_box_height_reserve_m=.035,planning_box_height_reserve_m=.01)
        with patch.object(current_endpoint,'segment',return_value=(True,{})) as segment, \
             patch.object(loaded_visibility,'BoxViews',return_value=lambda q:[5,5]), \
             patch.object(current_endpoint,'drop_clear',return_value=(True,{})):
            valid,_=current_endpoint.check_remaining(p,route,0,np.zeros(2),time.monotonic()+5)
        self.assertTrue(valid)
        self.assertEqual([call.args[5][2] for call in segment.call_args_list],[.01,.035,.035,.035])

    def test_lost_visibility_and_drop_obstruction_remain_rejections(self):
        for views,drop,reason in ((0,True,'current_endpoint_loaded_path_rejected'),(5,False,'current_endpoint_drop_rejected')):
            p,route=self.fixture()
            with self.subTest(views=views,drop=drop),patch.object(current_endpoint,'segment',return_value=(True,{})),patch.object(loaded_visibility,'BoxViews',return_value=lambda q:[5,views]),patch.object(current_endpoint,'drop_clear',return_value=(drop,{})):
                valid,report=current_endpoint.check_remaining(p,route,0,np.zeros(2),time.monotonic()+5)
            self.assertFalse(valid)
            self.assertEqual(report['reason'],reason)

    def test_current_box_load_clearance_and_deadline_are_not_optional(self):
        p,route=self.fixture();route['grasp']['center_local_m'][2]=.04
        with patch.object(current_endpoint,'segment',return_value=(True,{})),patch.object(loaded_visibility,'BoxViews',return_value=lambda q:[5,5]):
            valid,report=current_endpoint.check_remaining(p,route,0,np.zeros(2),time.monotonic()+5)
            self.assertFalse(valid);self.assertLess(report['load_gap_m'],0.)
            valid,report=current_endpoint.check_remaining(p,route,0,np.zeros(2),time.monotonic()-1)
            self.assertFalse(valid);self.assertEqual(report['reason'],'current_endpoint_timeout')


if __name__=='__main__':unittest.main()
