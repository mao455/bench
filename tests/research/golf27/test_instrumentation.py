import unittest
import numpy as np
from b2d.lab.golf27.service import observe_boundary
from b2d.lab.golf27.joints import measure_window
class Instrumentation(unittest.TestCase):
 def test_exactly_one_original_call_and_no_mutation(self):
  calls=[];saved=[];nom=np.array([.1,.2]);shaped=np.array([.2,.3]);result=nom.copy();report={'changed':True}
  def actual(*args):calls.append(args);return result,report
  wrapped=observe_boundary(actual,lambda p,v:saved.append(v));out,r=wrapped(object(),object(),nom,shaped)
  self.assertIs(out,result);self.assertIs(r,report);self.assertEqual(len(calls),1);np.testing.assert_array_equal(nom,[.1,.2]);np.testing.assert_array_equal(shaped,[.2,.3]);saved[0]['nominal'][0]=9;self.assertEqual(nom[0],.1)
 def test_confirmation_last_physics_step_included(self):
  q=np.array([[0.],[0.],[-.0002],[0.]]);ex=np.maximum(-q,0);r=measure_window(q,q,ex,np.zeros(1),np.ones(1),np.arange(4),0,3)[0]
  self.assertEqual(r['peak_step'],2);self.assertAlmostEqual(r['outside_seconds'],1/60);self.assertEqual(r['spans'][0]['recovery_step'],3)
if __name__=='__main__':unittest.main()

class NewRunJointAudit(unittest.TestCase):
 def test_each_joint_has_its_own_diagnostic_time_and_confirmation_cut(self):
  from b2d.lab.golf27.postprocess import joint_details
  q=np.zeros((12,2));q[5:7,0]=-.001;q[9,0]=-.01;q[8,1]=-.02
  s=dict(q60=q,a60=np.zeros_like(q),ex60=np.maximum(-q,0),physics_steps=np.arange(12),policy_queries=np.arange(12)//3+1)
  r=joint_details(s,dict(lower=[0.,0.],upper=[1.,1.],active_joint_names=['thumb','distal']),3)
  self.assertEqual(r[0]['first_formal']['physics_step'],5);self.assertEqual(r[0]['first_diagnostic']['physics_step'],9);self.assertEqual(r[1]['first_diagnostic']['physics_step'],8)
  self.assertEqual(r[0]['before_confirmation']['peak_excess_rad'],.001);self.assertEqual(r[1]['before_confirmation']['peak_step'],8);self.assertEqual(r[0]['after_confirmation']['peak_step'],9)
