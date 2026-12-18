"""Read-only cross-view diagnostic; this is not a selected controller.

Existing rejected shape proposals must also agree with a current known-radius
wrist silhouette. The original35mm cross-view scale and memory rules are fixed.
Native center labels are added only after every proposal and history decision.
"""
import io
import sys

import h5py
import numpy as np
from PIL import Image

from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import Geometry
from .state import SP, CANDIDATES
from .identity_boundary import screen
from .first_source_boundary import serial


def probe(cid):
    card = read(SP / 'cards' / f'{cid}.json')
    run = LAB / 'runs' / card['run_id']
    directory = CANDIDATES / card['option']
    sys.path.insert(0, str(directory))
    from robot import Robot
    from golf_vision import circles
    from golf_memory import SphereMemory
    from stereo_surface import StereoSurface
    sys.path.pop(0)
    robot = Robot(PROJECT / 'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
    geometry = Geometry()
    calibration = read(directory / 'calibration.json')
    local = np.asarray(read(directory / 'capture_prior.json')['held_center_local_m'])
    names = read(run / f'audit/layout_episode_{card["episodes"][0]:06d}.json')['active_joint_names']
    histories = {key: SphereMemory() for key in ('shape', 'paired')}
    surface = StereoSurface()
    path = next((run / 'recordings').rglob('*.hdf5'))
    rows = []
    with h5py.File(path) as f:
        for tick in range(320, min(601, len(f['robot/qpos'])), 5):
            rgb = {camera: np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{camera}/rgb'][tick], np.uint8).tobytes())).convert('RGB')) for camera in f['cameras']}
            raw_top = list((run / 'audit').glob(f'choice27_identity_rgb_*/{tick:06d}.png'))
            if raw_top:
                rgb['cam_overhead'] = np.asarray(Image.open(raw_top[0]).convert('RGB'))
            q = dict(zip(names, map(float, f['robot/qpos'][tick])))
            P = robot.pose(q)
            anchor = P[:3, :3] @ local + P[:3, 3]
            surface.last_surface = None
            surface.detect(rgb['cam_stereo_left'], rgb['cam_stereo_right'])
            plane = None if surface.last_surface is None else surface.last_surface[-1].copy()
            top, reasons = screen(rgb['cam_overhead'], geometry, geometry.poses(q), plane)
            wrists = []
            for side, link in [('right', 'wrist_3_link'), ('left', 'L_arm_wrist_3_link')]:
                cal = calibration[side]
                T = robot.pose(q, link) @ np.asarray(cal['mount'])
                for pixel, ray, alpha, fill in circles(rgb['cam_wrist_' + side], np.asarray(cal['K']), np.asarray(cal['dist'])):
                    if not .015 < alpha < .9:
                        continue
                    C = T[:3, 3] + T[:3, :3] @ ray * .021 / np.sin(alpha)
                    if not -.10 < C[2] < .65 or np.linalg.norm(C) > 1.10:
                        continue
                    wrists.append(dict(center=C.tolist(), side=side, pixel=pixel, fill=float(fill)))
            matched = []
            for candidate in top:
                gaps = [float(np.linalg.norm(np.asarray(candidate['center']) - np.asarray(w['center']))) for w in wrists]
                nearest = None if not gaps else int(np.argmin(gaps))
                if nearest is not None and gaps[nearest] <= .035:
                    d = dict(candidate)
                    d['center'] = ((np.asarray(candidate['center']) + np.asarray(wrists[nearest]['center'])) / 2).tolist()
                    d.update(wrist=wrists[nearest], top_center=candidate['center'], cross_view_gap_mm=gaps[nearest] * 1000)
                    matched.append(d)
            selected = {key: serial(histories[key].update(tick, proposals, anchor)) for key, proposals in [('shape', top), ('paired', matched)]}
            rows.append(dict(tick=tick, current_plane=serial(plane), lossless_overhead=bool(raw_top),
                             anchor_m=anchor.tolist(), wrist_proposals=len(wrists), shape_candidates=top,
                             paired_candidates=matched, selected=selected))
    sys.path.insert(0, str(PROJECT / 'data/Bench2Dex'))
    from success.state_utils import quat_rotate_vector
    R = np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]])
    T = np.array([.5, -.43, .75])
    with h5py.File(path) as f:
        for row in rows:
            C = R.T @ (quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][row['tick']], [-.0065395, -.0304375, .0209435]) - T)
            row['offline_native_center_m'] = C.tolist()
            row['selected_error_mm'] = {key: None if d is None else float(np.linalg.norm(np.asarray(d['center']) - C) * 1000) for key, d in row['selected'].items()}
            for key in ('shape_candidates', 'paired_candidates'):
                for d in row[key]:
                    d['offline_error_mm'] = float(np.linalg.norm(np.asarray(d['center']) - C) * 1000)
    out = dict(card=cid, rows=rows, cross_view_boundary_mm=35., source_sha256=sha(path),
               scope='Diagnostic only, no policy changed or selected. Current RGB/q and nominal models create candidates and causal histories before native labels are read. Lossless overhead when available; other RGB is archived JPEG. Independent current stereo plane recalculation continues after the old controller stopped observing. Consecutive frames are not independent layouts; no G claim.')
    write(SP / f'{cid}_sphere_wrist_consistency_probe.json', out)
    for key in histories:
        values = [r['selected_error_mm'][key] for r in rows if r['selected_error_mm'][key] is not None]
        print(cid, key, 'selected', len(values), '/', len(rows), 'median/max_mm', None if not values else [float(np.median(values)), max(values)], flush=True)
    for row in rows:
        if row['tick'] in (400, 410, 450, 480, 485, 490, 550):
            print(cid, row['tick'], row['selected_error_mm'], 'paired', len(row['paired_candidates']), flush=True)
    return out


if __name__ == '__main__':
    probe(sys.argv[1])
