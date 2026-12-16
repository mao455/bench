import unittest
from b2d.lab.solve27.report import full_native,prediction_tables,retained_prefix
class Reporting(unittest.TestCase):
 def test_valid_failure_is_denominator(self):
  self.assertTrue(full_native({'policy_query_count':1190,'steps':3570,'success':False},{'policy_steps':1190}))
 def test_short_is_not_full(self):
  self.assertFalse(full_native({'policy_query_count':400,'steps':1200,'success':False},{'policy_steps':400}))
 def test_native_early_success(self):
  self.assertTrue(full_native({'policy_query_count':900,'steps':2700,'success':True},{'policy_steps':1190}))
 def test_unknown_and_not_reached(self):
  t=prediction_tables([{'candidate':'v','prediction':'pass','outcome':'fail'},{'candidate':'v','prediction':'pass','outcome':'not_reached'},{'candidate':'v','prediction':'unknown','outcome':'pass'}])['v / sequential']
  self.assertEqual((t['FP'],t['unknown'],t['not_reached'],t['judged_coverage']),(1,1,1,1/3))
 def test_retention_requires_order(self):
  self.assertEqual(retained_prefix([{'first_stable_start':20,'last_10_good':True},{'first_stable_start':10,'last_10_good':True}]),1)

class NativeFatal(unittest.TestCase):
 def test_only_fatal_marker(self):
  from b2d.lab.solve27.runner import native_fatal
  self.assertFalse(native_fatal('[Warning] camera issue'))
  self.assertTrue(native_fatal('prefix\n[run_policy] FATAL ERROR: camera tensors empty\nTraceback:'))
 def test_endpoint_tables_separate(self):
  a=prediction_tables([{'candidate':'v','endpoint':'entry','prediction':'pass','outcome':'fail'},{'candidate':'v','endpoint':'error_reduction','prediction':'pass','outcome':'pass'}])
  self.assertEqual(len(a),2)

class EarlyPhysicsStop(unittest.TestCase):
 def test_stable_success_mid_last_action(self):
  self.assertTrue(full_native({'policy_query_count':796,'steps':2386,'success':True},{'policy_steps':1190}))
 def test_missing_entire_last_action_is_invalid(self):
  self.assertFalse(full_native({'policy_query_count':796,'steps':2385,'success':True},{'policy_steps':1190}))
 def test_short_failure_is_invalid(self):
  self.assertFalse(full_native({'policy_query_count':796,'steps':2386,'success':False},{'policy_steps':1190}))

class PairedEvidence(unittest.TestCase):
 def test_mid_action_early_success_pair_is_full(self):
  from b2d.lab.solve27.comparison import pair_records,summarize
  def record(policy,success,queries,steps):
   e={'episode':1307,'layout_fingerprint':'same','source_metrics':{'success':success,'policy_query_count':queries,'steps':steps},'policy_queries':queries,'physics_steps':steps,'native_success':success,'strict_status':'pass' if success else 'fail'}
   m={'split':'probe','plan':{'policy_steps':1190,'channel':'full'},'source_hash':policy}
   return {'run':policy,'policy':policy,'manifest':m,'episode':e}
  pairs=pair_records([record('feasible_act_v2',False,1190,3570),record('rgb_enclosure_v2',True,796,2386)],'feasible_act_v2')
  self.assertEqual(len(pairs),1);self.assertTrue(pairs[0]['full_task_comparison'])
  self.assertEqual(summarize(pairs)['rgb_enclosure_v2']['native_full_table']['new_only'],1)

class MatchedReport(unittest.TestCase):
 def test_preserves_baseline_only_failure(self):
  from b2d.lab.solve27.report import matched_best
  rows=[{'candidate':'v','full_task_comparison':True,'split':'paired','episode':1,'native':[True,False],'strict':['pass','fail']},{'candidate':'v','full_task_comparison':True,'split':'paired','episode':2,'native':[True,True],'strict':['pass','pass']}]
  r=matched_best({'pairs':rows},'v');self.assertEqual(r['native_successes'],[2,1]);self.assertEqual(r['candidate_only_complete'],0);self.assertEqual(r['baseline_only_complete'],1)
