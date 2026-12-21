"""Bounded current visual endpoint fitting with complete remaining-route checks."""
import copy
import time

import numpy as np
import trimesh
from scipy.optimize import least_squares

from mesh_arm_route import drop_clear, phase_ticks, segment, synchronized_closure


def fit_endpoint(p, closed, grasp, center, deadline):
    """Keep the arm fixed and fit only the existing necessary finger joints."""
    original = np.asarray(closed, float)
    fitted = original.copy()
    center = np.asarray(center, float)
    depth = grasp['grasp_quality']['depth_m']
    target_gap = .0002 - grasp.get('support_preload_m', 0.)
    reports = []
    directions = []
    for finger in grasp['fingers']:
        if time.monotonic() >= deadline:
            return None, dict(reason='current_endpoint_timeout')
        link = f'right_finger{finger}_tip_link'
        index = p.routes.geometry.names.index(link)
        mesh = trimesh.Trimesh(*p.routes.geometry.meshes[index], process=False)
        ids = [p.layout.names.index(f'right_finger{finger}_joint{joint}') for joint in range(1, 5)]
        initial = original[ids]

        def surface(values):
            q = fitted.copy()
            q[ids] = values
            pose = p.robot.pose(dict(zip(p.layout.names, q)), link)
            near, distance, face = trimesh.proximity.closest_point(
                mesh, (pose[:3, :3].T @ (center - pose[:3, 3]))[None, :])
            point = pose[:3, :3] @ near[0] + pose[:3, 3]
            direction = (point - center) / np.linalg.norm(point - center)
            normal = pose[:3, :3] @ mesh.face_normals[face[0]]
            return np.array([distance[0] - grasp['radius_m'], point[2] - center[2]]), float(normal @ -direction), direction

        def residual(values):
            observed, _, _ = surface(values)
            return np.r_[observed - [target_gap, -depth], .0002 * (values - initial)]

        fit = least_squares(residual, initial,
            bounds=(np.maximum(p.layout.lower[ids] + .08, initial - .2),
                    np.minimum(p.layout.upper[ids] - .08, initial + .2)),
            max_nfev=35, diff_step=1e-3)
        if not np.isfinite(fit.x).all():
            return None, dict(reason='current_endpoint_nonfinite')
        before, _, _ = surface(initial)
        after, alignment, direction = surface(fit.x)
        reports.append(dict(finger=finger, original_gap_height_m=before.tolist(),
                            fitted_gap_height_m=after.tolist(), normal_alignment=alignment,
                            joint_change_rad=(fit.x - initial).tolist(), nfev=fit.nfev))
        if abs(after[0] - target_gap) > .002 or after[1] >= 0. or alignment < .5:
            return None, dict(reason='current_endpoint_surface_fit_rejected', fingers=reports)
        directions.append(direction[:2] / max(1e-9, np.linalg.norm(direction[:2])))
        fitted[ids] = fit.x
    opposition = max(min(float(a @ b) for j, b in enumerate(directions) if i != j)
                     for i, a in enumerate(directions))
    if opposition >= -.5:
        return None, dict(reason='current_endpoint_opposition_rejected', opposition=opposition, fingers=reports)
    return fitted, dict(fingers=reports, maximum_joint_change_rad=float(np.max(abs(fitted - original))),
                        opposition=opposition, target_gap_m=target_gap, target_depth_m=depth,
                        scope='Current visual center and public nominal surfaces; no force or physical-support certificate')


