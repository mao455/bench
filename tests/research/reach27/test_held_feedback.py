import importlib.util,unittest,ast
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/held_reference_v38/held_feedback.py';s=importlib.util.spec_from_file_location('held_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class HeldFeedbackTests(unittest.TestCase):
 def test_new_stable_relation_requires_twenty_measured_intervals(self):
  g=m.HeldFeedback()
  for t in range(19):self.assertFalse(g.update(t,True,[.02,0,0],.022,[0,0,0])['replan'])
  self.assertTrue(g.update(19,True,[.02,0,0],.022,[0,0,0])['replan'])
 def test_moving_or_missing_observation_cannot_replan(self):
  g=m.HeldFeedback()
  for t in range(30):self.assertFalse(g.update(t,False,[.02,0,0],.022,[0,0,0])['replan'])
  self.assertFalse(g.update(30,True,None,.022,[0,0,0])['replan'])
 def test_same_information_exits_instead_of_repeating(self):
  g=m.HeldFeedback()
  for t in range(20):r=g.update(t,True,[.001,0,0],.022,[0,0,0])
  self.assertTrue(r['revoke']);self.assertFalse(r['replan'])
 def test_release_predicate_is_unchanged_from_parent(self):
  def tree(name):
   t=ast.parse((PROJECT/f'research/work/reach27/B/rep1/{name}/sphere_route.py').read_text());return ast.dump(next(x for x in t.body if isinstance(x,ast.FunctionDef) and x.name=='release_allowed'))
  self.assertEqual(tree('held_reference_v38'),tree('split_ownership_v37'))
