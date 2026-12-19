import copy,unittest
from b2d.lab.golf27.decisions import decision_chain,prefix
SPEC={'discrimination':{'registered_before_observation':True,'observable':'paired_observed_mechanism_outcome','preferred_values':['no_early_failure_and_golf_delivered'],'alternative_values':['early_joint_failure_persists_after_verified_early_change','golf_delivery_lost'],'preferred_method':'validate_same_fixed_candidate','alternative_method':'replan_golf_approach_and_capture_pose'}}
GOOD=dict(object_identity=True,possession=True,successor_entered=True,retained_previous=True,completed_before_deadline=True)
class Decisions(unittest.TestCase):
 def obs(self):return dict(batch='G001',complete_batch=True,comparable=True,arrivals=30,changed_commands=25,sufficient_motion_lead=True,candidate_joint_event=False,reference_delivered=True,candidate_delivered=True,candidate_complete=True,same_first_failure=True,candidate_joint_failure=True,physical_events=[dict(id='measured_fault',physics_step=1209,kind='joint_limit:right_finger1_joint2',phase='golf',is_failure=True)])
 def test_persistent_fault_changes_experiment_full_chain(self):
  r=decision_chain(SPEC,self.obs(),GOOD,GOOD)
  self.assertTrue(r['H001_discrimination']['value']);self.assertFalse(r['handoff']['value']);self.assertEqual(r['entry']['first_failure']['event_id'],'measured_fault');self.assertEqual(r['next_experiment']['next_method'],'replan_golf_approach_and_capture_pose')
 def test_joint_success_freezes_candidate(self):
  o=self.obs();o.update(candidate_joint_event=True,candidate_joint_failure=False,same_first_failure=False);r=decision_chain(SPEC,o,{**GOOD,'retained_previous':False},GOOD)
  self.assertTrue(r['handoff']['value']);self.assertEqual(r['next_experiment']['next_method'],'validate_same_fixed_candidate')
 def test_grip_loss_rejects_strategy_not_coupling(self):
  o=self.obs();o['candidate_delivered']=False;r=decision_chain(SPEC,o,GOOD,{**GOOD,'possession':False});self.assertEqual(r['H001_outcome'],'golf_delivery_lost');self.assertIn('NOT disproved',r['mechanism_interpretation'])
 def test_prefix_mismatch_redesigns_and_remains_unknown(self):
  o=self.obs();o['comparable']=False;r=decision_chain(SPEC,o,GOOD,GOOD);self.assertIsNone(r['H001_discrimination']['value']);self.assertIsNone(r['handoff']['value']);self.assertEqual(r['next_experiment']['research_action'],'redesign_comparison')
 def test_late_and_absent_motion_do_not_falsify(self):
  for key,val in [('sufficient_motion_lead',False),('changed_commands',0)]:
   o=self.obs();o[key]=val;r=decision_chain(SPEC,o,GOOD,GOOD);self.assertIsNone(r['H001_discrimination']['value']);self.assertEqual(r['next_experiment']['research_action'],'audit_upstream_coverage')
 def test_initial_rgb_mismatch_detected_even_if_q_matches(self):
  x=dict(tick=0,names=['q'],q=[0.],issued=[0.],rgb_sha256={str(i):str(i) for i in range(5)},ACT_calls=0,ACT_output_model_order=None,legal_controller_state_before_observe={});y=copy.deepcopy(x);y['rgb_sha256']['0']='different'
  r=prefix([x],[y],0);self.assertFalse(r['comparable']);self.assertEqual(r['tick'],0)
 def test_missing_prefix_evidence_is_not_pass(self):self.assertIsNone(prefix([],[],400)['comparable'])
if __name__=='__main__':unittest.main()

class HarvestedBatch(unittest.TestCase):
 def test_four_record_harvest_to_next_selection(self):
  import tempfile
  from pathlib import Path
  from unittest.mock import patch
  from b2d.lab.core import PROJECT,write,append,read
  from b2d.lab.golf27 import decisions as d,state
  base=PROJECT/'runs/lab/tmp';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base,prefix='golf27_chain_') as tmp:
   lab=Path(tmp);sp=lab/'studies/golf27';cards=[]
   for i,arm in enumerate('ABBA'):
    c=dict(id=f'G{i+1:03d}',arm=arm,episodes=[1927+i//2],run_id=f'test{i}');cards.append(c)
    first=dict(physics_step=33,joint='right_finger1_joint2');record=dict(status='complete',confirmations=[1,20,None,None],joint_event_success=False,joint60='fail',joint60_data=dict(first_formal=first),first_ball_retained_through_second=True,physical_stages=[{},dict(measured_carry_lift_spans=[dict(start=12,end=16)]),dict(entry=21)],stage_exposure=[{},dict(entered_compliant=True)])
    write(sp/'records'/f'golf27_{c["id"]}.json',record);append(sp/'results.jsonl',dict(card_id=c['id'],native=False,strict=False))
    names=[f'right_finger{k}_joint{j}' for k in range(2,6) for j in (3,4)]+['right_finger1_joint2','wrist_1_joint']
    for t in range(21):
     layer=dict(tick=t,names=names,q=[0.]*10,issued=[0.]*10,rgb_sha256={str(j):'same' for j in range(5)},legal_controller_state_before_observe={},ACT_calls=0,ACT_output_model_order=None)
     append(lab/'runs'/c['run_id']/'audit/attempt27_layers.jsonl',layer)
     append(lab/'runs'/c['run_id']/'audit/golf27_layers.jsonl',dict(tick=t,arrived=t>=5,changed_final_indices=list(range(8)) if arm=='B' and t>=5 else [],report=dict(decision='test_changed' if arm=='B' else 'reference')))
    import numpy as np
    q=np.zeros((63,10));ex=q.copy();ex[33,8]=.001
    if arm=='B':q[18:,0:8]=.1
    (sp/'series').mkdir(exist_ok=True);np.savez(sp/'series'/f'golf27_{c["id"]}.npz',q60=q,ex60=ex)
   rules=read(PROJECT/'configs/research/golf27/observations-v1.json')
   write(sp/'batches/G001.json',dict(id='G001',cards=cards,layouts=[1927,1928],plan=dict(H001=SPEC,preregistration=rules)))
   with patch.object(d,'SP',sp),patch.object(d,'LAB',lab),patch.object(state,'SP',sp):
    r=d.update_batch('G001');self.assertEqual(r['next_experiment']['next_method'],'replan_golf_approach_and_capture_pose');self.assertEqual(r['denominators']['allocated'],4);self.assertEqual(len(r['pairs']),2);self.assertEqual(d.update_batch('G001'),r)
 def test_missing_lift_proxy_is_unknown_not_empty_hand(self):
  from b2d.lab.golf27.decisions import handoff
  r=dict(confirmations=[20,50,None,None],first_ball_retained_through_second=True,physical_stages=[{},dict(measured_carry_lift_spans=[]),dict(entry=60)])
  self.assertIsNone(handoff(r)['possession'])
