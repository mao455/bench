import json,tempfile,unittest
from pathlib import Path
import numpy as np
from b2d.control import JointLayout
from b2d.policies.custom import Policy
from b2d.lab.golf27.service import GolfSession
from b2d.lab.golf27.joints import measure_window
class Instrumentation(unittest.TestCase):
 def test_one_policy_call_logs_final_issue_without_inventing_takeover(self):
  calls=[];command=np.array([.1,.2,.3,.4],np.float32);q=np.zeros(4,np.float32)
  class Independent(Policy):
   def act(self,obs):
    calls.append(obs.q.copy());self.control_report=dict(owner='independent_first_ball',guard_modified_indices=[1])
    return command[None,:].copy()
  names=('la','lh','ra','rh');groups=dict(zip(('left_arm','left_hand','right_arm','right_hand'),((n,) for n in names)))
  policy=Independent(JointLayout(names,groups,-np.ones(4),np.ones(4),q.copy()))
  with tempfile.TemporaryDirectory() as tmp:
   session=GolfSession(policy,run=tmp,strict=False);session.dispatch({'command':'reset'})
   result=session.dispatch(dict(command='get_action_chunk',observation=dict(joint_action={'qpos':q},observation={})))
   session.dispatch(dict(command='update_after_action',observation=dict(joint_action={'qpos':q},observation={})))
   from b2d.lab.golf27.segment_analysis import command_rows
   rows=command_rows(Path(tmp),session.episode)
  self.assertEqual(len(calls),1);self.assertEqual(len(rows),1);self.assertNotIn('arrived',rows[0]);self.assertNotIn('ACT_calls',rows[0])
  np.testing.assert_array_equal(q,np.zeros(4));np.testing.assert_array_equal(result[0],command)
  np.testing.assert_array_equal(rows[0]['issued'],command);self.assertEqual(rows[0]['controller']['guard_modified_indices'],[1])
 def test_confirmation_last_physics_step_included(self):
  q=np.array([[0.],[0.],[-.0002],[0.]]);ex=np.maximum(-q,0);r=measure_window(q,q,ex,np.zeros(1),np.ones(1),np.arange(4),0,3)[0]
  self.assertEqual(r['peak_step'],2);self.assertAlmostEqual(r['outside_seconds'],1/60);self.assertEqual(r['spans'][0]['recovery_step'],3)
if __name__=='__main__':unittest.main()

