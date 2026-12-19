import unittest
from b2d.lab.golf27.cartesian_review import classify

class DirectApproachEvidence(unittest.TestCase):
    def row(self):return dict(joint_second=False,direct_command=True,early_motion=True,approach_orientation_max_rad=.03,trial_compliant=True,trial=dict(object_max_rise_m=0.,palm_rise_m=.06))
    def test_controlled_empty_lift_changes_method(self):self.assertEqual(classify([self.row()]),'controlled_descent_empty_lift')
    def test_unverified_or_late_intervention_is_unknown(self):
        for key,value in [('direct_command',False),('early_motion',None),('approach_orientation_max_rad',None),('approach_orientation_max_rad',.2)]:
            r=self.row();r[key]=value;self.assertIsNone(classify([r]))
    def test_lift_with_earlier_violation_is_not_compliant_lift(self):
        r=self.row();r['trial']['object_max_rise_m']=.04;self.assertEqual(classify([r]),'compliant_ball_lift');r['trial_compliant']=False;self.assertIsNone(classify([r]))
