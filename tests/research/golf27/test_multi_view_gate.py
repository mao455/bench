import importlib.util
from pathlib import Path
import unittest
p=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_cartesian_v2/multi_view_gate.py';s=importlib.util.spec_from_file_location('multi_view_gate_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class CurrentViews(unittest.TestCase):
    def test_consistent_geometry_does_not_erase_staleness(self):
        d={'center':[.7,.4,0.]};v,r=m.select([d],[d],20,20,19);self.assertIsNone(v);self.assertEqual(r['reason'],'mismatched_input_versions')
    def test_conflicting_fresh_views_abstain(self):
        v,_=m.select([{'center':[.7,.4,0.]}],[{'center':[.8,.4,0.]}],20,20,20);self.assertIsNone(v)
    def test_two_consistent_identities_are_still_ambiguous(self):
        candidates=[{'center':[.7,.4,0.]},{'center':[.8,.4,0.]}];v,_=m.select(candidates,candidates,20,20,20);self.assertIsNone(v)
    def test_single_current_agreement_keeps_stereo_coordinates(self):
        a={'center':[.7,.4,0.]};b={'center':[.706,.4,0.]};v,r=m.select([a],[b],20,20,20);self.assertEqual(v['center'],a['center']);self.assertTrue(r['shared_support_calibration'])
    def test_fusion_preserves_current_identity_gate(self):
        stereo={'center':[.7,.4,.02]};wrist={'center':[.716,.4,.02]}
        fused,report=m.select([stereo],[wrist],20,20,20,fuse=True)
        self.assertAlmostEqual(fused['center'][0],.708)
        self.assertEqual(fused['stereo_center'],stereo['center'])
        self.assertEqual(fused['wrist_center'],wrist['center'])
        self.assertTrue(report['shared_support_calibration'])
        stale,_=m.select([stereo],[wrist],20,19,20,fuse=True)
        self.assertIsNone(stale)
        conflicting,_=m.select([stereo],[{'center':[.73,.4,.02]}],20,20,20,fuse=True)
        self.assertIsNone(conflicting)
if __name__=='__main__':unittest.main()
