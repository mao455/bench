import unittest
from b2d.lab.skill27.assessment import verdict
class Assessment(unittest.TestCase):
 def test_eight_each(self):self.assertTrue(verdict([['pass']*8+['fail']*2]*2)['passed'])
 def test_nine_and_seven_fail(self):self.assertFalse(verdict([['pass']*9+['fail'],['pass']*7+['fail']*3])['passed'])
 def test_unknown_is_not_pass(self):self.assertTrue(verdict([['unknown']*3])['failed'])
 def test_short_batch_not_admission(self):self.assertFalse(verdict([['pass']*8,['pass']*8])['passed'])
 def test_failed_assessment_does_not_create_global_freeze(self):self.assertNotIn('freeze',verdict([['fail']*3]))
if __name__=='__main__':unittest.main()
