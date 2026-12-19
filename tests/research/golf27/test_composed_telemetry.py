import importlib.util,sys,unittest
from types import ModuleType,SimpleNamespace
from unittest.mock import patch
import numpy as np
from b2d.lab.core import PROJECT
class ComposedTelemetry(unittest.TestCase):
 def test_inherited_first_cycle_is_not_counted_and_output_is_identical(self):
  logs=[];names=[f'right_finger{k}_joint{j}' for k in range(2,6) for j in (3,4)]+['thumb','arm']
  class Parent:
   def act(self,obs):
    self.calls+=1;self._reentry_capture=dict(cycle=self.cycle,nominal=np.ones(10)*.2);return np.zeros((1,10),np.float32)
   def event(self,event,**kw):logs.append((event,kw))
  mock=ModuleType('thumb_controller');mock.Policy=Parent
  with patch.dict(sys.modules,{'thumb_controller':mock}):
   path=PROJECT/'research/work/golf27/B/rep1/thumb_reentry_v1/controller.py';s=importlib.util.spec_from_file_location('tested_composed_controller',path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);p=m.Policy();p.layout=SimpleNamespace(names=names);p.preshape=SimpleNamespace(finished=False);p.calls=0;p.cycle=0
   np.testing.assert_array_equal(p.act(None),np.zeros((1,10)));self.assertEqual(logs[-1][1]['domain'],'unavailable')
   p.cycle=1;np.testing.assert_array_equal(p.act(None),np.zeros((1,10)));self.assertEqual(logs[-1][1]['domain'],'available');self.assertEqual(logs[-1][1]['parent_command'][8:],[0.,0.]);self.assertEqual(p.calls,2)
   p.preshape.finished=True;p.act(None);self.assertEqual(logs[-1][1]['domain'],'unavailable')
if __name__=='__main__':unittest.main()
