import unittest,tempfile,time
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import write,LabError
from b2d.lab.skill27.q1 import score_arrays
from b2d.lab.skill27 import state,tree
class Contract(unittest.TestCase):
 def test_g360_boundary(self):
  g=[False]*400;g[350:360]=[True]*10
  self.assertTrue(score_arrays(g,None,None,None,[None]*3)['G360'])
  g=[False]*400;g[351:361]=[True]*10
  self.assertFalse(score_arrays(g,None,None,None,[None]*3)['G360'])
 def test_short_is_not_failure(self):self.assertEqual(score_arrays([False]*90,None,None,None,[])['Q1'],'not_evaluated')
 def test_release_unknown(self):self.assertEqual(score_arrays([True]*400,[True]*400,None,None,[None]*3)['Q1'],'unknown')
 def test_retention_fail(self):self.assertEqual(score_arrays([True]*400,[True]*399+[False],[True]*400,[True]*400,[None]*3)['Q1'],'fail')
 def test_order(self):
  g=[False]*20+[True]*380
  self.assertEqual(score_arrays(g,[True]*400,[True]*400,[True]*400,[10,None,None])['Q1'],'fail')
 def test_simultaneous_unknown(self):self.assertEqual(score_arrays([True]*400,[True]*400,[True]*400,[True]*400,[0,None,None])['Q1'],'unknown')
 def test_complete_geometric_pass(self):self.assertEqual(score_arrays([True]*400,[True]*400,[True]*400,[True]*400,[None]*3)['Q1'],'pass')
 def test_no_terminal_without_evidence(self):
  with self.assertRaises(LabError):state.terminal_admission({'first_ball_passed':False})
 def test_branch_pause_does_not_stop_research(self):
  with tempfile.TemporaryDirectory() as d:
   sp=Path(d);write(sp/'study.json',{'deadline':time.time()+1000});write(sp/'state.json',{'paused_nodes':['capture'],'first_ball_passed':False})
   with patch.object(state,'SP',sp),patch.object(state,'entities',lambda k:[]):self.assertGreater(state.budget_check('skill27','paired',1,400)['remaining_attempts'],0)
 def test_reentry_preserves_budget(self):
  with tempfile.TemporaryDirectory() as d:
   sp=Path(d);write(sp/'study.json',{'deadline':123,'created':12})
   with patch.object(state,'SP',sp):self.assertEqual(state.init()['deadline'],123)
 def test_recursive_hash(self):
  with tempfile.TemporaryDirectory(dir='research/work/skill27') as d:
   p=Path(d)/'B/rep1/c';p.mkdir(parents=True);(p/'nested').mkdir();(p/'nested/a.py').write_text('a=1')
   with patch.object(tree,'within',lambda p,*args:Path(p)):
    a=tree.candidate_hash(p);(p/'nested/a.py').write_text('a=2');self.assertNotEqual(a,tree.candidate_hash(p))
if __name__=='__main__':unittest.main()
