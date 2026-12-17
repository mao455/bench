import unittest
import numpy as np
from b2d.lab.reach27.capture_audit import response_chain
class CaptureResponseTest(unittest.TestCase):
    def test_no_object_lift_is_not_solver_or_command_success(self):
        r=response_chain([10],list(range(12,40)),np.full(150,.75))
        self.assertTrue(r['triggered']);self.assertFalse(r['object_response'])
    def test_unreached_is_not_measured_failure(self):
        self.assertEqual(response_chain([],[],np.full(150,.75))['object_response'],'not_reached')
    def test_response_window_is_fixed(self):
        z=np.full(150,.75);z[111:]=.80
        self.assertFalse(response_chain([10],[12],z)['object_response'])
        z[110]=.79
        self.assertTrue(response_chain([10],[12],z)['object_response'])
    def test_missing_trajectory_is_unknown(self):
        self.assertEqual(response_chain([10],[12],None)['object_response'],'unknown')
