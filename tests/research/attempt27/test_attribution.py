import unittest
from b2d.lab.attempt27.research_loop import intervention_modifications
class AttributionTests(unittest.TestCase):
 def test_fresh_model_correction_is_not_effect_of_new_expiry_rule(self):
  event=dict(skill_event='attempt27_surface_contract',changed=True,nominal_clearance_m=[-.01,.2],final_clearance_m=[.01,.2],static_model_prediction=False)
  self.assertEqual(intervention_modifications([event]),[])
  event['static_model_prediction']=True;self.assertEqual(len(intervention_modifications([event])),1)
 def test_prediction_without_changed_instruction_not_effective(self):
  event=dict(skill_event='attempt27_surface_contract',changed=False,static_model_prediction=True)
  self.assertEqual(intervention_modifications([event]),[])
 def test_original_surface_decision_remains_attributed_to_original_method(self):
  event=dict(skill_event='attempt27_surface_contract',changed=True,nominal_clearance_m=[-.01,.2],final_clearance_m=[.01,.2])
  self.assertEqual(intervention_modifications([event]),[event])
if __name__=='__main__':unittest.main()