class NewRunJointAudit(unittest.TestCase):
 def test_each_joint_has_its_own_diagnostic_time_and_confirmation_cut(self):
  from b2d.lab.golf27.joints import joint_details
  q=np.zeros((12,2));q[5:7,0]=-.001;q[9,0]=-.01;q[8,1]=-.02
  s=dict(q60=q,a60=np.zeros_like(q),ex60=np.maximum(-q,0),physics_steps=np.arange(12),policy_queries=np.arange(12)//3+1)
  r=joint_details(s,dict(lower=[0.,0.],upper=[1.,1.],active_joint_names=['thumb','distal']),3)
  self.assertEqual(r[0]['first_formal']['physics_step'],5);self.assertEqual(r[0]['first_diagnostic']['physics_step'],9);self.assertEqual(r[1]['first_diagnostic']['physics_step'],8)
  self.assertEqual(r[0]['before_confirmation']['peak_excess_rad'],.001);self.assertEqual(r[1]['before_confirmation']['peak_step'],8);self.assertEqual(r[0]['after_confirmation']['peak_step'],9)


import h5py
from b2d.lab.golf27.joints import audit
class MissingWindowTests(unittest.TestCase):
    def recording(self, qvalue, complete):
        with tempfile.TemporaryDirectory() as directory:
            run=Path(directory);(run/'audit').mkdir();(run/'recordings').mkdir()
            name='right_finger1_joint1';urdf=run/'model.urdf'
            urdf.write_text(f'<robot><joint name="{name}" type="revolute"><limit lower="0" upper="1"/></joint></robot>')
            layout=dict(active_joint_names=[name],full_joint_names=[name],active_indices=[0],mimic_rules=[],units={name:'rad'},lower=[0],upper=[1],urdf=str(urdf))
            (run/'audit/layout_episode_000001.json').write_text(json.dumps(layout))
            with h5py.File(run/'recordings/episode_000001.hdf5','w') as f:
                f['robot/qpos']=np.full((20,1),qvalue)
                f['action/commanded']=np.full((20,1),.5)
                f['meta/frame_count']=20
            return audit(run,1,native_complete=complete)

    def test_seen_failure_survives_missing_prefix_tail(self):
        r=self.recording(-.02,False)
        self.assertEqual(r['J400']['status'],'fail')
        self.assertEqual(r['Jfull']['status'],'fail')

    def test_unseen_prefix_tail_cannot_pass(self):
        r=self.recording(.5,True)
        self.assertEqual(r['J400']['status'],'unknown')
        self.assertEqual(r['Jfull']['status'],'pass')

    def test_truncated_clean_full_window_is_unknown(self):
        self.assertEqual(self.recording(.5,False)['Jfull']['status'],'unknown')



from b2d.lab.golf27.audit import classify_joint_delivery, stable_starts, joint_event, ordered_exposure
class OrderedExposure(unittest.TestCase):
 def test_audit_rejects_reversed_equal_and_confirmation_boundary_faults(self):
  from unittest.mock import patch
  from b2d.lab import core
  from b2d.lab.golf27 import audit as module
  for first_confirm,second_confirm,fault in ((25,20,None),(20,20,None),(10,20,59),(10,20,60),(10,20,None)):
   with self.subTest(first=first_confirm,second=second_confirm,fault=fault),tempfile.TemporaryDirectory() as directory:
    root=Path(directory);run=root/'runs/fixture';(run/'recordings').mkdir(parents=True);(root/'series').mkdir()
    measured=np.zeros((90,1))
    if fault is not None:measured[fault,0]=-.001
    q=np.r_[np.zeros((1,1)),measured[2:87:3]];commands=np.zeros_like(q)
    with h5py.File(run/'recordings/episode_000001.hdf5','w') as recording:
     recording['robot/qpos']=q;recording['action/commanded']=commands
    core.write(run/'audit/layout_episode_000001.json',dict(active_joint_names=['joint'],lower=[0],upper=[1]))
    core.write(run/'status.json',dict(state='executed'))
    core.write(run/'audit/summary.json',dict(episodes=[dict(episode=1,native_success=False)]))
    for step in range(90):core.append(run/'audit/action_trace.jsonl',dict(episode=1,qpos_post_step=measured[step].tolist(),full_target=[0.],physics_step=step,policy_queries=step//3+1))
    good=np.zeros((30,4),bool);inside=np.ones_like(good)
    good[first_confirm-9:first_confirm+1,0]=True;good[second_confirm-9:second_confirm+1,1]=True
    with patch.object(module,'LAB',root),patch.object(module,'SP',root),patch.object(module,'PROJECT',root),patch.object(module,'conditions',return_value=(inside,good,np.zeros((30,4)))):
     result=module.audit_record(dict(card='fixture',study='golf27',run='fixture',layout=1,aliases=[],score={},registration={}))
    expected=first_confirm<second_confirm and fault!=59
    self.assertIs(result['joint_event_success'],expected)
    self.assertIs(result['first_ball_retained_through_second'],first_confirm<second_confirm)
    if fault==60:self.assertEqual(result['violation_relative_to_second'],'after_confirmation')

 def test_cannot_skip_missing_second_delivery(self):
  from b2d.lab.golf27.audit import ordered_exposure
  v=ordered_exposure([10,None,30,40],50,np.zeros((150,1)),None,True,True,True)
  self.assertEqual(v[2]['status'],'predecessor_not_delivered');self.assertEqual(v[3]['status'],'predecessor_not_delivered')


class Alignment(unittest.TestCase):
 def test_confirmation_is_preaction(self):
  self.assertEqual(classify_joint_delivery(29,10),'before_or_at_confirmation');self.assertEqual(classify_joint_delivery(30,10),'after_confirmation')
 def test_censored_confirmation_is_unknown(self):self.assertEqual(classify_joint_delivery(None,10,False),'unknown')
 def test_ten_point_window_includes_last_sample(self):
  self.assertEqual(stable_starts([False]+[True]*10),[1]);self.assertEqual(stable_starts([True]*9),[])
 def test_actual_issued_command_at_first_physics_step(self):
  q=np.array([[0.],[1.1],[0.]]);a=np.array([[.1],[.2],[.3]]);ex=np.maximum(q-1,0);e=joint_event(ex,q,a,np.arange(3),np.ones(3),['joint'],np.array([-1]),np.array([1]),1e-4,'first');self.assertEqual(e['physics_step'],1);self.assertEqual(e['issued_rad'],.2);self.assertEqual(e['recovered_at_step'],2)


from b2d.lab.golf27.review import retained_ordered_count, predicate
class StrictUnknownTests(unittest.TestCase):
 def test_native_early_end_without_strict_window_is_unknown(self):
  r=predicate(dict(metric='full_strict_count',op='>=',value=1),dict(full_strict_count=0,full_strict_unknown_count=1));self.assertEqual(r['verdict'],'unknown')
 def test_known_passes_can_already_establish_a_bound(self):
  r=predicate(dict(metric='full_strict_count',op='>=',value=4),dict(full_strict_count=4,full_strict_unknown_count=1));self.assertEqual(r['verdict'],'supported')


class RetentionTests(unittest.TestCase):
    def test_temporary_entry_is_not_retained_delivery(self):
        events=[dict(first_stable_start=20,last_10_good=True),dict(first_stable_start=100,last_10_good=False),dict(first_stable_start=None,last_10_good=False)]
        self.assertEqual(retained_ordered_count(events),1)
    def test_order_unknown_and_complete(self):
        self.assertEqual(retained_ordered_count([dict(first_stable_start=100,last_10_good=True),dict(first_stable_start=20,last_10_good=True)]),0)
        self.assertEqual(retained_ordered_count([dict(first_stable_start=20,last_10_good=None)]),0)
        self.assertEqual(retained_ordered_count([dict(first_stable_start=t,last_10_good=True) for t in [20,100,200,300]]),4)

    def test_missing_native_evidence_cannot_refute_delivery(self):
        j=predicate(dict(metric='max_retained_ordered_stages',op='>=',value=2),dict(max_retained_ordered_stages=0,native_evidence_missing_count=1))
        self.assertEqual(j['verdict'],'unknown')

    def test_exec_owner_creation_binding_survives_old_process_start(self):
        import os,time,tempfile,psutil
        from pathlib import Path
        from b2d.lab.storage import live_pids
        from b2d.lab.core import write
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);created=psutil.Process(os.getpid()).create_time()
            write(p/'status.json',dict(owner_pid=os.getpid(),owner_created_at=created,started=created+600))
            self.assertIn(os.getpid(),live_pids(p))
            write(p/'status.json',dict(owner_pid=os.getpid(),owner_created_at=created-100,started=created+600))
            self.assertNotIn(os.getpid(),live_pids(p))
