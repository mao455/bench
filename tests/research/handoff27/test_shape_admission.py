import unittest,numpy as np
from types import SimpleNamespace
from b2d.lab.handoff27.shape_admission import choose
class ShapeAdmission(unittest.TestCase):
 def setUp(self):
  self.names=[f'right_finger{k}_joint{j}' for k in range(2,6) for j in [3,4]]+['arm'];self.layout=SimpleNamespace(names=self.names,groups={'left_arm':[],'right_arm':['arm']},lower=np.full(9,-1.),upper=np.full(9,1.));self.q=np.zeros(9)
 def test_unreached_is_identical(self):
  shaped=np.full(9,.02);out,r=choose(self.layout,None,self.q,self.q,self.q,shaped,False);np.testing.assert_array_equal(out,shaped);self.assertFalse(r['changed'])
 def test_only_optional_distal_can_change(self):
  shaped=self.q.copy();shaped[0]=.06;out,r=choose(self.layout,None,self.q,self.q,self.q,shaped);self.assertTrue(r['changed']);self.assertTrue(r['requires_path_check']);np.testing.assert_array_equal(out,self.q)
 def test_unexpected_arm_change_is_rejected(self):
  shaped=self.q.copy();shaped[-1]=.02;out,r=choose(self.layout,None,self.q,self.q,self.q,shaped);self.assertFalse(r['changed'])
 def test_inherited_slew_and_bounds_remain(self):
  nominal=self.q.copy();nominal[0]=.2;shaped=self.q.copy();out,r=choose(self.layout,None,self.q,self.q,nominal,shaped);self.assertFalse(r['changed'])
if __name__=='__main__':unittest.main()

class FinalPathProtection(unittest.TestCase):
 def test_rejected_alternative_retains_parent(self):
  from unittest.mock import patch
  from b2d.lab.handoff27.shape_admission import boundary
  names=[f'right_finger{k}_joint{j}' for k in range(2,6) for j in [3,4]];layout=SimpleNamespace(names=names,groups={'left_arm':[],'right_arm':[]},lower=np.full(8,-1.),upper=np.full(8,1.));q=np.zeros(8);shaped=q.copy();shaped[0]=.06;p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=object()),last_target=q);seen=[]
  def checked(g,n,measured,candidate):seen.append(candidate.copy());return False,['collision'],3
  with patch.dict('sys.modules',{'tracking_guard':SimpleNamespace(checked=checked)}):
   out,report=boundary(p,SimpleNamespace(q=q),q,shaped)
  self.assertEqual(len(seen),1);np.testing.assert_array_equal(seen[0],q);np.testing.assert_array_equal(out,shaped);self.assertFalse(report['changed'])
 def test_final_path_check_is_not_skipped_on_admission(self):
  from unittest.mock import patch
  from b2d.lab.handoff27.shape_admission import boundary
  names=[f'right_finger{k}_joint{j}' for k in range(2,6) for j in [3,4]];layout=SimpleNamespace(names=names,groups={'left_arm':[],'right_arm':[]},lower=np.full(8,-1.),upper=np.full(8,1.));q=np.zeros(8);shaped=q.copy();shaped[0]=.06;p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=object()),last_target=q)
  with patch.dict('sys.modules',{'tracking_guard':SimpleNamespace(checked=lambda *a:(True,[],3))}):out,report=boundary(p,SimpleNamespace(q=q),q,shaped)
  self.assertTrue(report['changed']);self.assertTrue(report['path_valid']);np.testing.assert_array_equal(out,q)
