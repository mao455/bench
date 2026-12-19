import unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import LabError
from b2d.lab.golf27.packaging_followup import admit

class PackagingAdmission(unittest.TestCase):
    def test_loader_failure_prevents_actual_registration(self):
        obs=dict(startup_manifest_failure=True,constructor_passed=True,control_identical=True);plan=dict(evidence_source='e',evidence_sha256='h',preflight=dict(source='pre',sha256='h'),control_opportunity=dict(source='proof',sha256='h'),candidates={'B':dict(path='candidate')},slots=[{},{}])
        def read(p):return {'plan':plan,'e':dict(selection_observation=obs),'pre':dict(candidate_sha256='h'),'proof':dict(candidate_sha256='h')}[Path(p).name]
        with patch('b2d.lab.golf27.packaging_followup.read',read),patch('b2d.lab.golf27.packaging_followup.sha',return_value='h'),patch('b2d.lab.golf27.packaging_followup.candidate_hash',return_value='h'),patch('b2d.lab.golf27.packaging_followup.budget',return_value={}),patch('b2d.lab.golf27.packaging_followup.admit_batch'),patch('b2d.lab.golf27.packaging_followup.register_plan',return_value='registered') as register:
            self.assertEqual(admit(Path('plan')),'registered');register.reset_mock();obs['constructor_passed']=False
            with self.assertRaises(LabError):admit(Path('plan'))
            register.assert_not_called()
