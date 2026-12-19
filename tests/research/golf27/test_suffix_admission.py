import unittest
from b2d.lab.golf27.scoped_suffix_admission import timely_rows
class HonestSuffixScope(unittest.TestCase):
    def proof(self):return dict(kind='same_input_production_suffix',full_parent_reconstruction='unknown_not_attempted',rows=[dict(first_command=dict(controller_active=True,maximum_difference_rad=.02),lead_physics_steps=8,extra_ACT_calls=0)])
    def test_narrow_scope_can_prove_a_timely_active_command(self):self.assertEqual(len(timely_rows(self.proof())),1)
    def test_holding_after_abort_is_not_active_intervention(self):
        p=self.proof();p['rows'][0]['first_command']['controller_active']=False;self.assertFalse(timely_rows(p))
    def test_late_or_missing_timing_does_not_admit(self):
        for lead in [None,0,5]:
            p=self.proof();p['rows'][0]['lead_physics_steps']=lead;self.assertFalse(timely_rows(p))
    def test_cannot_relabel_suffix_as_full_parent_reconstruction(self):
        p=self.proof();p['full_parent_reconstruction']='exact';self.assertFalse(timely_rows(p))
if __name__=='__main__':unittest.main()
