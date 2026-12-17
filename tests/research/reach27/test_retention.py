import unittest
from b2d.lab.reach27.review import retained_ordered_count
class RetentionTests(unittest.TestCase):
    def test_temporary_entry_is_not_retained_delivery(self):
        events=[dict(first_stable_start=20,last_10_good=True),dict(first_stable_start=100,last_10_good=False),dict(first_stable_start=None,last_10_good=False)]
        self.assertEqual(retained_ordered_count(events),1)
    def test_order_unknown_and_complete(self):
        self.assertEqual(retained_ordered_count([dict(first_stable_start=100,last_10_good=True),dict(first_stable_start=20,last_10_good=True)]),0)
        self.assertEqual(retained_ordered_count([dict(first_stable_start=20,last_10_good=None)]),0)
        self.assertEqual(retained_ordered_count([dict(first_stable_start=t,last_10_good=True) for t in [20,100,200,300]]),4)
