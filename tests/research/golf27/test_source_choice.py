import unittest
from b2d.lab.golf27.source_followup import kind
from b2d.lab.golf27.auto_state import choose_plan
from b2d.lab.core import LabError

class SourceChoice(unittest.TestCase):
    def setUp(self):
        self.obs=dict(joint_second=False,capture_repair_failed=True,capture_observer_admitted=False,source_command_verified=True,well_localized_rejections=0)
    def test_verified_opportunity_changes_actual_plan(self):
        altered=dict(self.obs,source_command_verified=False)
        rules=[dict(when=x,plan=dict(method=kind(x),slots=[1,2,3,4] if kind(x)=='precontact_source_trial' else [])) for x in [self.obs,altered]]
        self.assertEqual(len(choose_plan(self.obs,rules)['slots']),4)
        self.assertEqual(choose_plan(altered,rules)['slots'],[])
    def test_real_failure_and_false_rejection_required(self):
        self.assertEqual(kind(dict(self.obs,capture_repair_failed=False)),'reassess_capture_evidence')
        self.assertEqual(kind(dict(self.obs,well_localized_rejections=1)),'offline_observation_rebuild')
    def test_success_or_admissible_capture_has_priority(self):
        self.assertEqual(kind(dict(self.obs,joint_second=True)),'independent_validation')
        self.assertEqual(kind(dict(self.obs,capture_observer_admitted=True)),'replace_capture_sequence')

if __name__=='__main__':unittest.main()
