import unittest,numpy as np
from b2d.lab.attempt27.golf_admission import admit
class AdmissionTest(unittest.TestCase):
 def setUp(self):self.o=dict(center=np.array([.1,.2,.3]),source='current_RGB',age_ticks=2)
 def test_prefix_returns_original_object(self):
  d,r=admit(399,self.o);self.assertIs(d,self.o);self.assertFalse(r['observation_removed'])
 def test_optional_correction_removed_without_safety_claim(self):
  d,r=admit(400,self.o);self.assertIsNone(d);self.assertTrue(r['observation_removed']);self.assertNotIn('changed',r);self.assertEqual(self.o['source'],'current_RGB')
 def test_missing_observation_is_not_a_trigger(self):
  d,r=admit(500,None);self.assertIsNone(d);self.assertFalse(r['observation_removed'])
if __name__=='__main__':unittest.main()
