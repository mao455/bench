import unittest,tempfile,time
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import LabError,write
from b2d.lab.skill27.report import split_events
from b2d.lab.skill27 import state
class AuditScope(unittest.TestCase):
 def test_multi_episode_event_reset(self):
  r=[dict(tick=1,mode='a'),dict(tick=20,mode='b'),dict(tick=1,mode='a'),dict(tick=20,mode='c')]
  self.assertEqual([[x['mode'] for x in g] for g in split_events(r)],[['a','b'],['a','c']])
 def test_same_tick_transition_and_action_stay_together(self):self.assertEqual(len(split_events([dict(tick=1),dict(tick=1),dict(tick=2)])),1)
 def test_failed_runs_still_consume_budget(self):
  with tempfile.TemporaryDirectory() as d:
   sp=Path(d);write(sp/'study.json',dict(deadline=time.time()+1000));write(sp/'state.json',{})
   rr=[dict(state='failed',metadata=dict(study='skill27',split='paired',allocated_episodes=179))]
   with patch.object(state,'SP',sp),patch.object(state,'entities',lambda k:rr):
    with self.assertRaises(LabError):state.budget_check('skill27','paired',2,400)
    self.assertEqual(state.budget_check('skill27','paired',0,0)['remaining_attempts'],1)
 def test_training_exhaustion_does_not_stop_inference(self):
  with tempfile.TemporaryDirectory() as d:
   sp=Path(d);write(sp/'study.json',dict(deadline=time.time()+1000));write(sp/'state.json',{})
   rr=[dict(metadata=dict(study='skill27',split='train',allocated_episodes=1,allocated_steps=60000))]
   with patch.object(state,'SP',sp),patch.object(state,'entities',lambda k:rr):self.assertEqual(state.budget_check('skill27','paired',1,400)['remaining_attempts'],180)
if __name__=='__main__':unittest.main()
