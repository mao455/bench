"""Offline check of a stationary sphere model while the robot rotates clear.

This does not turn an old model into a new observation or change a controller.
"""
import sys

import fcl
import h5py
import numpy as np

from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import Geometry, events
from .state import SP


def nearest(geometry, names, values, center):
    poses = geometry.poses(dict(zip(names, map(float, values))))
    sphere = fcl.CollisionObject(fcl.Sphere(.021 + .015), fcl.Transform(np.eye(3), center))
    distances = []
    for name, model in zip(geometry.names, geometry.models):
        pose = poses[name]
        body = fcl.CollisionObject(model, fcl.Transform(pose[:3, :3], pose[:3, 3]))
        contact = fcl.CollisionResult()
        fcl.collide(body, sphere, fcl.CollisionRequest(), contact)
        gap = 0. if contact.is_collision else max(0., float(fcl.distance(body, sphere, fcl.DistanceRequest(), fcl.DistanceResult())))
        distances.append(dict(link=name, gap_to_uncertainty_region_mm=gap * 1000, intersects_uncertainty_region=bool(contact.is_collision)))
    return min(distances, key=lambda r: r['gap_to_uncertainty_region_mm'])


def probe(cid):
    c = read(SP / 'cards' / f'{cid}.json')
    run = LAB / 'runs' / c['run_id']
    ev = events(run, c['episodes'][0])
    exited = next((e for e in ev if e['skill_event'] == 'choice27_capture_exit' and e['reason'] == 'sphere_observation_expired_after_rotation'), None)
    if exited is None:
        print(cid, 'no rotation-expiry event')
        return None
    end = exited['tick']
    command = next(e for e in reversed(ev) if e['skill_event'] == 'choice27_independent_command' and e['tick'] < end)
    center = np.asarray(command['sphere_m'])
    observed = command['tick'] - command['observation_age_ticks']
    snapshot = next((e for e in ev if e['skill_event'] == 'choice27_identity_observation' and e['tick'] == observed), None)
    names = read(run / f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names']
    geometry = Geometry()
    path = next((run / 'recordings').rglob('*.hdf5'))
    rows = []
    with h5py.File(path) as f:
        q = f['robot/qpos'][:]
        targets = f['action/commanded'][:]
        for t in range(observed, end + 1):
            cases = [('measured', q[t]), ('issued', targets[t])]
            if t > observed:
                cases += [('measured_joint_midpoint', (q[t - 1].astype(float) + q[t]) / 2),
                          ('issued_joint_midpoint', (targets[t - 1].astype(float) + targets[t]) / 2)]
            rows.append(dict(tick=t, cases={key: nearest(geometry, names, state, center) for key, state in cases}))
    # Only now inspect independently recorded actual sphere motion.
    sys.path.insert(0, str(PROJECT / 'data/Bench2Dex'))
    from success.state_utils import quat_rotate_vector
    R = np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]])
    T = np.array([.5, -.43, .75])
    native = []
    with h5py.File(path) as f:
        for row in rows:
            C = R.T @ (quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][row['tick']], [-.0065395, -.0304375, .0209435]) - T)
            native.append(C)
            row['offline_native_center_m'] = C.tolist()
            row['offline_model_error_mm'] = float(np.linalg.norm(C - center) * 1000)
    native = np.asarray(native)
    minimum = min(r['gap_to_uncertainty_region_mm'] for row in rows for r in row['cases'].values())
    result = dict(card=cid, observation_tick=observed, rotation_exit_tick=end,
                  original_age_limit_ticks=10, actual_age_ticks=end - observed,
                  model_center_m=center.tolist(), sphere_radius_mm=21., positional_error_band_mm=15.,
                  recorded_observation_history=snapshot, minimum_robot_to_uncertainty_region_mm=minimum,
                  any_model_intersection=any(r['intersects_uncertainty_region'] for row in rows for r in row['cases'].values()),
                  offline_native_motion_max_mm=float(np.linalg.norm(native - native[0], axis=1).max() * 1000),
                  offline_model_error_range_mm=[min(r['offline_model_error_mm'] for r in rows), max(r['offline_model_error_mm'] for r in rows)],
                  rows=rows, source_sha256=sha(path),
                  scope='Diagnostic only. Model and source time come from live legal logs. Entire robot nominal geometry uses measured20Hz encoders and actual issued targets plus joint midpoints; unsampled physical motion and force are not certified.15mm is inherited provisional model error, not a fitted guarantee. Native motion labels are independent offline evidence. Old model is never marked fresh; no controller changed.')
    write(SP / f'{cid}_yaw_static_model_probe.json', result)
    print({k: v for k, v in result.items() if k not in ('rows', 'recorded_observation_history')}, flush=True)
    return result


if __name__ == '__main__':
    probe(sys.argv[1])
