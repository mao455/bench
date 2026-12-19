import unittest
from b2d.lab.golf27.decision_scope import scope
from b2d.lab.handoff27.research_loop import decide

class DecisionScope(unittest.TestCase):
    def entry(self,batch='one'):
        return dict(batch=batch,complete_batch=True,arrivals=0,changed_commands=0,joint_failure=True,first_failure=None,handoff=dict(value=None),discrimination=dict(value=True,verdict='reject_preferred',observation='source_domain_unreached',next_method='replace_capture',nonarrival_counterexample=False))
    def test_untriggered_is_not_a_mechanism_refutation(self):
        original=self.entry();effective,change=scope(original)
        self.assertIsNone(effective['discrimination']['value']);self.assertTrue(original['discrimination']['value']);self.assertIsNotNone(change)
        self.assertEqual(decide([original])['research_action'],'follow_discriminating_evidence')
        self.assertEqual(decide([effective])['research_action'],'resolve_unknown_offline')
    def test_two_nonarrivals_still_backtrack_entry(self):
        self.assertEqual(decide([scope(self.entry(b))[0] for b in ['one','two']])['research_action'],'backtrack_entry')
    def test_explicit_nonarrival_counterexample_kept(self):
        original=self.entry();original['discrimination']['nonarrival_counterexample']=True
        effective,change=scope(original);self.assertTrue(effective['discrimination']['value']);self.assertIsNone(change)
    def test_actual_reached_intervention_not_erased(self):
        original=self.entry();original.update(arrivals=10,changed_commands=10)
        self.assertIsNone(scope(original)[1])

if __name__=='__main__':unittest.main()
