import tempfile,unittest
from pathlib import Path
import numpy as np
from b2d.lab.core import LAB,LabError,write
from b2d.lab.data import anchor_inventory,prediction_table,cache_key
from b2d.lab.stress import Stress
from b2d.lab.service import CAMERAS
class Integrity(unittest.TestCase):
 def test_duplicate_anchor(self):
  with tempfile.TemporaryDirectory(dir=LAB/'tmp') as d:
   a=Path(d)/'a';b=Path(d)/'b';a.write_bytes(b'anchor');b.write_bytes(b'anchor')
   with self.assertRaises(LabError):anchor_inventory([a,b])
 def test_future_prediction_and_duplicate_rejected(self):
  p=[{'sample_key':'x','time':2,'prediction':'pass'}];o=[{'sample_key':'x','time':1,'native_success':True}]
  with self.assertRaises(LabError):prediction_table(p,o)
  with self.assertRaises(LabError):prediction_table(p+p,o)
  p[0]['time']=0;self.assertEqual(prediction_table(p,o)['pass_success'],1)
 def test_cache_all_dependencies(self):
  a=cache_key(*range(6));b=cache_key(*range(1,7));self.assertNotEqual(a,b)
 def test_stress_one_factor_and_delay(self):
  with self.assertRaises(ValueError):Stress({'image_delay':1,'joint_bias_rad':.002})
  def packet(v):return {'joint_action':{'qpos':np.zeros(2,np.float32)},'observation':{k:{'rgb':np.full((480,640,3),v,np.uint8)} for k in CAMERAS}}
  s=Stress({'image_delay':2});vals=[int(s.apply(packet(i))['observation']['cam_overhead']['rgb'][0,0,0]) for i in range(4)];self.assertEqual(vals,[0,0,0,1])
 def test_revolute_bias_fixed_prismatic_unchanged(self):
  p={'joint_action':{'qpos':np.zeros(2,np.float32)},'observation':{k:{'rgb':np.ones((480,640,3),np.uint8)} for k in CAMERAS}}
  s=Stress({'joint_bias_rad':.005,'rng_seed':4});a=s.apply(p,['rad','m']);b=s.apply(p,['rad','m']);np.testing.assert_array_equal(a['joint_action']['qpos'],b['joint_action']['qpos']);self.assertEqual(a['joint_action']['qpos'][1],0)

class ImportIsolation(unittest.TestCase):
 def test_candidate_policy_filename_does_not_shadow_upstream_package(self):
  import sys,subprocess
  with tempfile.TemporaryDirectory(dir=LAB/'tmp') as d:
   root=Path(d);up=root/'upstream';candidate=root/'candidate';(up/'policy').mkdir(parents=True);candidate.mkdir();(up/'policy/__init__.py').write_text('SOURCE="official"');(candidate/'policy.py').write_text('SOURCE="candidate"')
   code='import sys;sys.path.insert(0,'+repr(str(up))+');sys.path.append('+repr(str(candidate))+');import policy;assert policy.SOURCE=="official"'
   subprocess.run([sys.executable,'-c',code],check=True)

class GlobalPartition(unittest.TestCase):
 def test_other_study_cannot_reuse_unpaired_sample(self):
  from unittest.mock import patch
  from b2d.lab import core
  with tempfile.TemporaryDirectory(dir=LAB/'tmp') as d,patch.object(core,'LAB',Path(d)):
   core.reserve('one','27','preflight',[1001],'B','v1','r1')
   with self.assertRaises(LabError):core.reserve('two','27','preflight',[1001],'B','v1','r2')
   core.reserve('one','27','preflight',[1001],'H','v1','paired')
