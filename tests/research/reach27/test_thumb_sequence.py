import unittest,importlib.util
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/thumb_sequence_v33/thumb_sequence.py';s=importlib.util.spec_from_file_location('thumb_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class ThumbSequenceTests(unittest.TestCase):
 def test_waits_for_observed_low_approach(self):
  g=m.ThumbSequence();self.assertFalse(g.update(.3,False,False)['delay']);self.assertTrue(g.update(.18,False,False)['delay'])
 def test_already_closed_is_never_opened(self):
  g=m.ThumbSequence();self.assertFalse(g.update(.18,True,False)['delay']);self.assertFalse(g.update(.18,False,False)['delay'])
 def test_after_closure_cannot_reopen(self):
  g=m.ThumbSequence();self.assertTrue(g.update(.18,False,False)['delay']);self.assertFalse(g.update(.18,True,False)['delay']);self.assertFalse(g.update(.18,False,False)['delay'])
 def test_measured_lift_ends_delay_permanently(self):
  g=m.ThumbSequence();g.update(.15,False,False);self.assertFalse(g.update(.171,False,False)['delay']);self.assertFalse(g.update(.15,False,False)['delay'])
 def test_loss_during_delay_prevents_later_reopening(self):
  g=m.ThumbSequence();g.update(.15,False,False);self.assertFalse(g.update(None,False,False)['delay']);self.assertFalse(g.update(.15,False,False)['delay'])
 def test_next_low_cycle_does_not_restart(self):
  g=m.ThumbSequence();g.update(.15,False,False);self.assertFalse(g.update(.3,False,True)['delay']);self.assertFalse(g.update(.15,False,False)['delay'])
