import unittest,numpy as np
from b2d.lab.handoff27.audit import classify_joint_delivery,stable_starts,joint_event
from b2d.lab.handoff27.geometry_screen import geometry
class Alignment(unittest.TestCase):
 def test_confirmation_is_preaction(self):
  self.assertEqual(classify_joint_delivery(29,10),'before_or_at_confirmation');self.assertEqual(classify_joint_delivery(30,10),'after_confirmation')
 def test_censored_confirmation_is_unknown(self):self.assertEqual(classify_joint_delivery(None,10,False),'unknown')
 def test_ten_point_window_includes_last_sample(self):
  self.assertEqual(stable_starts([False]+[True]*10),[1]);self.assertEqual(stable_starts([True]*9),[])
 def test_actual_issued_command_at_first_physics_step(self):
  q=np.array([[0.],[1.1],[0.]]);a=np.array([[.1],[.2],[.3]]);ex=np.maximum(q-1,0);e=joint_event(ex,q,a,np.arange(3),np.ones(3),['joint'],np.array([-1]),np.array([1]),1e-4,'first');self.assertEqual(e['physics_step'],1);self.assertEqual(e['issued_rad'],.2);self.assertEqual(e['recovered_at_step'],2)
 def test_center_translation_changes_geometry_not_threshold(self):
  T=np.eye(4);hand=dict(palm=np.array([0.,0.,0.]),links=[(T,np.array([[-.01,-.01,-.01],[.01,.01,.01]]))],points=np.array([[0.,0.,0.]]));g1=geometry([hand,hand],np.array([.1,0,0]),0)[0];g2=geometry([hand,hand],np.array([.115,0,0]),0)[0];self.assertAlmostEqual(float(g2[0]-g1[0]),.015)
if __name__=='__main__':unittest.main()

class OrderedExposure(unittest.TestCase):
 def test_cannot_skip_missing_second_delivery(self):
  from b2d.lab.handoff27.audit import ordered_exposure
  v=ordered_exposure([10,None,30,40],50,np.zeros((150,1)),None,True,True,True)
  self.assertEqual(v[2]['status'],'predecessor_not_delivered');self.assertEqual(v[3]['status'],'predecessor_not_delivered')
