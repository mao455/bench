import tempfile,unittest
from pathlib import Path
import numpy as np
import torch
from b2d.lab.rl import gae,ActorCritic,transformed_logp,PPOPolicy
from b2d.lab.core import LAB,read
from b2d.control import JointLayout,Obs
class RLTests(unittest.TestCase):
 def test_time_limit_bootstrap(self):
  a,r=gae([1],[.5],[2],[False],[True],[True],gamma=.9);self.assertAlmostEqual(float(a[0]),2.3,places=5)
 def test_terminal_no_bootstrap(self):
  a,r=gae([1],[.5],[2],[True],[False],[True]);self.assertAlmostEqual(float(a[0]),.5)
 def test_invalid_boundary_no_cross_episode(self):
  a,r=gae([1,100],[0,0],[0,0],[False,False],[True,True],[True,False]);self.assertEqual(a.tolist(),[1,0])
 def test_transformed_density_and_bounds(self):
  m=ActorCritic(4,2);mu,std,v=m(torch.zeros(4));z=mu+std;lp=transformed_logp(mu,std,z,torch.tensor([.1,.2]));self.assertTrue(torch.isfinite(lp));self.assertTrue((torch.tanh(z).abs()<1).all())
 def test_synthetic_update_checkpoint_restore(self):
  # Explicit fixture only; never counted as actual simulator evidence.
  with tempfile.TemporaryDirectory(dir=LAB/'tmp') as d:
   spec={'active_joint_names':['la','lh','ra','rh'],'groups':{'left_arm':['la'],'left_hand':['lh'],'right_arm':['ra'],'right_hand':['rh']},'lower':[0]*4,'upper':[2]*4,'initial_hold_target':[.1]*4}
   layout=JointLayout.from_dict(spec);p=PPOPolicy(output=Path(d)/'a');p.layout=layout;p.reset()
   from b2d.lab.service import CAMERAS
   rgb={n:np.ones((4,4,3),np.uint8) for n in CAMERAS};q=np.full(4,.1,np.float32)
   for _ in range(35):
    obs=Obs(q.copy(),rgb,'synthetic fixture');p.observe(obs);act=p.act(obs);p.last_target=act[0].copy();q=.8*q+.2*act[0]
   p.finish_rollout('fixture boundary');ck=read(Path(d)/'a/latest.json')['path'];r=PPOPolicy(output=Path(d)/'b',checkpoint=ck);r.layout=layout;r.observe(obs)
   self.assertEqual(p.updates,r.updates);self.assertEqual(p.sample_count,r.sample_count)
   for x,y in zip(p.model.parameters(),r.model.parameters()):torch.testing.assert_close(x,y,rtol=0,atol=0)
if __name__=='__main__':unittest.main()
