import unittest
from b2d.lab.attempt27.preparation import PreparationContinuation
class PreparationTests(unittest.TestCase):
 def test_persistent_remote_no_progress_relinquishes_only_once(self):
  p=PreparationContinuation()
  for t in range(100):r=p.observe(t,True,False,False,[0,0,0],0,[0,0,.2],1190-t)
  self.assertTrue(r['cancel']);self.assertFalse(p.observe(100,True,False,False,[0,0,0],0,[0,0,.2],1090)['cancel'])
 def test_progress_close_or_uncertain_evidence_prevents_release(self):
  for variant in ['progress','near','closed','stale','new_target']:
   p=PreparationContinuation()
   for t in range(100):
    r=p.observe(t,True,variant=='closed',False,[.2 if variant=='new_target' and t>=50 else 0,0,0],11 if variant=='stale' else 0,[0,0,.09 if variant=='near' else .3-.001*t if variant=='progress' else .2],1190-t)
   self.assertFalse(r['cancel'],variant)
 def test_partial_observations_do_not_fake_elapsed_evidence(self):
  p=PreparationContinuation()
  for t in range(0,200,2):r=p.observe(t,True,False,False,[0,0,0],0,[0,0,.2],1190-t)
  self.assertFalse(r['cancel'])
if __name__=='__main__':unittest.main()
