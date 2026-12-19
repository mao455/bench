import unittest
from unittest.mock import patch
from pathlib import Path
from b2d.lab.core import LabError
from b2d.lab.golf27.auto_review_v2 import telemetry, observation
from b2d.lab.golf27.silhouette_followup import choose,admit

class SegmentDispatch(unittest.TestCase):
    def test_actual_dispatch_excludes_inherited_commands(self):
        c=dict(id='fixture',run_id='fixture',episodes=[1],mechanism_key='complete_capture_visual_trial_lift')
        ev=[dict(skill_event='golf27_domain_command',tick=0,domain='available',parent_command=[0],candidate_command=[.1]),dict(skill_event='mesh27_domain',tick=0,status='unknown_observation')]
        with patch('b2d.lab.golf27.segment_analysis.events',return_value=ev),patch('b2d.lab.golf27.segment_analysis.lines',return_value=[dict(tick=0,issued=[.1])]):
            t=telemetry(c,{})
        self.assertEqual(t['changed_commands'],0);self.assertEqual(t['arrivals'],0)
        self.assertEqual(observation([dict(status='complete',joint_event_success=False)], [t],['B'],'joint'), 'entry_not_reached')

    def test_key_evidence_changes_real_registration_boundary(self):
        obs=dict(joint_success=False,outer_segment_arrivals=0,new_current_view_hypotheses=True,known_large_identity_errors=0,novel_timely_suffix=True)
        plan=dict(control_opportunity=dict(source='fixture_proof',sha256='h'),evidence_source='fixture_evidence',candidates={a:dict(path='research/work/golf27/B/rep1/'+n,sha256='h') for a,n in [('A','mesh_segment_v1'),('B','mesh_silhouette_v1')]})
        proof=dict(reference_candidate_sha256='h',candidate_sha256='h',rows=[dict(first_command=dict(controller_active=True,maximum_difference_rad=.02),lead_physics_steps=9,extra_ACT_calls=0)])
        evidence=dict(selection_observation=obs,sources=[dict(source='ownership_reviews/G008.json',sha256='h')])
        def read(p):return {'fixture_plan':plan,'fixture_proof':proof,'fixture_evidence':evidence}[Path(p).name]
        with patch('b2d.lab.golf27.silhouette_followup.read',read),patch('b2d.lab.golf27.silhouette_followup.sha',return_value='h'),patch('b2d.lab.golf27.silhouette_followup.candidate_hash',return_value='h'),patch('b2d.lab.golf27.silhouette_followup.register_plan',return_value='registered') as register:
            self.assertEqual(admit(Path('fixture_plan')),'registered');register.assert_called_once();register.reset_mock()
            obs['novel_timely_suffix']=False
            self.assertEqual(choose(obs),'offline_observation_or_route_rebuild')
            with self.assertRaises(LabError):admit(Path('fixture_plan'))
            register.assert_not_called()

    def test_execution_authorization_and_budget_code_preserved(self):
        import inspect
        from b2d.lab.golf27 import auto_runner,auto_runner_v2
        self.assertEqual(inspect.getsource(auto_runner.execute),inspect.getsource(auto_runner_v2.execute).replace('.auto_review_v2','.auto_review'))
        self.assertEqual(inspect.getsource(auto_runner._launch),inspect.getsource(auto_runner_v2._launch).replace('.auto_review_v2','.auto_review'))
