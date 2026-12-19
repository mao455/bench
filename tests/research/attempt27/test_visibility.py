import unittest
import numpy as np
from b2d.lab.attempt27.robot_visibility import overhead_mask,filter_candidates
from b2d.lab.attempt27.research_loop import intervention_modifications
class Geometry:
 names=['test_link']
 meshes=[(np.array([[x,y,0.] for x in [-.004,.004] for y in [-.004,.004]]),np.array([[0,1,2],[1,2,3]]))]
 def poses(self,q):return {'test_link':np.eye(4)}
class VisibilityTest(unittest.TestCase):
 def test_focal_is_explicit_and_controls_projection(self):
  g=Geometry();a=overhead_mask(g,[],[],focal=300,dilation=0);b=overhead_mask(g,[],[],focal=150,dilation=0)
  self.assertTrue(a[363,463]);self.assertFalse(b[363,463]);self.assertTrue(b[301,391])
 def test_unoccluded_target_retained(self):
  c=dict(pixel=[30.,30.,10.],center=[0.,0.,0.]);kept,r=filter_candidates([c],np.zeros((60,60),bool));self.assertEqual(kept,[c]);self.assertTrue(r[0]['allowed'])
 def test_fully_occluded_target_rejected(self):
  c=dict(pixel=[30.,30.,10.],center=[0.,0.,0.]);kept,r=filter_candidates([c],np.ones((60,60),bool));self.assertFalse(kept);self.assertFalse(r[0]['allowed'])
 def test_inherited_surface_not_phase_benefit(self):
  reports=[dict(skill_event='attempt27_surface_contract',changed=True,nominal_clearance_m=[0],final_clearance_m=[1]),dict(skill_event='attempt27_phase_contract',arrived=False,changed=False)];self.assertEqual(intervention_modifications(reports),[])
 def test_only_actual_phase_change_counted(self):
  phase=dict(skill_event='attempt27_phase_contract',arrived=True,changed=True);self.assertEqual(intervention_modifications([phase]),[phase])
if __name__=='__main__':unittest.main()
