import unittest
from types import SimpleNamespace
import numpy as np
from b2d.lab.choice27.tracking_admission import wait_before_takeover

class TrackingAdmissionTests(unittest.TestCase):
 def setup_case(self,err=.247,age=6):
  self.logs=[]
  self.p=SimpleNamespace(t=477,layout=SimpleNamespace(names=['arm'],groups={'right_arm':['arm']}),last_target=np.array([.607]),routes=SimpleNamespace(geometry=None),event=lambda kind,**kw:self.logs.append(kw))
  self.obs=SimpleNamespace(q=np.array([.607+err]));self.pred=dict(eligible=True,condition_inputs={'observation_age_ticks':age});self.clear=lambda *a:(True,[],1)
 def test_conflict_wait_does_not_consume_ownership(self):
  self.setup_case();self.assertTrue(wait_before_takeover(self.p,self.obs,self.pred,self.clear));self.assertEqual(self.p.tracking_wait_deadline,480);self.assertFalse(hasattr(self.p,'supported_gate_seen'))
 def test_tracking_settles_releases_wait(self):
  self.setup_case();wait_before_takeover(self.p,self.obs,self.pred,self.clear);self.p.t+=1;self.obs.q[:]=.62;self.assertFalse(wait_before_takeover(self.p,self.obs,self.pred,self.clear));self.assertIsNone(self.p.tracking_wait_deadline)
 def test_source_expiry_aborts_no_restart(self):
  self.setup_case(age=10);self.assertTrue(wait_before_takeover(self.p,self.obs,self.pred,self.clear));self.p.t+=1;self.assertFalse(wait_before_takeover(self.p,self.obs,self.pred,self.clear));self.assertFalse(wait_before_takeover(self.p,self.obs,self.pred,self.clear))
 def test_path_failure_never_holds(self):
  self.setup_case();self.assertFalse(wait_before_takeover(self.p,self.obs,self.pred,lambda *a:(False,['collision'],1)))
 def test_feasible_normal_admission_untouched(self):
  self.setup_case(err=.003);self.assertFalse(wait_before_takeover(self.p,self.obs,self.pred,self.clear));self.assertFalse(hasattr(self.p,'tracking_wait_used'))
 def test_missing_gate_never_starts(self):
  self.setup_case();self.pred['eligible']=False;self.assertFalse(wait_before_takeover(self.p,self.obs,self.pred,self.clear))
