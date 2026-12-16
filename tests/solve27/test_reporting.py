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
