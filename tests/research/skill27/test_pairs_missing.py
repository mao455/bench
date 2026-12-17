import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import write,LAB
from b2d.lab.skill27.pairs import compare
class MissingEvidence(unittest.TestCase):
 def setUp(self):
  self.cache=LAB/'studies/skill27/test_cache';self.cache.mkdir(parents=True,exist_ok=True)
 def rows(self):
  return dict(run='A',episode=3,split='paired',version='A',Q1='pass'),dict(run='B',episode=3,split='paired',version='B',Q1='unknown')
 def test_infrastructure_failure_keeps_unknown_pair(self):
  with tempfile.TemporaryDirectory(dir=self.cache) as d,patch('b2d.lab.skill27.pairs.LAB',Path(d)):
   row=compare(*self.rows());self.assertEqual(row['Q1_result'],'unknown');self.assertIsNone(row['prefix_comparable']);self.assertIn('audit/summary.json',row['missing_evidence']);self.assertEqual(row['run_B'],'B')
 def test_audit_without_recording_is_not_physical_loss(self):
  with tempfile.TemporaryDirectory(dir=self.cache) as d,patch('b2d.lab.skill27.pairs.LAB',Path(d)):
   for name in ['A','B']:
    p=Path(d)/'runs'/name;write(p/'manifest.json',dict(plan=dict(policy_steps=400)));write(p/'audit/summary.json',dict(episodes=[dict(episode=3,layout_fingerprint='same')]))
   row=compare(*self.rows(),20,20);self.assertTrue(row['layout_settings_match']);self.assertEqual(row['Q1_result'],'unknown');self.assertEqual(row['prefix_samples'],0);self.assertEqual(row['missing_evidence'],'original recording absent')
