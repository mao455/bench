import unittest,copy,numpy as np
from b2d.lab.attempt27.problems import select_problem
from b2d.lab.attempt27.service import AttemptSession
class Mechanisms(unittest.TestCase):
 def test_actual_counterexample_changes_choice(self):
  e=[dict(run='anonymous1',layout=1,events=[dict(kind='repeated_encirclement')])]
  self.assertEqual(select_problem(e)['chosen_problem'],'retry_without_changed_entry')
  e.append(dict(run='anonymous2',layout=2,events=[dict(kind='joint_excursion')]))
  self.assertEqual(select_problem(e)['chosen_problem'],'joint_compliance')
 def test_logging_does_not_call_actor_twice_or_change_command(self):
  class Parent:
   def act(self,obs):return self.actor.get_action(obs)+1
  class Policy(Parent):
   def __init__(self):self.calls=0;self.load_actor()
   def load_actor(self):
    owner=self
    class Actor:
     def get_action(self,obs):owner.calls+=1;return np.array([[.25,.5]])
    self.actor=Actor()
   def act(self,obs):return super().act(obs)*2
  p=Policy();expected=p.act(None);p.calls=0
  AttemptSession.instrument(None,p);p.load_actor();actual=p.act(None)
  np.testing.assert_array_equal(actual,expected);self.assertEqual(p.calls,1)
  np.testing.assert_array_equal(p._attempt_raw,[[.25,.5]])
  self.assertEqual(len(p._attempt_layers),2)
if __name__=='__main__':unittest.main()

class Contracts(unittest.TestCase):
 def setUp(self):
  from b2d.lab.attempt27.contracts import Observation,Target
  self.o=Observation((.2,.3,.1),100,'sphere','base',3,'wrist',.005)
  self.t=Target((.2,.3,.1),'sphere','base',3)
 def test_c125_fresh_conflict_and_stale_near_both_block(self):
  from dataclasses import replace
  from b2d.lab.attempt27.contracts import closure
  self.assertFalse(closure(105,replace(self.o,conflicting=True),self.t,100)['allow'])
  self.assertFalse(closure(120,self.o,self.t,100)['allow'])
 def test_identity_unknown_blocks_and_reliable_recovery_allows(self):
  from dataclasses import replace
  from b2d.lab.attempt27.contracts import closure
  self.assertFalse(closure(105,replace(self.o,identity=None),self.t,100)['allow'])
  self.assertTrue(closure(105,self.o,self.t,100)['allow'])
  fresh=replace(self.o,tick=120,version=4);target=replace(self.t,observation_version=4)
  self.assertFalse(closure(120,fresh,self.t,100)['allow'])
  self.assertTrue(closure(120,fresh,target,100)['allow'])
 def test_frame_mismatch_is_not_freshness(self):
  from dataclasses import replace
  from b2d.lab.attempt27.contracts import closure
  self.assertFalse(closure(105,replace(self.o,frame='world'),self.t,100)['allow'])
 def test_identical_retry_blocked_changed_entry_retained(self):
  from b2d.lab.attempt27.contracts import retry
  self.assertFalse(retry({'gap':.01},{'gap':.01},{'gap':.02})['allow'])
  self.assertTrue(retry({'gap':.01},{'gap':.04},{'gap':.02})['allow'])

class SourceContinuity(unittest.TestCase):
 def test_real_jump_scale_then_stale_close_is_blocked(self):
  from b2d.lab.attempt27.source_contract import SourceContract
  c=SourceContract((0,0,0),537,'wrist');c.bind()
  r=c.update(545,(.111249,0,0),545,'supported')
  self.assertFalse(r['accepted']);self.assertFalse(c.check(545,100)['allow'])
  self.assertFalse(c.check(565,100)['allow'])
  c.update(566,(0,0,0),566,'wrist');c.bind();self.assertTrue(c.check(566,100)['allow'])
 def test_coherent_new_center_requires_new_target(self):
  from b2d.lab.attempt27.source_contract import SourceContract
  c=SourceContract((0,0,0),0,'one');c.bind()
  for t in [20,21,22]:r=c.update(t,(.1,0,0),t,'two')
  self.assertTrue(r['replan']);self.assertFalse(c.check(22,100)['allow']);c.bind();self.assertTrue(c.check(22,100)['allow'])

