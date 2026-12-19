import json,tempfile,unittest
from pathlib import Path
import numpy as np
from b2d.control import JointLayout
from b2d.policies.custom import Policy
from b2d.lab.golf27.service import GolfSession
from b2d.lab.golf27.joints import measure_window
class Instrumentation(unittest.TestCase):
 def test_one_policy_call_logs_final_issue_without_inventing_takeover(self):
  calls=[];command=np.array([.1,.2,.3,.4],np.float32);q=np.zeros(4,np.float32)
  class Independent(Policy):
   def act(self,obs):
    calls.append(obs.q.copy());self.control_report=dict(owner='independent_first_ball',guard_modified_indices=[1])
    return command[None,:].copy()
  names=('la','lh','ra','rh');groups=dict(zip(('left_arm','left_hand','right_arm','right_hand'),((n,) for n in names)))
  policy=Independent(JointLayout(names,groups,-np.ones(4),np.ones(4),q.copy()))
  with tempfile.TemporaryDirectory() as tmp:
   session=GolfSession(policy,run=tmp,strict=False);session.dispatch({'command':'reset'})
   result=session.dispatch(dict(command='get_action_chunk',observation=dict(joint_action={'qpos':q},observation={})))
   rows=[json.loads(s) for s in (Path(tmp)/'audit/golf27_layers.jsonl').read_text().splitlines()]
  self.assertEqual(len(calls),1);self.assertEqual(len(rows),1);self.assertFalse(rows[0]['arrived'])
  np.testing.assert_array_equal(q,np.zeros(4));np.testing.assert_array_equal(result[0],command)
  np.testing.assert_array_equal(rows[0]['issued'],command);self.assertEqual(rows[0]['controller']['guard_modified_indices'],[1])
 def test_confirmation_last_physics_step_included(self):
  q=np.array([[0.],[0.],[-.0002],[0.]]);ex=np.maximum(-q,0);r=measure_window(q,q,ex,np.zeros(1),np.ones(1),np.arange(4),0,3)[0]
  self.assertEqual(r['peak_step'],2);self.assertAlmostEqual(r['outside_seconds'],1/60);self.assertEqual(r['spans'][0]['recovery_step'],3)
if __name__=='__main__':unittest.main()

class NewRunJointAudit(unittest.TestCase):
 def test_each_joint_has_its_own_diagnostic_time_and_confirmation_cut(self):
  from b2d.lab.golf27.postprocess import joint_details
  q=np.zeros((12,2));q[5:7,0]=-.001;q[9,0]=-.01;q[8,1]=-.02
  s=dict(q60=q,a60=np.zeros_like(q),ex60=np.maximum(-q,0),physics_steps=np.arange(12),policy_queries=np.arange(12)//3+1)
  r=joint_details(s,dict(lower=[0.,0.],upper=[1.,1.],active_joint_names=['thumb','distal']),3)
  self.assertEqual(r[0]['first_formal']['physics_step'],5);self.assertEqual(r[0]['first_diagnostic']['physics_step'],9);self.assertEqual(r[1]['first_diagnostic']['physics_step'],8)
  self.assertEqual(r[0]['before_confirmation']['peak_excess_rad'],.001);self.assertEqual(r[1]['before_confirmation']['peak_step'],8);self.assertEqual(r[0]['after_confirmation']['peak_step'],9)
