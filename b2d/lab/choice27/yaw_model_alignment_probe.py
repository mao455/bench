"""Production IK counterfactual at a recorded rotation-expiry fork, no physics."""
import sys
import h5py
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from b2d.control import JointLayout
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import Geometry, events
from .state import SP, CANDIDATES
from .yaw_static_model_probe import nearest


def probe(cid):
    c = read(SP / 'cards' / f'{cid}.json')
    run = LAB / 'runs' / c['run_id']
    ev = events(run, c['episodes'][0])
    exit_event = next(e for e in ev if e['skill_event'] == 'choice27_capture_exit' and e['reason'] == 'sphere_observation_expired_after_rotation')
    t = exit_event['tick']
    old = next(e for e in reversed(ev) if e['skill_event'] == 'choice27_independent_command' and e['tick'] < t)
    center = np.asarray(old['sphere_m'])
    yaw = next(e for e in ev if e['skill_event'] == 'choice27_away_prediction' and e['selected'] is not None)
    orientation = np.asarray(yaw['selected']['R'])
    sys.path.insert(0, str(CANDIDATES / c['option']))
    from robot import Robot
    from routes import Routes
    from tracking_guard import checked
    sys.path.pop(0)
    urdf = PROJECT / 'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf'
    robot = Robot(urdf)
    routes = Routes(robot, urdf)
    g = Geometry()
    layout = JointLayout.from_dict(read(run / f'audit/layout_episode_{c["episodes"][0]:06d}.json'))
    names = layout.names
    arm = layout.groups['right_arm']
    ai = [names.index(n) for n in arm]
    path = next((run / 'recordings').rglob('*.hdf5'))
    with h5py.File(path) as f:
        q = f['robot/qpos'][t].astype(float)
        previous = f['action/commanded'][t - 1].astype(float)
        original = f['action/commanded'][t].astype(float)
    state = dict(zip(names, map(float, q)))
    poses = g.poses(state)
    P = robot.pose(state)
    middle = (poses['right_finger1_tip_link'][:3, 3] + poses['right_finger2_tip_link'][:3, 3]) / 2
    local = P[:3, :3].T @ (middle - P[:3, 3])
    goal = center - orientation @ local + [0, 0, .07]
    issued = robot.pose(dict(zip(names, map(float, previous))))
    delta = goal - issued[:3, 3]
    reference = issued[:3, 3] + delta * min(1., .005 / max(np.linalg.norm(delta), 1e-9))
    lo = np.maximum(layout.lower[ai] + 1e-5, previous[ai] - .04)
    hi = np.minimum(layout.upper[ai] - 1e-5, previous[ai] + .04)
    def residual(x):
        d = dict(zip(names, map(float, previous)))
        d.update(zip(arm, x))
        T = robot.pose(d)
        return np.r_[T[:3, 3] - reference, .12 * Rotation.from_matrix(orientation.T @ T[:3, :3]).as_rotvec(), .002 * (x - previous[ai])]
    fit = least_squares(residual, np.maximum(lo + 1e-7, np.minimum(hi - 1e-7, previous[ai])), bounds=(lo, hi), max_nfev=20)
    first = previous.copy()
    first[ai] = fit.x
    valid, bad, samples = checked(routes.geometry, names, q, first)
    endpoint = routes.solve(state, arm, previous[ai], goal, orientation, layout.lower[ai] + 1e-5, layout.upper[ai] - 1e-5)
    route = None
    if endpoint is not None:
        target = previous.copy()
        target[ai] = endpoint
        clear, pairs, count = checked(routes.geometry, names, q, target)
        steps = max(1, int(np.ceil(np.max(abs(target - q)) / .02)))
        gaps = [nearest(g, names, q + (target - q) * i / steps, center) for i in range(steps + 1)]
        route = dict(target=target.tolist(), original_M_path_valid=bool(clear), blocking_pairs=pairs,
                     uncertainty_region_min_gap_mm=min(r['gap_to_uncertainty_region_mm'] for r in gaps),
                     uncertainty_region_intersection=any(r['intersects_uncertainty_region'] for r in gaps),
                     estimated_align_ticks=max(int(np.ceil(np.max(abs(target[ai] - q[ai])) / .04)), int(np.ceil(np.linalg.norm(goal - P[:3, 3]) / .005))),
                     path_samples=count, uncertainty_joint_samples=len(gaps))
    result = dict(card=cid, tick=t, model_center_m=center.tolist(), model_observed_tick=old['tick'] - old['observation_age_ticks'],
                  goal_m=goal.tolist(), first_counterfactual_target=first.tolist(),
                  original_command_step_rad=float(np.max(abs(original - previous))),
                  counterfactual_command_difference_rad=float(np.max(abs(first - original))),
                  counterfactual_tracking_rad=float(np.max(abs(first[ai] - q[ai]))),
                  first_path_valid=bool(valid), first_blocking_pairs=bad,
                  first_target_uncertainty_clearance=nearest(g, names, first, center),
                  complete_nominal_align_route=route, source_sha256=sha(path),
                  scope='Only current measured q, actual previous target, logged existing supported model and originally selected yaw used. Production .005m Cartesian reference/.04rad bounds/.12 orientation/.002 regularizer/.08 tracking and originalM checks retained. No score/native object data read. This is an unloaded-reposition counterfactual, not fresh observation, grasp certification or child physics.')
    write(SP / f'{cid}_yaw_model_alignment_probe.json', result)
    print({k: v for k, v in result.items() if k not in ('first_counterfactual_target', 'complete_nominal_align_route')}, flush=True)
    print('route', None if route is None else {k: v for k, v in route.items() if k != 'target'}, flush=True)
    return result


if __name__ == '__main__':
    probe(sys.argv[1])