def check_remaining(p, route, index, opening, deadline):
    """Recheck every changed segment, loaded visibility, carried clearance and drop."""
    from loaded_visibility import BoxViews
    box = np.asarray(p.B, float)
    planning_box = box + [0., 0., route.get('planning_box_height_reserve_m', .01)]
    grasp = route['grasp']
    local = np.asarray(grasp['center_local_m'])
    gravity = np.asarray(route['orientation']).T @ [0., 0., 1.]
    views = BoxViews(p.routes.geometry, p.layout, box)
    previous = np.asarray(opening, float)
    reports = []
    for stage in route['waypoints'][index:]:
        name = stage['name']
        weak_age = longest = 0
        minimum_visible = 5
        minimum_load_gap = float('inf')
        maximum_tilt = 0.
        paths = []
        for node in stage.get('cartesian_nodes') or [stage['q']]:
            if time.monotonic() >= deadline:
                return False, dict(reason='current_endpoint_timeout')
            target = np.asarray(node, float)
            valid, path = segment(p.routes.geometry, p.layout, previous, target, route['table_z_m'], planning_box)
            paths.append(path)
            if not valid:
                return False, dict(reason='current_endpoint_remaining_path_rejected', stage=name, paths=paths)
            if name in ('transport_raise', 'transport'):
                ticks = phase_ticks(previous, target, p.layout, 'transport',
                                    route.get('loaded_phase_arm_step', route.get('transport_arm_step', .04)))
                for fraction in np.linspace(0., 1., ticks + 1):
                    if time.monotonic() >= deadline:
                        return False, dict(reason='current_endpoint_timeout')
                    q = previous + fraction * (target - previous)
                    visible = views(q)[1]
                    minimum_visible = min(minimum_visible, visible)
                    weak_age = weak_age + 1 if visible < 4 else 0
                    longest = max(longest, weak_age)
                    pose = p.robot.pose(dict(zip(p.layout.names, q)))
                    carried = pose[:3, :3] @ local + pose[:3, 3]
                    tilt = float(np.arccos(np.clip((pose[:3, :3].T @ [0., 0., 1.]) @ gravity, -1., 1.)))
                    maximum_tilt = max(maximum_tilt, tilt)
                    radius = grasp['radius_m'] + .003
                    gap = carried[2] - radius - route['table_z_m']
                    if np.all(abs(carried[:2] - box[:2]) <= np.array([.20, .16]) + radius):
                        gap = min(gap, carried[2] - radius - planning_box[2] - .02)
                    minimum_load_gap = min(minimum_load_gap, float(gap))
                    if longest > 5 or tilt > .175 or carried[2] < route['center'][2] + .04 or gap < 0.:
                        return False, dict(reason='current_endpoint_loaded_path_rejected', stage=name,
                                           visible=visible, weak_ticks=longest, tilt_rad=tilt, load_gap_m=float(gap))
            if name == 'release':
                pose = p.robot.pose(dict(zip(p.layout.names, target)))
                center = pose[:3, :3] @ local + pose[:3, 3]
                if np.linalg.norm(center[:2] - box[:2]) >= .07 or center[2] <= box[2] + grasp['radius_m']:
                    return False, dict(reason='current_endpoint_release_outside_box')
                valid, drop = drop_clear(p.routes.geometry, p.layout, target, center, box, grasp['radius_m'])
                if not valid:
                    return False, dict(reason='current_endpoint_drop_rejected', path=drop)
                paths.append(dict(drop=drop))
            previous = target
        reports.append(dict(stage=name, paths=paths, minimum_visible_samples=minimum_visible,
                            longest_weak_ticks=longest, maximum_gravity_tilt_rad=maximum_tilt,
                            minimum_load_gap_m=None if not np.isfinite(minimum_load_gap) else minimum_load_gap))
    if time.monotonic() >= deadline:
        return False, dict(reason='current_endpoint_timeout')
    return True, dict(stages=reports)


def prepare_endpoint_route(p, route, index, opening, center):
    began = time.monotonic()
    deadline = began + 8.
    revised = copy.deepcopy(route)
    grasp = revised['grasp']
    original = np.asarray(revised['waypoints'][index]['q'])
    closed, fit = fit_endpoint(p, original, grasp, center, deadline)
    if closed is None:
        return None, fit
    hand = [p.layout.names.index(name) for name in p.layout.groups['right_hand']]
    palm = p.robot.pose(dict(zip(p.layout.names, closed)))
    grasp['center_local_m'] = (palm[:3, :3].T @ (np.asarray(center) - palm[:3, 3])).tolist()
    grasp['closed_hand'] = {name:float(closed[p.layout.names.index(name)]) for name in grasp['closed_hand']}
    for stage in revised['waypoints'][index:]:
        if stage['name'] not in ('close', 'trial_lift', 'transport_raise', 'transport'):
            continue
        for key in ('q', 'cartesian_nodes'):
            if key not in stage:
                continue
            values = np.asarray(stage[key], float)
            values[..., hand] = closed[hand]
            stage[key] = values.tolist()
    nodes, timing = synchronized_closure(p.robot, p.routes.geometry, p.layout, opening, closed, grasp,
                                         center=center, absolute_gaps=True)
    revised['waypoints'][index]['cartesian_nodes'] = [node.tolist() for node in nodes]
    valid, checks = check_remaining(p, revised, index, opening, deadline)
    if not valid:
        return None, dict(checks, endpoint_fit=fit)
    return revised, dict(endpoint_fit=fit, timing=timing, remaining_checks=checks,
                         original_closed_endpoint_identical=bool(np.array_equal(closed,original)),
                         elapsed_s=time.monotonic() - began,
                         scope='One fit before finger motion; original clocks, convergence and load guards remain required')
