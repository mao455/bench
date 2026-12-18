import json,sys,unittest
import numpy as np
from b2d.lab.choice27.cavity_boundary import forecast
from b2d.lab.choice27.state import CANDIDATES
class Robot:
 def __init__(self,rotation=None,offset=None):self.R=np.eye(3) if rotation is None else rotation;self.offset=np.zeros(3) if offset is None else offset
 def pose(self,q,link):
  side=-1 if 'finger1_' in link else 1;T=np.eye(4);T[:3,3]=self.R@np.array([side*(.03-.01*q['closure']),.02*q['closure'],0.])+self.offset;return T
class CaptureTests(unittest.TestCase):
 def test_transverse_forecast_invariant_under_world_transform(self):
  a=forecast(Robot(),['closure'],[0.],{'closure':1.},[0,0,0]);b=forecast(Robot(np.array([[0.,-1,0],[1,0,0],[0,0,1]]),np.array([.5,.3,.1])),['closure'],[0.],{'closure':1.},[.5,.3,.1])
  self.assertAlmostEqual(a['value_mm'],20.);self.assertAlmostEqual(a['value_mm'],b['value_mm']);self.assertEqual(a['zone'],'C_favored');json.dumps(a)
 def test_numerical_bool_exit_reaches_handoff_event(self):
  sys.path.insert(0,str(CANDIDATES/'continuous_reference_v3'))
  from geometric_capture import Capture
  class Policy:
   t=592;act_queries=0
   def event(self,name,**kw):self.output=json.dumps(dict(name=name,**kw))
  for held in [np.bool_(False),np.bool_(True)]:
   c=object.__new__(Capture);c.p=Policy();c.held=held;c.original_actor_calls=0;c.finish('bounded_trial_complete');self.assertEqual(json.loads(c.p.output)['observed_held'],bool(held));self.assertTrue(c.done)
if __name__=='__main__':unittest.main()
