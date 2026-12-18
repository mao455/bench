import unittest
import numpy as np
from b2d.lab.reach27.prefix_engineering import verdict
class PrefixEngineeringTests(unittest.TestCase):
 def setup_data(self):
  layout={'active_joint_names':['ra','rh','la','lh'],'groups':{'right_arm':['ra'],'right_hand':['rh'],'left_arm':['la'],'left_hand':['lh']}}
  a=np.zeros((1190,4));a[100:,0]=.1;g={'frames':[{'intersections':[]} for _ in range(1190)],'withdraw_ticks':{'right':300,'left':None}}
  return layout,a,g
 def test_left_participation_requires_left_withdrawal(self):
  l,a,g=self.setup_data();a[200:,2]=.1;self.assertEqual(verdict(l,a,g)['M'],'unknown');g['withdraw_ticks']['left']=305;self.assertEqual(verdict(l,a,g)['M'],'pass')
 def test_later_hand_participation_does_not_change_prefix(self):
  l,a,g=self.setup_data();a[500:,2]=.1;r=verdict(l,a,g);self.assertEqual(r['M'],'pass');self.assertEqual(r['participating_hands'],['right'])
 def test_later_collision_does_not_rewrite_first_window(self):
  l,a,g=self.setup_data();g['frames'][800]['intersections']=[['a','b']];self.assertEqual(verdict(l,a,g)['M'],'pass');g['frames'][200]['intersections']=[['a','b']];self.assertEqual(verdict(l,a,g)['M'],'fail')
 def test_missing_frames_or_commands_are_unknown(self):
  l,a,g=self.setup_data();self.assertEqual(verdict(l,a[:399],g)['M'],'unknown');g['frames']=g['frames'][:399];self.assertEqual(verdict(l,a,g)['M'],'unknown')
