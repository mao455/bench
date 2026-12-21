"""A cached base route cannot bypass fresh observation or route admission."""
import copy
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

root = Path(__file__).resolve().parents[3] / 'research/work/golf27/B/rep1/mesh_cartesian_v2'
sys.path.insert(0, str(root))
import staged_route
from mesh_arm_route import extent_vertices
from scipy.spatial.transform import Rotation


class StagedRoute(unittest.TestCase):
    def setUp(self):
        self.layout = SimpleNamespace(names=['arm', 'finger'],
            groups={'right_arm': ['arm'], 'left_arm': [], 'right_hand': ['finger']})
        self.grasp = dict(radius_m=.021)
        self.route = dict(entry_q=[0., 0.], center=[.4, .3, .021], box=[.7, .3, .1],
            table_z_m=0., estimated_policy_ticks=160, grasp=self.grasp,
            waypoints=[dict(name=name, q=[index*.02, 0.]) for index, name in enumerate(
                ('preshape', 'open_over_target', 'approach', 'close', 'trial_lift',
                 'transport_raise', 'transport', 'release', 'withdraw'))])
        self.pending = dict(route=copy.deepcopy(self.route), report=dict(reason='base'), tick=100)

    def call(self, **changes):
        args = dict(robot=None, geometry=None, layout=self.layout, measured=np.zeros(2),
            center=self.route['center'], box=self.route['box'], grasp=self.grasp,
            remaining_ticks=800, tick=101, pending=self.pending, deadline=time.monotonic()+26.)
        args.update(changes)
        return staged_route.plan_stage(**args)

    def test_base_only_returns_pending_and_reserves_a_policy_tick(self):
        with patch.object(staged_route, '_base_plan', return_value=(self.route, {})) as base, \
                patch.object(staged_route, 'plan_suffix') as suffix:
            route, report, pending = self.call(pending=None)
        self.assertIsNone(route)
        self.assertTrue(report['planning_pending'])
        self.assertEqual(pending['tick'], 101)
        self.assertEqual(base.call_args.args[-2], 799)
        self.assertLessEqual(base.call_args.args[-1], 25.)
        suffix.assert_not_called()

    def test_only_next_tick_can_finish_and_current_changes_reject(self):
        cases = [dict(tick=100), dict(tick=102), dict(center=[.404, .3, .021]),
                 dict(center=[.4, .3, .023]), dict(box=[.706, .3, .1]),
                 dict(measured=[.016, 0.]), dict(box=None), dict(center=[np.nan, 0., 0.])]
        with patch.object(staged_route, 'plan_suffix') as suffix:
            for case in cases:
                with self.subTest(case=case):
                    route, _, pending = self.call(**case)
                    self.assertIsNone(route)
                    self.assertIsNone(pending)
        suffix.assert_not_called()

    def test_confirmed_route_rechecks_measured_entry_target_and_current_box(self):
        q = [.002, .001]
        box = [.701, .3, .1]
        with patch.object(staged_route, 'segment', return_value=(True, {})) as segment, \
                patch.object(staged_route, 'plan_suffix', side_effect=lambda *args: (args[3], {})) as suffix:
            route, _, pending = self.call(measured=q, box=box)
        self.assertIsNone(pending)
        self.assertEqual(segment.call_count, 5)
        np.testing.assert_array_equal(segment.call_args_list[0].args[2], q)
        for call in segment.call_args_list[:3]:
            np.testing.assert_array_equal(call.kwargs['avoid_center'], self.route['center'])
            self.assertAlmostEqual(call.kwargs['avoid_radius'], .026)
            np.testing.assert_allclose(call.args[5], [.701, .3, .11])
        self.assertEqual(route['box'], box)
        self.assertEqual(route['entry_q'], q)
        self.assertEqual(route['staged_planning']['confirmation_tick'], 101)
        self.assertEqual(self.pending['route'], self.route)
        self.assertEqual(suffix.call_args.args[4], 800)

    def test_prefix_failure_budget_or_expired_request_never_calls_suffix(self):
        for changes, valid in (({}, False), (dict(remaining_ticks=10), True),
                               (dict(deadline=time.monotonic()-1.), True)):
            with self.subTest(changes=changes), patch.object(staged_route, 'segment', return_value=(valid, {})), \
                    patch.object(staged_route, 'plan_suffix') as suffix:
                route, _, pending = self.call(**changes)
                self.assertIsNone(route)
                self.assertIsNone(pending)
                suffix.assert_not_called()

    def test_accepted_target_shift_still_requires_five_mm_clearance(self):
        target = np.asarray(self.route['center']) + [.0019, 0., 0.]
        self.grasp['precontact_target_clearance_m'] = staged_route.PLANNING_TARGET_CLEARANCE_M
        for clear in (True, False):
            with self.subTest(clear=clear), \
                    patch.object(staged_route, 'segment', side_effect=[
                        (True, {}), (True, {}),
                        (clear, dict(reason='coarse_target_clearance', link='right_finger3_link4')),
                        (True, {}), (True, {})]) as segment, \
                    patch.object(staged_route, 'plan_suffix', side_effect=lambda *args: (args[3], {})) as suffix:
                route, report, pending = self.call(center=target)
            self.assertIsNone(pending)
            for call in segment.call_args_list[:3]:
                np.testing.assert_array_equal(call.kwargs['avoid_center'], target)
                self.assertAlmostEqual(call.kwargs['avoid_radius'], .026)
            if clear:
                self.assertIsNotNone(route)
                suffix.assert_called_once()
            else:
                self.assertIsNone(route)
                self.assertEqual(report['reason'], 'staged_route_current_prefix_rejected')
                self.assertEqual(report['checks'][-1]['stage'], 'approach')
                suffix.assert_not_called()

    def test_suffix_timeout_or_failure_cannot_release_partial_route(self):
        with patch.object(staged_route, 'segment', return_value=(True, {})), \
                patch.object(staged_route, 'plan_suffix', return_value=(None, {'reason':'timeout'})):
            route, report, pending = self.call()
        self.assertIsNone(route)
        self.assertIsNone(pending)
        self.assertEqual(report['loaded_suffix']['reason'], 'timeout')

    def test_late_base_or_suffix_results_are_discarded(self):
        for stage in ('base', 'suffix'):
            with self.subTest(stage=stage), patch.object(staged_route.time, 'monotonic', return_value=10.) as clock:
                def late(*args):
                    clock.return_value=100.
                    return self.route, {}
                with patch.object(staged_route, '_base_plan', side_effect=late), \
                        patch.object(staged_route, 'segment', return_value=(True, {})), \
                        patch.object(staged_route, 'plan_suffix', side_effect=late):
                    route, _, pending=self.call(pending=None if stage=='base' else self.pending, deadline=50.)
                self.assertIsNone(route)
                self.assertIsNone(pending)

    def test_convex_hull_preserves_rotated_mesh_extrema_and_degenerate_mesh(self):
        rng = np.random.default_rng(31)
        vertices = rng.normal(size=(100, 3))
        flat = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
        geometry = SimpleNamespace(meshes=[(vertices, None), (flat, None)])
        reduced = extent_vertices(geometry, 0)
        self.assertLess(len(reduced), len(vertices))
        for rotation in Rotation.random(15, random_state=rng).as_matrix():
            np.testing.assert_allclose((vertices@rotation).min(0), (reduced@rotation).min(0))
            np.testing.assert_allclose((vertices@rotation).max(0), (reduced@rotation).max(0))
        np.testing.assert_array_equal(extent_vertices(geometry, 1), flat)


if __name__ == '__main__':
    unittest.main()
