import unittest,tempfile
from pathlib import Path
import numpy as np,h5py,yaml
from b2d.lab.core import PROJECT,LAB
from b2d.lab.solve27.triage27 import triage
from b2d.lab.solve27.runner import execute
class SolveTests(unittest.TestCase):
 def fixture(self,n):
  cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text())
  f=tempfile.NamedTemporaryFile(suffix='.hdf5',dir=LAB/'tmp');R=np.array([[1,0,0],[0,0,-1],[0,1,0]])
  with h5py.File(f.name,'w') as h:
   h['meta/frame_count']=n
   for stage,start in zip(cfg['metrics']['stages'],[12,26,40,54]):
    z=next(c for c in stage['success_condition']['conditions'] if c['type']=='object_in_container_zone')
    cp=np.tile([0,0,0,2**-.5,0,0,2**-.5],(n,1))
    if f"objects/{z['container']}/pose_world" not in h:h[f"objects/{z['container']}/pose_world"]=cp
    op=np.tile([2,0,0,0,0,0,1.],(n,1));center=(np.array(z['zone_lo'])+z['zone_hi'])/2+z['container_center_offset'];op[start:,:3]=R@center-np.array(z['object_center_offset'])
    h[f"objects/{z['object']}/pose_world"]=op;h[f"objects/{z['object']}/lin_vel_world"]=np.zeros((n,3))
  return f
 def test_xyzw_and_ten_samples(self):
  with self.fixture(70) as f:self.assertEqual([x['first_stable_start'] for x in triage(PROJECT/'data/Bench2Dex',f.name)['events']],[12,26,40,54])
 def test_nine_tail_is_unknown(self):
  with self.fixture(63) as f:self.assertIsNone(triage(PROJECT/'data/Bench2Dex',f.name)['events'][-1]['first_stable_start'])
 def test_candidate_does_not_fall_back(self):
  with self.assertRaisesRegex(RuntimeError,'explicit directory'):execute(study='solve27',policy='candidate',dry_run=True)
if __name__=='__main__':unittest.main()
