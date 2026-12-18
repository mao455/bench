"""Offline first-ball observation-source and issued-motion audit.

Detector reconstruction sees only recorded RGB, q and the preceding legal belief.
Native centers are added afterward for evaluation and never select proposals.
"""
import io
import sys
from types import SimpleNamespace

import h5py
import numpy as np
from PIL import Image

from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import events
from .state import SP, CANDIDATES


def audit(cid, stop=400, lossless_top=False):
    c = read(SP / 'cards' / f'{cid}.json')
    run = LAB / 'runs' / c['run_id']
    ev = events(run, c['episodes'][0])
    ds = {e['tick']: e for e in ev if e['skill_event'] == 'decision'}
    sol = {e['tick']: e for e in ev if e['skill_event'] == 'solver_diagnostics'}
    scales = {e['tick']: e for e in ev if e['skill_event'] == 'physical_scale_prior'}
    rejected = {e['tick']: e for e in ev if e['skill_event'] == 'identity_innovation_rejected'}
    sys.path.insert(0, str(CANDIDATES / c['option']))
    from robot import Robot
    from vision import orange, wrist_ball, multiview, base
    robot = Robot(PROJECT / 'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
    calibration = read(CANDIDATES / c['option'] / 'calibration.json')
    names = read(run / f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names']
    radius = float(read(CANDIDATES / c['option'] / 'prior.json')['physical_radius_prior_m'])
    path = next((run / 'recordings').rglob('*.hdf5'))
    rows = []
    with h5py.File(path) as f:
        for t in range(2, min(stop, len(f['robot/qpos']))):
            e = ds.get(t)
            if e is None or e.get('mode') not in ('observe', 'approach', 'descend', 'retry_open'):
                continue
            previous = ds.get(t - 1, {}).get('center')
            previous = None if previous is None else np.array(previous)
            rgb = {cam: np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][t], np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']}
            raw_top = list((run / 'audit').glob(f'choice27_identity_rgb_*/{t:06d}.png')) if lossless_top else []
            if raw_top:
                rgb['cam_overhead'] = np.array(Image.open(raw_top[0]).convert('RGB'))
            q = dict(zip(names, map(float, f['robot/qpos'][t])))
            obs = SimpleNamespace(rgb=rgb)
            proposals = {}
            d = orange(rgb['cam_overhead'], previous, None if e['mode'] == 'observe' else radius)
            if d is not None:
                proposals['overhead'] = d
            for side, link in [('right', 'wrist_3_link'), ('left', 'L_arm_wrist_3_link')]:
                cal = calibration[side]
                T = robot.pose(q, link) @ np.array(cal['mount'])
                d = wrist_ball(rgb['cam_wrist_' + side], T, np.array(cal['K']), np.array(cal['dist']), radius, previous)
                if d is not None:
                    proposals[side + '_wrist'] = d
            tri = multiview(obs, q, robot, calibration, previous)
            if tri is not None:
                proposals['triangulated'] = tri
            P = robot.pose(q)
            old = robot.pose(dict(zip(names, map(float, f['action/commanded'][t - 1]))))
            issued = robot.pose(dict(zip(names, map(float, f['action/commanded'][t]))))
            goal = np.asarray(e['goal']) if e['goal'] is not None else None
            prs = {}
            for key, d in proposals.items():
                prs[key] = dict(center_m=np.asarray(d['center']).tolist(), radius_mm=float(d['radius']) * 1000,
                                uncertainty_mm=float(d['uncertainty']) * 1000, source=d.get('source', key),
                                pixel=d['pixel'], previous_distance_mm=None if previous is None else float(np.linalg.norm(d['center'] - previous) * 1000))
            comparisons = []
            if tri is not None:
                for key in ('right_wrist', 'left_wrist'):
                    if key not in proposals:
                        continue
                    d = proposals[key]
                    comparisons.append(dict(wrist=key, separation_mm=float(np.linalg.norm(tri['center'] - d['center']) * 1000),
                                            uncertainty_sum_mm=float(tri['uncertainty'] + d['uncertainty']) * 1000))
            rows.append(dict(tick=t, lossless_overhead=bool(raw_top), live=e, live_solver=sol.get(t), live_scale=scales.get(t), live_rejection=rejected.get(t),
                             proposals=prs, comparisons=comparisons,
                             measured_to_goal_mm=None if goal is None else float(np.linalg.norm(P[:3, 3] - goal) * 1000),
                             prior_target_to_goal_mm=None if goal is None else float(np.linalg.norm(old[:3, 3] - goal) * 1000),
                             issued_to_goal_mm=None if goal is None else float(np.linalg.norm(issued[:3, 3] - goal) * 1000),
                             issued_palm_delta_mm=((issued[:3, 3] - old[:3, 3]) * 1000).tolist(),
                             palm_following_mm=float(np.linalg.norm(P[:3, 3] - old[:3, 3]) * 1000)))
    # Native labels are isolated from every detector and proposal decision above.
    sys.path.insert(0, str(PROJECT / 'data/Bench2Dex'))
    from success.state_utils import quat_rotate_vector
    with h5py.File(path) as f:
        initial = base(quat_rotate_vector(f['objects/obj_144_table_tennis_5/pose_world'][2], [0, .0466254, 0]))
        for row in rows:
            center = base(quat_rotate_vector(f['objects/obj_144_table_tennis_5/pose_world'][row['tick']], [0, .0466254, 0]))
            row['offline_native_center_m'] = center.tolist()
            row['offline_native_motion_from_tick2_mm'] = float(np.linalg.norm(center - initial) * 1000)
            row['live_error_mm'] = None if row['live']['center'] is None else float(np.linalg.norm(np.asarray(row['live']['center']) - center) * 1000)
            for d in row['proposals'].values():
                d['offline_error_mm'] = float(np.linalg.norm(np.asarray(d['center_m']) - center) * 1000)
    out = dict(card=cid, rows=rows, live_log_sha256=sha(run / 'policy.log'), recording_sha256=sha(path),
               scope='Actual logged decisions and targets. Detector counterfactual uses archived JPEG RGB; optional lossless overhead indicated per row, wrists still JPEG. Not bitwise complete current RGB. All source choices reconstructed without native data; native center offset from original evaluator is applied only after inference. No simulated motion or contact-force claim.')
    suffix = '_lossless_top' if lossless_top else ''
    write(SP / f'{cid}_first_scale_probe{suffix}.json', out)
    print(cid, len(rows), 'frames', flush=True)
    for r in rows:
        if r['tick'] in (63, 79, 80, 125, 129, 130, 131, 132, 136, 137):
            print(r['tick'], r['live']['vision_source'], 'live_error', r['live_error_mm'],
                  'proposals', {k: {x: v[x] for x in ['offline_error_mm', 'radius_mm', 'previous_distance_mm']} for k, v in r['proposals'].items()}, 'comparison', r['comparisons'], flush=True)
    return out


if __name__ == '__main__':
    audit(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 400, len(sys.argv) > 3 and sys.argv[3] == 'lossless')
