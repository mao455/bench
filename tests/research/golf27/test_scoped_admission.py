import unittest
from unittest.mock import patch
from b2d.lab.core import LabError
from b2d.lab.golf27.scoped_admission import admit,command_ready

class ScopedAdmission(unittest.TestCase):
    def values(self,changed=True):
        plan=dict(decision_scope=dict(source='scope',sha256='h'),control_opportunity=dict(source='proof',sha256='h'),candidates=dict(B=dict(sha256='candidate')))
        scope=dict(source='oldreview',source_sha256='h')
        proof=dict(kind='same_input_production',first_command=dict(tick=400) if changed else None,parent_reconstruction_max_rad=0.,lead_physics_steps=20,candidate_sha256='candidate')
        return plan,scope,proof
    def test_missing_command_prevents_actual_registration(self):
        for changed in [False,True]:
            with patch('b2d.lab.golf27.scoped_admission.read',side_effect=self.values(changed)),patch('b2d.lab.golf27.scoped_admission.sha',return_value='h'),patch('b2d.lab.golf27.scoped_admission.register_plan',return_value={'id':'test_boundary'}) as registrar:
                if changed:self.assertEqual(admit('plan')['id'],'test_boundary');registrar.assert_called_once()
                else:
                    with self.assertRaises(LabError):admit('plan')
                    registrar.assert_not_called()
    def test_late_or_mismatched_prefix_stays_offline(self):
        proof=self.values()[2]
        self.assertFalse(command_ready(dict(proof,lead_physics_steps=2)))
        self.assertFalse(command_ready(dict(proof,parent_reconstruction_max_rad=.1)))

if __name__=='__main__':unittest.main()
