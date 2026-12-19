import copy,unittest
from b2d.lab.core import digest
from b2d.lab.handoff27.research_loop import decide,discrimination,assess_handoff,first_physical_failure,validate_abandonment
from b2d.lab.handoff27.problems import validate_override

class EvidenceLoop(unittest.TestCase):
 def batch(self,name):return dict(batch=name,complete_batch=True,arrivals=2,changed_commands=10,first_failure=dict(signature=['joint_violation','golf']),discrimination=dict(value=False),handoff=dict(value=False),joint_failure=True)
 def test_two_effective_same_failure_backtrack(self):self.assertEqual(decide([self.batch('a'),self.batch('b')])['research_action'],'backtrack_mechanism')
 def test_two_nonarrivals_backtrack(self):
  a,b=self.batch('a'),self.batch('b');a['arrivals']=b['arrivals']=0
  self.assertEqual(decide([a,b])['research_action'],'backtrack_entry')
 def test_counterexample_without_score_gain_changes_method(self):
  a,b=self.batch('a'),self.batch('b');b['discrimination']=discrimination(dict(registered_before_observation=True,observable='arrived',preferred_values=[True],alternative_values=[False],alternative_method='rebuild_entry'),dict(arrived=False))
  d=decide([a,b]);self.assertEqual(d['research_action'],'follow_discriminating_evidence');self.assertEqual(d['next_method'],'rebuild_entry');self.assertFalse(d['qualification_eligible'])
 def test_real_handoff_improvement_not_forced_false(self):
  a,b=self.batch('a'),self.batch('b');good=dict(object_identity=True,possession=True,successor_entered=True,retained_previous=True,completed_before_deadline=True);bad=dict(good,possession=False);b['handoff']=assess_handoff(bad,good,True)
  self.assertEqual(decide([a,b])['research_action'],'validate_successor_gain')
 def test_missing_history_stays_unknown(self):
  a=self.batch('a');a['discrimination']=discrimination(None,None);a['handoff']=assess_handoff(None,None,False)
  self.assertIsNone(a['discrimination']['value']);self.assertEqual(decide([a])['research_action'],'resolve_unknown_offline')
 def test_arrival_does_not_discriminate(self):self.assertIsNone(discrimination(None,dict(arrived=True))['value'])
 def test_method_text_does_not_define_first_failure(self):
  e=[dict(id='later',kind='slip',phase='golf',physics_step=30,is_failure=True),dict(id='first',kind='joint_violation',phase='golf',physics_step=20,is_failure=True)]
  self.assertEqual(first_physical_failure(e)['event_id'],'first')
 def test_priority_references_are_verified(self):
  rows=[dict(id='r',events=[dict(arrived=True)])];claim=dict(record_ids=['r'],record_hashes={'r':digest(rows[0])},field='arrived',count=1);override=dict(snapshot_digest=digest(rows),reason='rare but discriminating',claims=[claim],exploratory_exception=True)
  self.assertTrue(validate_override(override,rows)['valid'])
  for mutate in ['snapshot','record','count','hash']:
   bad=copy.deepcopy(override)
   if mutate=='snapshot':bad['snapshot_digest']='old'
   if mutate=='record':bad['claims'][0]['record_ids']=['missing']
   if mutate=='count':bad['claims'][0]['count']=2
   if mutate=='hash':bad['claims'][0]['record_hashes']['r']='old'
   with self.assertRaises(ValueError):validate_override(bad,rows)
 def test_same_parameter_family_is_not_abandonment(self):
  with self.assertRaises(ValueError):validate_abandonment(dict(method='v2',mechanism_key='same',abandon_if=dict(observable='failure',possible_values=[True],alternative_method='v3',alternative_mechanism_key='same')))
if __name__=='__main__':unittest.main()

class ProxyCertainty(unittest.TestCase):
 def test_inferred_slip_does_not_become_known_first_failure(self):
  e=dict(id='proxy',kind='possible_slip',phase='golf',physics_step=5,is_failure=True,proxy_only=True)
  self.assertIsNone(first_physical_failure([e]))
