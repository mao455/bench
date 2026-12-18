import copy
import importlib.util
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from b2d.lab.choice27.state import CANDIDATES
from b2d.lab.choice27.warm_capture_boundary import history_gate


class SupportedOwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = CANDIDATES/'supported_capture_v14'
        sys.path.insert(0,str(directory))
        spec = importlib.util.spec_from_file_location('tested_supported_controller',directory/'controller.py')
        cls.module = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.module)
        sys.path.pop(0)

    def fixture(self):
        p = object.__new__(self.module.Policy)
        p.t=411; p.downstream=True; p.bridge_done=True; p.owned=False; p.downstream_stopped=False
        p.supported_capture=None; p.supported_finished=False; p.supported_gate_seen=False; p.supported_sequence=0
        p.last_target=np.zeros(3,dtype=np.float32); p.choice27_raw_ACT_proposal=np.ones(3)
        p.layout=SimpleNamespace(pack=lambda x:x,unpack=lambda x:x)
        p.preshape=SimpleNamespace(started=False,finished=False);p.actor=None
        p.event=lambda *args,**kwargs:None
        return p

    def test_first400_never_calls_gate(self):
        p=self.fixture();p.t=400;expected=np.array([[.1,.2,.3]])
        with (patch.object(self.module,'forecast',side_effect=AssertionError('new gate entered first400')),
              patch.object(self.module.Parent,'act',return_value=expected) as parent):
            np.testing.assert_array_equal(p.act(object()),expected)
            parent.assert_called_once()

    def test_shadow_calls_parent_once_and_never_capture(self):
        p=self.fixture();expected=np.array([[.1,.2,.3]])
        with (patch.object(self.module,'ENABLED',False),patch.object(self.module,'forecast',return_value=dict(eligible=True,reason='fixture')),
             patch.object(self.module,'Capture',side_effect=AssertionError('shadow executed')),
             patch.object(self.module.Parent,'act',return_value=expected) as parent):
            np.testing.assert_array_equal(p.act(object()),expected)
            parent.assert_called_once();self.assertIsNone(p.supported_capture)

    def test_owned_step_blocks_parent_and_clears_old_proposal(self):
        p=self.fixture();p.supported_capture=SimpleNamespace(done=False,step=lambda obs:np.array([.3,.2,.1]))
        with patch.object(self.module.Parent,'act',side_effect=AssertionError('ACT parent entered owned segment')):
            np.testing.assert_allclose(p.act(object()),[[.3,.2,.1]])
        self.assertIsNone(p.choice27_raw_ACT_proposal)

    def test_actual_exit_preserves_target_and_disables_duplicate_shape(self):
        p=self.fixture();p.supported_capture=SimpleNamespace(done=True,step=lambda obs:np.array([.3,.2,.1]))
        with patch.object(self.module.Parent,'act',side_effect=AssertionError('early handoff')):
            np.testing.assert_allclose(p.act(object()),[[.3,.2,.1]])
        self.assertTrue(p.supported_finished and p.preshape.started and p.preshape.finished)

    def test_history_requires_valid_age_support_and_distance(self):
        good=dict(observation_age_ticks=10,folded_midpoint_distance_mm=36.01,support_available=True)
        self.assertTrue(history_gate(good)['eligible_history'])
        for change in [dict(observation_age_ticks=11),dict(observation_age_ticks=-1),dict(support_available=False),dict(folded_midpoint_distance_mm=36.)]:
            self.assertFalse(history_gate(dict(good,**change))['eligible_history'])
        future=copy.deepcopy(good);future.update(future_score=True,future_sphere=[999]*3)
        self.assertEqual(history_gate(good),history_gate(future))


if __name__=='__main__':unittest.main()
