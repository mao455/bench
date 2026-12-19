import importlib.util,unittest
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/golf27/B/rep1/precontact_source_v1/source_domain.py';s=importlib.util.spec_from_file_location('tested_source_domain',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class SourceDomain(unittest.TestCase):
 def choose(self,primary,**kw):
  args=dict(alternatives=[],plane=np.array([0.,0.,0.]),age=0,previous=np.array([.5,.3,.05]),radius=.05,hand_gap=.3,base_R=np.eye(3),base_T=np.zeros(3));args.update(kw);return m.choose(primary,**args)
 def test_repeated_fresh_conflict_is_not_restored_by_repetition(self):
  p=dict(center=np.array([.5,.3,.29]),source='repeat',fill=1.)
  for _ in range(10):
   chosen,report=self.choose(p);self.assertIsNone(chosen);self.assertTrue(report['changed'])
 def test_fresh_supported_alternative_restores_usable_observation(self):
  p=dict(center=np.array([.5,.3,.29]),fill=1.);a=dict(center=np.array([.505,.3,.055]),source='wrist',fill=.8);chosen,r=self.choose(p,alternatives=[a]);self.assertIs(chosen,a);self.assertEqual(r['selected_source'],'wrist')
 def test_possible_contact_or_stale_plane_stays_unknown(self):
  p=dict(center=np.array([.5,.3,.29]),fill=1.)
  for kw in [dict(age=11),dict(hand_gap=.02),dict(previous=None)]:self.assertIs(self.choose(p,**kw)[0],p)
 def test_normal_supported_primary_unchanged(self):
  p=dict(center=np.array([.5,.3,.051]),fill=.9);chosen,r=self.choose(p);self.assertIs(chosen,p);self.assertFalse(r['changed'])
if __name__=='__main__':unittest.main()
