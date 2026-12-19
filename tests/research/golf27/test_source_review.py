import unittest
from b2d.lab.golf27.source_review import outcome
class SourceDecision(unittest.TestCase):
 def test_no_source_command_cannot_be_called_repair(self):
  r=dict(status='complete',joint_event_success=False,confirmations=[200,None,None,None],stage_exposure=[dict(entered_compliant=True,new_first_violation=False)]);s=dict(Q1='pass',M='pass')
  self.assertIsNone(outcome([r],[dict(changed_sources=5,changed_commands=0)],['B'],[s]))
  self.assertEqual(outcome([r],[dict(changed_sources=5,changed_commands=1)],['B'],[s]),'entry_repaired_observed')
  self.assertEqual(outcome([r],[dict(changed_sources=0,changed_commands=0)],['B'],[s]),'source_domain_unreached')
 def test_joint_second_takes_priority(self):
  self.assertEqual(outcome([dict(joint_event_success=True)],[{}],['B'],[{}]),'joint_success_observed')
if __name__=='__main__':unittest.main()
