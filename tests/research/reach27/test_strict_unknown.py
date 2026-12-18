import unittest
from b2d.lab.reach27.review import predicate
class StrictUnknownTests(unittest.TestCase):
 def test_native_early_end_without_strict_window_is_unknown(self):
  r=predicate(dict(metric='full_strict_count',op='>=',value=1),dict(full_strict_count=0,full_strict_unknown_count=1));self.assertEqual(r['verdict'],'unknown')
 def test_known_passes_can_already_establish_a_bound(self):
  r=predicate(dict(metric='full_strict_count',op='>=',value=4),dict(full_strict_count=4,full_strict_unknown_count=1));self.assertEqual(r['verdict'],'supported')
