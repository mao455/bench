import importlib.util,sys,unittest
from types import SimpleNamespace,ModuleType
from unittest.mock import patch
import numpy as np
from b2d.lab.core import PROJECT
P=PROJECT/'research/work/golf27/B/rep1/thumb_opposition_v1'
def load(name,file):
 s=importlib.util.spec_from_file_location(name,P/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class ThumbPosture(unittest.TestCase):
 def test_guarded_command_only_changes_thumb_and_keeps_slew(self):
  m=load('tested_grasp_thumb','grasp_thumb.py');guard=ModuleType('tracking_guard');guard.checked=lambda *args:(True,[],3)
  names=['other']+[f'right_finger1_joint{i}' for i in range(1,5)];p=SimpleNamespace(layout=SimpleNamespace(names=names),last_target=np.array([.3,.2,.2,.2,.2]),routes=SimpleNamespace(geometry=None));obs=SimpleNamespace(q=p.last_target);parent=np.array([.31,.21,.21,.21,.21])
  with patch.dict(sys.modules,{'tracking_guard':guard}):
   out,r=m.admit(p,obs,parent,np.array([.8,.8,.8,.8]));self.assertEqual(out[0],parent[0]);self.assertLessEqual(np.max(abs(out[1:]-p.last_target[1:])),.06000001);self.assertTrue(r['accepted'])
   guard.checked=lambda *args:(False,['collision'],3);out,r=m.admit(p,obs,parent,np.array([.8]*4));np.testing.assert_array_equal(out,parent);self.assertFalse(r['accepted'])
 def test_one_parent_call_and_ownership_stops_intervention(self):
  events=[]
  class Parent:
   def reset(self):
    self.act_queries=0;self.bridge_done=True;self.downstream_stopped=False;self.owned=False;self.preshape=SimpleNamespace(started=True,finished=False);self.choice27_raw_ACT_proposal=np.array([0.]);self.t=401;self.layout=SimpleNamespace(pack=lambda x:x,unpack=lambda x:x);self.robot=None
   def act(self,obs):self.act_queries+=1;return np.array([[0.]],np.float32)
   def event(self,event,**kw):events.append((event,kw))
  ref=ModuleType('reference_controller');ref.Policy=Parent;planner=ModuleType('grasp_thumb');planner.solve=lambda *args:(np.array([.5]),{'reason':'fixture'});planner.admit=lambda *args:(np.array([.1]),dict(accepted=True))
  with patch.dict(sys.modules,{'reference_controller':ref,'grasp_thumb':planner}):
   m=load('tested_opposition_controller','controller.py');p=m.Policy();p.reset();a=p.act(None);self.assertEqual(p.act_queries,1);self.assertAlmostEqual(a[0,0],.1);p.owned=True;a=p.act(None);self.assertEqual(p.act_queries,2);self.assertEqual(a[0,0],0.);self.assertEqual(events[-1][1]['domain'],'unavailable')
if __name__=='__main__':unittest.main()

class ActualPostureSelection(unittest.TestCase):
 def test_measured_joint_success_changes_actual_method_and_design(self):
  from b2d.lab.golf27.posture_followup import selection
  obs=dict(any_frozen_candidate_joint_feasible=False,all_audits_complete=True,whole_thumb_replay_early_change=True,full_visual_capture_not_supported=True)
  a=selection(obs);b=selection(dict(obs,any_frozen_candidate_joint_feasible=True),str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'))
  self.assertEqual(a['method'],'thumb_opposition_v1');self.assertNotEqual(a['candidates']['B'],b['candidates']['B']);self.assertEqual(len(b['slots']),5)
