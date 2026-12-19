import unittest
from unittest.mock import patch
from pathlib import Path
from b2d.lab.core import LabError
from b2d.lab.golf27.preload_followup import choice,admit

class PreloadChoice(unittest.TestCase):
    def test_measurement_changes_actual_registration_boundary(self):
        obs=dict(joint_success=False,measured_empty_lifts=2,timely_closing_command=True,shared_route_contract_fixed=True);plan=dict(evidence_source='evidence',evidence_sha256='h',control_opportunity=dict(source='proof',sha256='h'),candidates={a:dict(path='research/work/golf27/B/rep1/'+n) for a,n in [('A','mesh_short_route_v1'),('B','mesh_preload_v1')]});proof=dict(kind='same_input_candidate_pair_closing_boundary',admission=dict(accepted=True),first_30mrad_command=dict(candidate_report=dict(status='executing')),lead_to_trial_physics_steps=24,extra_ACT_calls=0,candidate_sha256='h')
        def read(p):return {'plan':plan,'evidence':dict(selection_observation=obs),'proof':proof}[Path(p).name]
        with patch('b2d.lab.golf27.preload_followup.read',read),patch('b2d.lab.golf27.preload_followup.sha',return_value='h'),patch('b2d.lab.golf27.preload_followup.candidate_hash',return_value='h'),patch('b2d.lab.golf27.preload_followup.register_plan',return_value='registered') as register:
            self.assertEqual(admit(Path('plan')),'registered');register.assert_called_once();register.reset_mock();obs['timely_closing_command']=False
            self.assertEqual(choice(obs),'rebuild_capture_localization_or_approach')
            with self.assertRaises(LabError):admit(Path('plan'))
            register.assert_not_called()