class CycleCompletionTests(unittest.TestCase):
 def test_hand_motion_without_object_evidence_never_completes(self):
  from b2d.lab.attempt27.cycle_completion import CycleCompletion
  c=CycleCompletion();P=np.eye(4)
  for t in range(30):
   P[2,3]=t*.01;r=c.update(t,dict(center=[0,0,.02],observed_tick=t),None,P,None)
  self.assertFalse(r['confirmed_held_or_delivered'])
 def test_current_rising_object_stable_in_hand_is_allowed(self):
  from b2d.lab.attempt27.cycle_completion import CycleCompletion
  c=CycleCompletion();P=np.eye(4);c.update(0,dict(center=[0,0,.02],observed_tick=0),None,P,None)
  for t in range(1,16):
   P[2,3]=.03+t*.002;r=c.update(t,None,dict(center=[0,0,.02+P[2,3]]),P,None)
  self.assertTrue(r['confirmed_held_or_delivered'])

class ResearchLoopRegression(unittest.TestCase):
 def test_two_episodes_in_one_run_survive_merge(self):
  from b2d.lab.attempt27.research_loop import merge_records
  old=[dict(run='shared',layout=1,events=[dict(kind='joint_excursion')]),dict(run='shared',layout=2,events=[])]
  new=[dict(run='new',layout=3,events=[])]
  merged=merge_records(old,new)
  self.assertEqual({(r['run'],r['layout']) for r in merged},{('shared',1),('shared',2),('new',3)})
 def test_threshold_rename_does_not_clear_failed_mechanism(self):
  from b2d.lab.attempt27.research_loop import mechanism_key
  from b2d.lab.attempt27.state import eligibility
  m=dict(goal='object lifted',first_failure='lost capture',decision='close after measured approach',inputs=['q','RGB'],freedoms=['wait'],ownership='controller',assumptions=['height implies possession'],trigger='gap below10mm')
  changed=dict(m,trigger='gap below12mm')
  evidence=[dict(batch='one',mechanism_key=mechanism_key(m),complete_batch=True,arrivals=0),dict(batch='two',mechanism_key=mechanism_key(m),complete_batch=True,arrivals=0)]
  self.assertFalse(eligibility(changed,evidence)['eligible'])

class SupportObservationRegression(unittest.TestCase):
 def test_current_source_below_support_replaced_but_valid_source_retained(self):
  from b2d.lab.attempt27.support_observation import choose_supported
  bad=dict(center=[0,0,-.02],source='triangulated',fill=1.)
  good=dict(center=[0,0,.047],source='wrist',fill=.9)
  selected,report=choose_supported(bad,[good],[0,0,0],0,.05,np.eye(3),np.zeros(3))
  self.assertIs(selected,good);self.assertTrue(report['changed'])
  selected,report=choose_supported(good,[bad],[0,0,0],0,.05,np.eye(3),np.zeros(3))
  self.assertIs(selected,good);self.assertFalse(report['changed'])
 def test_missing_support_does_not_fabricate_exclusion(self):
  from b2d.lab.attempt27.support_observation import choose_supported
  p=dict(center=[0,0,-.02],source='one')
  chosen,r=choose_supported(p,[],None,None,.05,np.eye(3),np.zeros(3));self.assertIs(chosen,p);self.assertFalse(r['changed'])
  chosen,r=choose_supported(p,[],[0,0,0],11,.05,np.eye(3),np.zeros(3));self.assertIs(chosen,p)
