import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import LabError,write,read
from b2d.lab.domain27 import tree,state
class Contracts(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.sp=Path(self.tmp.name);self.patch=patch.object(tree,'SP',self.sp);self.patch.start()
  tree.save({'purpose':'fixture','constraints':{},'current_path':['H'],'nodes':[{'id':'H','title':'hypothesis','status':'active'}]})
 def tearDown(self):self.patch.stop();self.tmp.cleanup()
 def card(self,id='c',candidate=None):return dict(id=id,hypothesis='H',parent_version='x',unique_mechanism='x',fixed=[],split='probe',episodes=[1308],candidate=candidate,prediction='P',reason='R',revoke_if='F',metrics={'G':'hold'},budget=1,tree_choice='x',sequential_counterfactual='x')
 def test_append_only(self):
  tree.preregister(self.card())
  with self.assertRaises(LabError):tree.preregister(self.card())
 def test_missing_prediction(self):
  c=self.card();del c['prediction']
  with self.assertRaises(LabError):tree.preregister(c)
 def test_refuted_inheritance(self):
  t=tree.tree();t['nodes'][0]['status']='refuted';tree.save(t)
  with self.assertRaises(LabError):tree.preregister(self.card())
 def test_local_family_budget(self):
  t=tree.tree();t['nodes'][0]['historical_local_stop']=True;tree.save(t)
  c=self.card();c.update(local_patch=True,family='tip_distance')
  with self.assertRaises(LabError):tree.preregister(c)
 def test_selection_leak(self):
  with self.assertRaises(LabError):tree.select_boundary([{'episode':1,'native_success':True}],0,.01)
 def test_unknown_not_selected(self):
  pool=[dict(episode=1,split='probe',x=None,reachable=True),dict(episode=2,split='probe',x=-.04,reachable=True),dict(episode=3,split='probe',x=.04,reachable=True)]
  r=tree.select_boundary(pool,0,.01,n_side=1,n_control=0);self.assertEqual([p['episode'] for p in r['selected']],[2,3])
 def test_freeze_immutable(self):
  write(self.sp/'freeze.json',{'locked':True})
  with self.assertRaises(LabError):tree.save(tree.tree())
 def test_scope_budget(self):
  with self.assertRaises(LabError):state.budget_check('solve27','probe',1,100)
 def test_reentry_preserves(self):
  write(self.sp/'study.json',{'created':123,'deadline':456})
  with patch.object(state,'study_path',lambda n:self.sp):self.assertEqual(state.init()['deadline'],456)
if __name__=='__main__':unittest.main()

class PrefixAndBudget(unittest.TestCase):
 def test_candidate_hash_changes(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'policy.py').write_text('x=1');a=tree.candidate_hash(p);(p/'policy.py').write_text('x=2');self.assertNotEqual(a,tree.candidate_hash(p))
 def test_validation_budget_preserves_reserved_development(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);write(p/'study.json',{'deadline':10**12});write(p/'state.json',{'freeze_started':False})
   runs=[{'metadata':{'study':'domain27','split':'probe','allocated_episodes':64,'allocated_steps':6400}}]
   with patch.object(state,'study_path',lambda n:p),patch.object(state,'entities',lambda k:runs):
    with self.assertRaises(LabError):state.budget_check('domain27','probe',1,100)
    self.assertEqual(state.budget_check('domain27','probe',0,0)['nontrain_reserved'],64)
 def test_validation_blocks_development(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);write(p/'study.json',{'deadline':10**12});write(p/'state.json',{'freeze_started':True})
   with patch.object(state,'study_path',lambda n:p),patch.object(state,'entities',lambda k:[]):
    with self.assertRaises(LabError):state.budget_check('domain27','probe',1,100)
 def test_candidate_range_and_horizon_admission(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)
   with patch.object(tree,'SP',p):
    tree.save({'purpose':'fixture','constraints':{},'nodes':[{'id':'H','title':'H','status':'active'}]})
    with self.assertRaises(LabError):tree.admit('domain27','probe',1308,1,'act',None,100)
 def test_worker_lock_nonblocking(self):
  import fcntl
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'lock'
   with p.open('a') as one,p.open('a') as two:
    fcntl.flock(one,fcntl.LOCK_EX|fcntl.LOCK_NB)
    with self.assertRaises(BlockingIOError):fcntl.flock(two,fcntl.LOCK_EX|fcntl.LOCK_NB)
 def test_screening_rejects_future_and_split_leak(self):
  for key in ('reward','success','future_frame','outcome','run_B'):
   with self.assertRaises(LabError):tree.select_boundary([{'episode':1,'x':.1,'reachable':True,key:None}],0,.02)

class ParentConstraints(unittest.TestCase):
 def test_ancestor_rejection(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)
   with patch.object(tree,'SP',p):
    tree.save({'purpose':'fixture','constraints':{},'nodes':[{'id':'P','title':'parent','status':'refuted'},{'id':'H','parent':'P','title':'child','status':'active'}]})
    c=dict(id='one',hypothesis='H',parent_version='p',unique_mechanism='a',fixed=[],split='probe',episodes=[1],candidate=None,prediction='B',reason='r',revoke_if='f',metrics={},budget=1,tree_choice='a',sequential_counterfactual='a')
    with self.assertRaises(LabError):tree.preregister(c)
