"""Regression for a new observer bypassing the shared identity range."""
import importlib.util,sys,unittest
from pathlib import Path
import numpy as np
from b2d.lab.core import LAB,PROJECT

class StereoIdentity(unittest.TestCase):
 def test_real_rgb_proposals_filtered_before_ranking(self):
  initial=LAB/'runs/20261217_195515_42e12cfb/audit/observations/1650_1.npz'
  later=LAB/'runs/20261217_200821_dfa62ab1/audit/observations/1650_40.npz'
  if not initial.exists() or not later.exists():self.skipTest('local legal RGB fixture unavailable')
  candidate=PROJECT/'research/work/skill27/B/rep1/stereo_identity_v36';old=list(sys.path)
  try:
   sys.path.insert(0,str(candidate));spec=importlib.util.spec_from_file_location('stereo_contract_fixture',candidate/'stereo_surface.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);model=module.StereoSurface()
   with np.load(initial) as z:first,_=model.detect(z['cam_stereo_left'],z['cam_stereo_right'])
   self.assertIsNotNone(first)
   with np.load(later) as z:
    unconstrained,pool=model.detect(z['cam_stereo_left'],z['cam_stereo_right'])
    guarded,diagnostics=model.detect(z['cam_stereo_left'],z['cam_stereo_right'],previous=first['center'])
   self.assertGreater(len(pool['candidates']),0)
   far=[x for x in pool['candidates'] if np.linalg.norm(np.asarray(x['center'])-first['center'])>.20]
   self.assertGreater(len(far),0,'fixture must include competing distant object')
   self.assertLess(diagnostics['eligible_candidates'],len(diagnostics['candidates']))
   if guarded is not None:self.assertLessEqual(np.linalg.norm(guarded['center']-first['center']),.20)
  finally:sys.path[:]=old

if __name__=='__main__':unittest.main()
