import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import PROJECT,read,write,LabError
from b2d.lab.golf27 import auto_state,state
from b2d.lab.handoff27.research_loop import decide
class History(unittest.TestCase):
 def test_two_batches_and_repeat_do_not_erase_history(self):
  with tempfile.TemporaryDirectory(dir=PROJECT/'runs/lab/tmp') as tmp:
   sp=Path(tmp);source=sp/'source.json';write(source,{'real_input_fixture':True})
   base=dict(complete_batch=True,arrivals=2,changed_commands=3,first_failure=dict(signature=['same_fault','golf']),joint_failure=True,discrimination=dict(value=False),handoff=dict(value=False))
   with patch.object(auto_state,'SP',sp),patch.object(state,'SP',sp),patch.object(auto_state,'mark'):
    auto_state.record_history('G010',dict(base,batch='G010'),source,'shared_mechanism')
    r=auto_state.record_history('G011',dict(base,batch='G011'),source,'shared_mechanism');self.assertEqual(r['decision']['research_action'],'backtrack_mechanism')
    again=auto_state.record_history('G011',dict(base,batch='G011'),source,'shared_mechanism');self.assertEqual(r,again);self.assertEqual(len(list((sp/'auto_history').glob('*.json'))),2)
 def test_changed_observation_changes_actual_plan_identity(self):
  rules=[dict(when={'joint_second':True},plan={'candidate':'frozen_child','design':'independent_validation'}),dict(when={'joint_second':False},plan={'candidate':'approach_rebuild','design':'randomized_development'})]
  a=auto_state.choose_plan({'joint_second':True},rules);b=auto_state.choose_plan({'joint_second':False},rules);self.assertNotEqual(a['candidate'],b['candidate']);self.assertNotEqual(a['design'],b['design'])
 def test_unknown_is_not_a_favorable_selection(self):
  with self.assertRaises(LabError):auto_state.choose_plan({'joint_second':None},[dict(when={'joint_second':True},plan='validate')])
if __name__=='__main__':unittest.main()

class Registration(unittest.TestCase):
 def setUp(self):
  from b2d.lab import core
  self.core=core;self.tmp=tempfile.TemporaryDirectory(dir=PROJECT/'runs/lab/tmp');self.lab=Path(self.tmp.name);self.sp=self.lab/'studies/golf27';self.sp.mkdir(parents=True)
  self.patches=[patch.object(core,'LAB',self.lab),patch.object(state,'LAB',self.lab),patch.object(state,'SP',self.sp),patch.object(auto_state,'LAB',self.lab),patch.object(auto_state,'SP',self.sp),patch.object(auto_state,'verify_tools',return_value={'lock':'TEST'}),patch.object(auto_state,'next_layout',side_effect=lambda n:list(range(1929,1929+n))),patch.object(auto_state,'mark')]
  for p in self.patches:p.start()
  write(self.sp/'authorization.json',dict(study='golf27',simulation_authorized=True,authorization_id='TEST',user_authorization='isolated test only',max_runs=8,max_policy_steps=9520,max_wall_seconds=7200,per_run_seconds=1800,workers=1,split='paired',training=0))
  self.source=self.sp/'evidence.json';write(self.source,{'outcome':False})
  self.core.write(self.sp/'stop_before_midnight.json',dict(authorization_id=self.core.read(self.sp/'authorization.json')['authorization_id'],simulation_dispatch_deadline_epoch=__import__('time').time()+43200))
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
  for p in self.lab.rglob('*'):
   if p.is_file():p.chmod(0o600)
  self.tmp.cleanup()
 def plan(self,value):
  options=[]
  for arm,design in [('A','rebuild'),('B','validate')]:
   path=state.CANDIDATES[arm];c={'B':{'path':str(path.relative_to(PROJECT)),'sha256':state.candidate_hash(path)}}
   options.append(dict(method=design,candidates=c,slots=[{'arm':'B','layout_offset':0}],design=design))
  write(self.source,{'selection_observation':{'success':value}})
  rules=[dict(when={'success':False},plan=options[0]),dict(when={'success':True},plan=options[1])];selected=auto_state.choose_plan({'success':value},rules)
  p=dict(**selected,mechanism_key='shared',abandon_if=dict(observable='success',possible_values=[False],alternative_method='other',alternative_mechanism_key='other'),tools_lock='TEST',evidence_source=str(self.source.relative_to(PROJECT)),evidence_sha256=self.core.sha(self.source),selection_rules=rules,selection_observation={'success':value},chosen_plan=selected,discrimination={});path=self.sp/'plans'/f'{value}.json';write(path,p);return path
 def test_observation_changes_registered_candidate_and_design(self):
  from b2d.lab.handoff27.research_loop import discrimination,assess_handoff,decide
  spec=dict(registered_before_observation=True,observable='result',preferred_values=['pass'],alternative_values=['fail'],preferred_method='validate',alternative_method='rebuild')
  def selected(value):
   d=discrimination(spec,{'result':value});h=assess_handoff(None,None,False);decision=decide([dict(batch='TEST',complete_batch=True,arrivals=1,changed_commands=1,first_failure=None,joint_failure=False,discrimination=d,handoff=h)]);return decision['next_method']=='validate'
  a=auto_state.register_plan(self.plan(selected('fail')));self.core.append(self.sp/'results.jsonl',{'card_id':a['cards'][0]['id']})
  b=auto_state.register_plan(self.plan(selected('pass')));self.assertNotEqual(a['cards'][0]['candidate'],b['cards'][0]['candidate']);self.assertNotEqual(a['plan']['design'],b['plan']['design']);self.assertEqual(state.budget()['reserved_runs'],2)
 def test_selected_identity_cannot_hide_other_execution(self):
  p=self.plan(False);x=read(p);x['candidates']=read(self.plan(True))['candidates'];write(p,x)
  with self.assertRaises(LabError):auto_state.register_plan(p)
  self.assertEqual(state.budget()['reserved_runs'],0)
 def test_interrupted_registry_commit_resumes_without_double_charge(self):
  p=self.plan(False);reserve=auto_state.reserve
  def interrupted(*args,**kw):reserve(*args,**kw);raise RuntimeError('after reserve before card')
  with patch.object(auto_state,'reserve',side_effect=interrupted):
   with self.assertRaises(RuntimeError):auto_state.register_plan(p)
  self.assertEqual(state.budget()['reserved_runs'],1);a=auto_state.register_plan(p);b=auto_state.register_plan(p);self.assertEqual(a,b)
  with self.core.registry() as db:self.assertEqual(db.execute('select count(*) from samples').fetchone()[0],1)
  self.assertEqual(len(self.core.lines(self.sp/'experiments.jsonl')),1);self.assertFalse((self.sp/'clock.json').exists())
 def test_new_runner_reaches_executor_boundary_without_simulation(self):
  from b2d.lab.golf27 import auto_runner
  b=auto_state.register_plan(self.plan(False));c=b['cards'][0]
  with patch.object(auto_runner,'SP',self.sp),patch.object(auto_runner,'LAB',self.lab),patch.object(auto_runner,'verify_tools',return_value={'lock':'TEST'}),patch.object(auto_runner,'verify_official'),patch.object(auto_runner,'heartbeat',return_value={'status':'ok'}),patch.object(auto_runner,'_launch',return_value={'test':'executor_boundary'}) as launch:
   out=auto_runner.execute(c['id'])
  self.assertEqual(out,{'test':'executor_boundary'});launch.assert_called_once();self.assertTrue((self.sp/'clock.json').exists());self.assertEqual(state.budget()['reserved_runs'],1)
