"""Nominal visibility and unchanged loaded-phase admission contracts."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import fcl
import numpy as np

root = Path(__file__).resolve().parents[3] / 'research/work/golf27/B/rep1/mesh_cartesian_v2'
sys.path.insert(0, str(root))
from loaded_visibility import BoxViews, phase_cost, route_ticks, split_phases
from mesh_arm_route import finger_clearance


class LoadedVisibility(unittest.TestCase):
    def layout(self):
        return SimpleNamespace(names=['arm', 'finger'], groups={'right_arm': ['arm'], 'left_arm': [], 'right_hand': ['finger']})

    def test_mesh_rays_observe_current_link_pose_with_radial_margin(self):
        box = np.array([.4, .2, .15])
        pose = np.eye(4)
        # The first nominal overhead ray passes through the middle of this
        # sphere; moving the same mesh away restores all views.
        pose[:3, 3] = (np.array([.43, .5, 1.05]) + box) / 2.
        geometry = SimpleNamespace(names=['obstacle'], models=[fcl.Sphere(.01)], poses=lambda named: {'obstacle': pose})
        views = BoxViews(geometry, self.layout(), box)
        self.assertLess(views([0., 0.])[0], 5)
        pose[0, 3] += .014
        self.assertLess(views([0., 0.])[0], 5)
        pose[:3, 3] = [4., 4., 4.]
        self.assertEqual(views([0., 0.]), [5, 5])

    def test_path_partition_keeps_two_original_phase_limits(self):
        layout = self.layout()
        # Each long edge now includes seven ramp ticks and two node ticks.
        # The former 2.10 target costs 93 + 8 in phase two, exceeding 100.
        points = [np.array([value, 0.]) for value in (0., .45, 1., 1.6, 2.09)]
        longer = [*points[:-1], np.array([2.10, 0.])]
        self.assertEqual(phase_cost(longer[2], longer[3:], layout, .015), 93)
        self.assertIsNone(split_phases(longer, layout, .015, lambda q: [5, 5]))
        division = split_phases(points, layout, .015, lambda q: [5, 5])
        self.assertIsNotNone(division)
        before, after, first, second = division
        self.assertLessEqual(first + 8, 100)
        self.assertEqual(second + 8, 100)
        self.assertEqual(first, phase_cost(points[0], before, layout, .015))
        self.assertEqual(second, phase_cost(before[-1], after, layout, .015))
        np.testing.assert_array_equal(after[-1], points[-1])
        self.assertTrue(np.all(np.diff([point[0] for point in [points[0], *before, *after]]) > 0.))
        self.assertIsNone(split_phases(points, layout, .015, lambda q: [5, 0]))
        self.assertIsNone(split_phases([points[0], np.array([3.5, 0.])], layout, .015, lambda q: [5, 5]))

    def test_all_loaded_nodes_count_toward_phase_and_total_time(self):
        route = dict(entry_q=[0., 0.], loaded_phase_arm_step=.015, transport_arm_step=.015,
                     waypoints=[dict(name='transport_raise', q=[1.5, 0.], cartesian_nodes=[[.6, 0.], [1.5, 0.]])])
        self.assertIsNone(route_ticks(route, self.layout()))
        route['waypoints'][0].update(q=[.9, 0.], cartesian_nodes=[[.3, 0.], [.9, 0.]])
        self.assertGreater(route_ticks(route, self.layout()), 60 + 60 + 8)

    def test_opening_checks_link_behind_a_clear_tip(self):
        tip=np.eye(4);tip[0,3]=.10
        fourth=np.eye(4);fourth[0,3]=.026
        geometry=SimpleNamespace(names=['right_finger3_tip_link','right_finger3_link4'],
            models=[fcl.Sphere(.005),fcl.Sphere(.004)],
            poses=lambda named:{'right_finger3_tip_link':tip,'right_finger3_link4':fourth})
        self.assertFalse(finger_clearance(geometry,self.layout(),[0.,0.],np.zeros(3),.0295,3))
        fourth[0,3]=.05
        self.assertTrue(finger_clearance(geometry,self.layout(),[0.,0.],np.zeros(3),.0295,3))
        self.assertFalse(finger_clearance(geometry,self.layout(),[0.,0.],np.zeros(3),.0295,2))


if __name__ == '__main__':
    unittest.main()
