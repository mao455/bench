import unittest
from unittest.mock import patch
from pathlib import Path
from b2d.lab.golf27.mesh_followup import choice
from b2d.lab.golf27.scoped_suffix_admission import admit
from b2d.lab.core import PROJECT,LabError
class SuffixToRegistration(unittest.TestCase):
    def test_removing_command_changes_actual_registration_boundary(self):
        p=dict(design='randomized_fresh_layouts_complete_golf_segment',causal_scope='layout_level_only',decision_scope=dict(source='fixture_scope',sha256='h'),control_opportunity=dict(source='fixture_proof',sha256='h'),candidates={'A':dict(path='research/work/golf27/B/rep1/act_entry_tracking_v1',sha256='h'),'B':dict(path='research/work/golf27/B/rep1/mesh_segment_v1',sha256='h')});scope=dict(source='fixture_review',source_sha256='h');proof=dict(kind='same_input_production_suffix',full_parent_reconstruction='unknown_not_attempted',candidate_sha256='h',rows=[dict(first_command=dict(controller_active=True,maximum_difference_rad=.02),lead_physics_steps=8,extra_ACT_calls=0)])
        def read(path):return {'fixture_plan':p,'fixture_scope':scope,'fixture_proof':proof}[Path(path).name]
        with patch('b2d.lab.golf27.scoped_suffix_admission.read',read),patch('b2d.lab.golf27.scoped_suffix_admission.sha',return_value='h'),patch('b2d.lab.golf27.scoped_suffix_admission.candidate_hash',return_value='h'),patch('b2d.lab.golf27.scoped_suffix_admission.register_plan',return_value='registered') as register:
            self.assertEqual(admit(Path('fixture_plan')),'registered');self.assertEqual(register.call_count,1);register.reset_mock();proof['rows'][0]['lead_physics_steps']=0
            with self.assertRaises(LabError):admit(Path('fixture_plan'))
            register.assert_not_called()
    def test_key_observation_changes_plan(self):
        obs=dict(joint_success=False,timely_active_suffix=True,complete_nominal_routes=True,current_cross_view_hypotheses=True);self.assertEqual(choice(obs),'complete_golf_segment_trial');obs['timely_active_suffix']=False;self.assertEqual(choice(obs),'offline_entry_or_control_rebuild')
if __name__=='__main__':unittest.main()
