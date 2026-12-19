import unittest,importlib.util
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/golf27/B/rep1/reentry_shape_v1/reentry_domain.py';s=importlib.util.spec_from_file_location('tested_reentry',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Reentry(unittest.TestCase):
 def test_reentry_requires_measured_descent_and_separation(self):
  args=dict(palm=[.6,.4,.2],partner=[0,0,.4],box=[.5,0,.1],peak=.25,finished=True,reentries=0)
  self.assertTrue(m.evaluate(**args)['available'])
  for key,value in [('peak',.22),('finished',False),('reentries',2),('box',[.6,.4,.1]),('partner',[.61,.4,.2])]:self.assertFalse(m.evaluate(**dict(args,**{key:value}))['available'])
 def test_unknown_box_does_not_rearm(self):
  r=m.evaluate([.6,.4,.2],[0,0,.4],None,.25,True,0);self.assertEqual(r['domain'],'unknown');self.assertFalse(r['available'])
