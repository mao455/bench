import unittest
from unittest.mock import patch
from b2d.lab.handoff27.state import require_simulation_budget
class Budget(unittest.TestCase):
 def test_no_inherited_window_or_simulation(self):
  with patch('b2d.lab.handoff27.state.budget',return_value={'simulation_authorized':False}):
   with self.assertRaises(PermissionError):require_simulation_budget()
if __name__=='__main__':unittest.main()
