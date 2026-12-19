import unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import LabError
from b2d.lab.golf27.cartesian_followup import admit,choose


class CartesianSelection(unittest.TestCase):
    def test_real_admission_changes_when_counterexample_is_removed(self):
        obs=dict(joint_success=False,preload_rejected=True,protected_command_opportunity=True,affected_approach_case=True)
        plan=dict(evidence_source='evidence',evidence_sha256='h',control_opportunity=dict(source='proof',sha256='h'),candidates={'B':dict(path='candidate')},slots=[{},{}])
        def read(p):return {'plan':plan,'evidence':dict(selection_observation=obs),'proof':dict(candidate_sha256='h')}[Path(p).name]
        with patch('b2d.lab.golf27.cartesian_followup.read',read),patch('b2d.lab.golf27.cartesian_followup.sha',return_value='h'),patch('b2d.lab.golf27.cartesian_followup.candidate_hash',return_value='h'),patch('b2d.lab.golf27.cartesian_followup.budget',return_value={}),patch('b2d.lab.golf27.cartesian_followup.admit_batch'),patch('b2d.lab.golf27.cartesian_followup.register_plan',return_value='registered') as register:
            self.assertEqual(admit(Path('plan')),'registered');register.reset_mock();obs['affected_approach_case']=False
            self.assertEqual(choose(obs),'offline_capture_rebuild')
            with self.assertRaises(LabError):admit(Path('plan'))
            register.assert_not_called()
