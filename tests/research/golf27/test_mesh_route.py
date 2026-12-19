"""Meaningful route geometry regressions; no task outcome or simulator fixtures."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
import numpy as np
p=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_capture_v1/arm_route.py';s=importlib.util.spec_from_file_location('mesh_route_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

class RouteGeometry(unittest.TestCase):
    def test_measured_entry_is_checked_before_command(self):
        geometry=SimpleNamespace(check=lambda q:dict(intersections=[['a','b']]))
        valid,report=m.segment(geometry,SimpleNamespace(names=['q']),np.array([0.]),np.array([.2]),0.,None)
        self.assertFalse(valid);self.assertEqual(report['fraction'],0.);self.assertEqual(report['reason'],'self_intersection')
    def test_between_endpoints_is_checked(self):
        geometry=SimpleNamespace(check=lambda q:dict(intersections=[['a','b']] if .08<q['q']<.12 else []),poses=lambda q:{},names=[])
        valid,report=m.segment(geometry,SimpleNamespace(names=['q']),np.array([0.]),np.array([.2]),0.,None)
        self.assertFalse(valid);self.assertGreater(report['fraction'],0.);self.assertLess(report['fraction'],1.)

if __name__=='__main__':unittest.main()
