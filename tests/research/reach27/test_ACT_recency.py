import importlib.util,sys,unittest
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/recent_ACT_v26';sys.path.insert(0,str(p));spec=importlib.util.spec_from_file_location('recency_candidate_test',p/'controller.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ACTRecencyTests(unittest.TestCase):
 def policy(self,t):
  p=object.__new__(m.Policy);p.t=t;p.actor=SimpleNamespace(temporal_agg_k=.2,temporal_agg=True,query_frequency=1,num_queries=30,t=17,policy=SimpleNamespace(training=False),all_time_actions=object());p.events=[];p.event=lambda name,**kw:p.events.append((name,kw));return p
 def test_first400_keeps_original_forecast_rule(self):
  p=self.policy(400);p._prefer_recent_forecasts();self.assertEqual(p.actor.temporal_agg_k,.2);self.assertEqual(p.events,[])
 def test_recency_switch_preserves_actor_and_history(self):
  p=self.policy(401);actor=p.actor;cache=actor.all_time_actions;p._prefer_recent_forecasts();p._prefer_recent_forecasts();self.assertIs(p.actor,actor);self.assertIs(p.actor.all_time_actions,cache);self.assertEqual(p.actor.t,17);self.assertEqual(len(p.events),1);self.assertEqual(p.actor.temporal_agg_k,-.2)
 def test_same_strength_reverses_prediction_age_preference(self):
  p=self.policy(401);p._prefer_recent_forecasts();age=np.arange(29,-1,-1);old=np.exp(-.2*np.arange(30));old/=old.sum();new=np.exp(-p.actor.temporal_agg_k*np.arange(30));new/=new.sum();self.assertGreater(old@age,24);self.assertLess(new@age,5);self.assertGreater(new[-1],new[0])
 def test_training_or_unknown_aggregation_is_not_silently_accepted(self):
  p=self.policy(401);p.actor.policy.training=True
  with self.assertRaises(ValueError):p._prefer_recent_forecasts()
  p=self.policy(401);p.actor.query_frequency=30
  with self.assertRaises(ValueError):p._prefer_recent_forecasts()
