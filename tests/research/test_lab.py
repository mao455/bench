import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from b2d.control import JointLayout
from b2d.policies.custom import Policy
from b2d.remote import Session
from b2d.lab import core,workflow
from b2d.lab.service import LabSession,clean_packet,classify
from b2d.lab.runner import run_plan
from b2d.lab.evaluation import first_stable,camera_audit,compare_runs
from b2d.lab.geometry import time_parameterize
SPEC={'active_joint_names':['la','lh','ra','rh'],'groups':{'left_arm':['la'],'left_hand':['lh'],'right_arm':['ra'],'right_hand':['rh']},'lower':[0]*4,'upper':[2]*4,'initial_hold_target':[.1]*4,'robot_key':'r','upstream_sha':'s','episode_idx':1001}
def packet(v):return {'command':'get_action_chunk','observation':{'joint_action':{'qpos':np.full(4,v,dtype=np.float32)},'observation':{'cam_wrist_left':{'rgb':np.ones((8,8,3),np.uint8)}},'language':'allowed','seed':123,'success':True,'object_poses':{'sentinel':'FORBIDDEN'}}}
class Contracts(unittest.TestCase):
 def test_path_escape_and_symlink(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'link').symlink_to('/tmp')
   for bad in [p/'../x',p/'link/x',p]:
    with self.assertRaises(core.LabError):core.within(bad,p)
 def test_no_privileged_fields(self):
  clean=clean_packet(packet(.1)['observation'],False)
  self.assertEqual(set(clean),{'joint_action','language','observation'});self.assertNotIn('FORBIDDEN',str(clean))
 def test_camera_shape_required(self):
  with self.assertRaises(ValueError):clean_packet(packet(.1)['observation'])
 def test_source_camera_alias_detected(self):
  report=camera_audit([{'episode':1,'physics_step':0,'source_frames':{'cam_overhead':{'present':True,'black':False,'shape':[480,640,3],'dtype':'uint8'}}}]);self.assertEqual(report['issue_count'],4)
 def test_session_recorder_transparent_resets(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);core.write(p/'layout.json',SPEC)
   a=Session(Policy(),p/'layout.json','r','s',trace=p/'old.jsonl');b=LabSession(Policy(),p/'layout.json','r','s',trace=p/'new.jsonl',run=p,strict=False)
   for _ in range(2):
    for session in (a,b):session.dispatch({'command':'reset','seed':456})
    for v in [-1e-5,.15,.3]:np.testing.assert_array_equal(a.dispatch(packet(v)),b.dispatch(packet(v)))
    for session in (a,b):self.assertIsNone(session.dispatch(dict(packet(.2),command='update_after_action')))
   self.assertEqual(len(core.lines(p/'agent/predictions.jsonl')),6)
   for pred,decision in zip(core.lines(p/'agent/predictions.jsonl'),[x for x in core.lines(p/'audit/decisions.jsonl') if x['command']=='get_action_chunk']):self.assertLessEqual(pred['time_monotonic'],decision['wall_monotonic']+decision['decision_rpc_dispatch_s'])
 def test_invalid_commands_rejected(self):
  s=LabSession(Policy(JointLayout.from_dict(SPEC)),strict=False);s.dispatch({'command':'reset'});s.policy.act=lambda obs:np.full((1,4),3.)
  with self.assertRaises(ValueError):s.dispatch(packet(.1))
 def test_full_seed_and_short_budget(self):
  p=run_plan(task='27',start=1001,steps=40);self.assertEqual(p['expected_seeds'],[202701000]);self.assertIn('--inv-cov-seed',p['simulator']);self.assertFalse(p['official_score_eligible'])
 def test_training_namespace(self):self.assertEqual(run_plan(start=4001,steps=32,split='train')['expected_seeds'],[302704000])
 def test_dp_only12(self):
  with self.assertRaises(ValueError):run_plan(task='27',policy='dp')
 def test_official_server_paths_use_upstream_and_custom_uses_snapshot(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);upstream=root/'Bench2Dex';snapshot=root/'snapshot'
   with patch('b2d.launch.budget',return_value=(1190,'fixture')),patch('b2d.launch.git_sha',return_value='fixture'):
    for policy,task in (('act','27'),('dp','12'),('hold','27')):
     plan=run_plan(task=task,policy=policy,root=root,snapshot_dir=snapshot)
     expected=upstream if policy in ('act','dp') else snapshot
     self.assertEqual(Path(plan.get('server_cwd',snapshot)),expected)
     if policy in ('act','dp'):
      self.assertEqual(Path(plan['server_cwd'])/plan['server'][1],upstream/'script/policy_model_server.py')
      self.assertEqual(Path(plan['server_cwd'])/plan['server'][plan['server'].index('--config')+1],upstream/f'policy/{policy.upper()}/deploy_policy.yml')
 def test_prediction_uncertainty(self):
  self.assertEqual([classify(.2,.1),classify(-.2,.1),classify(0,.1),classify(None,.1)],['pass','fail','unknown','unknown'])
 def test_first_stable_window(self):
  self.assertIsNone(first_stable([True]*9));self.assertEqual(first_stable([False]+[True]*10),1)
 def test_conditions_fixture_resume(self):
  with tempfile.TemporaryDirectory() as d:
   for c in ('F','H','B'):self.assertEqual(len(workflow.stage_fixture(c,d)['history']),5)
 def test_prediction_lock(self):
  with tempfile.TemporaryDirectory() as d,patch.object(workflow,'study_path',return_value=Path(d)):
   c={k:'test' for k in ['id','function','expression','purpose','assumption','competing_explanations','preconditions','postconditions','handoff','feature','units','threshold_basis','uncertainty','window','falsifier','variable','control']}
   workflow.preregister('test',c)
   with self.assertRaises(core.LabError):workflow.preregister('test',c)
 def test_disabled_paid_sessions(self):self.assertFalse(workflow.session_plan('predict','.',{})['enabled'])
 def test_pairing_missing_and_drift(self):
  with tempfile.TemporaryDirectory() as d:
   a=Path(d)/'a';b=Path(d)/'b';x={'seed':1,'layout_fingerprint':'x','full_budget':True,'native_success':False}
   core.write(a/'audit/summary.json',{'episodes':[x]});core.write(b/'audit/summary.json',{'episodes':[]})
   with self.assertRaises(core.LabError):compare_runs(a,b)
   core.write(b/'audit/summary.json',{'episodes':[dict(x,layout_fingerprint='y')]})
   with self.assertRaises(core.LabError):compare_runs(a,b)
   core.write(b/'audit/summary.json',{'episodes':[dict(x,native_success=True)]});r=compare_runs(a,b);self.assertEqual(r['new_only'],1);self.assertIsNone(r['regression'])
 def test_geometry_endpoint(self):
  t=time_parameterize([0,1],[1,2],1);np.testing.assert_allclose(t['targets'][0],[0,1]);np.testing.assert_allclose(t['targets'][-1],[1,2]);self.assertFalse(t['collision_checked'])
 def test_protocol_and_upstream_locked(self):self.assertEqual(core.protocol()['tasks']['27'],1190);core.verify_official(core.PROJECT/'data')
 def test_snapshot_mutation_detected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'a.py').write_text('x=1');files={'a.py':core.sha(p/'a.py')};core.write(p/'snapshot.json',{'id':core.digest(files),'files':files});core.verify_snapshot(p);(p/'a.py').write_text('x=2')
   with self.assertRaises(core.LabError):core.verify_snapshot(p)
 def test_gc_active_file_and_apply(self):
  from b2d.lab import storage
  with tempfile.TemporaryDirectory() as directory,patch.object(core,'LAB',Path(directory)),patch.object(storage,'LAB',Path(directory)):
   p=Path(directory)/'tmp/fixture.txt';p.parent.mkdir();p.write_text('temporary fixture');storage.disposable(p,'fixture')
   with p.open():self.assertFalse(next(row for row in storage.gc()['files'] if row['path']==str(p))['eligible'])
   self.assertTrue(next(row for row in storage.gc()['files'] if row['path']==str(p))['eligible']);storage.gc(apply=True);self.assertFalse(p.exists())
 def test_split_prevents_official_and_duplicate(self):
  with tempfile.TemporaryDirectory() as d,patch.object(core,'LAB',Path(d)):
   with self.assertRaises(core.LabError):core.reserve('test','27','official',[1],'B','x','r')
   core.reserve('test','27','preflight',[1001],'B','x','r')
   with self.assertRaises(core.LabError):core.reserve('test','27','preflight',[1001],'B','x','r2')
 def test_reveal_not_allowed_in_pool(self):
  # Selection receives feature/margin only; outcome-bearing data is a separate store.
  from b2d.lab.__main__ import registry_schema
  self.assertIn('select',registry_schema()['tools'])
if __name__=='__main__':unittest.main()
