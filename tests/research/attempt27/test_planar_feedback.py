import unittest
from b2d.lab.attempt27.optional_feedback_scan import planar_error
class PlanarFeedbackTest(unittest.TestCase):
 def test_height_only_difference_is_not_planar_error(self):self.assertEqual(planar_error([0,0,.2],[0,0,0]),0)
 def test_lateral_error_survives_height_change(self):self.assertAlmostEqual(planar_error([.03,.04,1],[0,0,0]),.05)
if __name__=='__main__':unittest.main()
