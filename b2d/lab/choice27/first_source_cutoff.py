"""Independent reconstruction of live source decisions from lossless RGB/q."""
import hashlib
import sys
from types import SimpleNamespace

import h5py
import numpy as np
from PIL import Image

from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import events
from .state import SP, CANDIDATES
from .first_source_boundary import choose
from .identity_cutoff import equivalent


def audit(cid):
    c = read(SP / 'cards' / f'{cid}.json')
    run = LAB / 'runs' / c['run_id']
    forecasts = [e for e in events(run, c['episodes'][0]) if e['skill_event'] == 'choice27_first_source_prediction']
    recordings = list((run / 'recordings').rglob('*.hdf5'))
    if not recordings:
        result = dict(card=cid, status='unknown_no_recording', predictions=len(forecasts),
                      mismatches=[], source_sha256=sha(run / 'policy.log'),
                      scope='No original recording after a recorded startup failure; no source or physical-response verification is possible.')
        write(SP / f'{cid}_first_source_cutoff.json', result)
        return result
    candidate = CANDIDATES / c['option']
    sys.path.insert(0, str(candidate))
    from robot import Robot
    from vision import orange, wrist_ball, multiview
    sys.path.pop(0)
    robot = Robot(PROJECT / 'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
    calibration = read(candidate / 'calibration.json')
    names = read(run / f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names']
    with h5py.File(recordings[0]) as f:
        q = f['robot/qpos'][:]
        actions = f['action/commanded'][:]
    bad = []
    for sequence, e in enumerate(forecasts):
        t = e['input_cutoff_tick']
        fail = []
        if e['sequence'] != sequence or not e['before_divergent_action']:
            fail.append('sequence_or_late_prediction')
        if e['names'] != names or not np.array_equal(q[t], e['q_measured']):
            fail.append('current_named_encoders')
        if not np.array_equal(actions[t - 1], e['previous_target']):
            fail.append('previous_issued_target')
        rgb = {}
        for camera, artifact in e['raw_RGB_artifacts'].items():
            rgb[camera] = np.asarray(Image.open(run / 'audit' / artifact).convert('RGB'))
            if hashlib.sha256(rgb[camera].tobytes()).hexdigest() != e['raw_RGB_sha256'][camera]:
                fail.append('raw_RGB_hash_' + camera)
        previous = None if e['previous_center'] is None else np.asarray(e['previous_center'])
        state = dict(zip(names, map(float, q[t])))
        mono = orange(rgb['cam_overhead'], previous, e['radius_prior_m'])
        alternatives = []
        for side, link in [('right', 'wrist_3_link'), ('left', 'L_arm_wrist_3_link')]:
            cal = calibration[side]
            T = robot.pose(state, link) @ np.asarray(cal['mount'])
            d = wrist_ball(rgb['cam_wrist_' + side], T, np.asarray(cal['K']), np.asarray(cal['dist']), e['radius_prior_m'], previous)
            if d is not None:
                d['source'] = 'fresh_' + side + '_wrist'
                alternatives.append(d)
        if alternatives:
            mono = max(alternatives, key=lambda x: x['fill'])
        tri = multiview(SimpleNamespace(rgb=rgb), state, robot, calibration, previous)
        if not equivalent(mono, e['monocular']) or not equivalent(tri, e['triangulated']):
            fail.append('source_detector_reconstruction')
        result = choose(mono, tri, previous, e['phase'])
        if not equivalent(result, e):
            fail.append('source_arbitration')
        mutant = dict(e['triangulated'], future_score=True, future_native_center=[999] * 3)
        if choose(e['monocular'], mutant, previous, e['phase']) != choose(e['monocular'], e['triangulated'], previous, e['phase']):
            fail.append('future_outcome_dependency')
        if fail:
            bad.append(dict(tick=t, failures=fail))
    result = dict(card=cid, status='not_reached' if not forecasts else 'mismatch' if bad else 'verified',
                  predictions=len(forecasts), mismatches=bad, source_sha256=sha(run / 'policy.log'),
                  scope='Actual lossless current three-view RGB and named measured q; source detectors and arbitration independently recomputed. Native/score data never read. Nominal calibration uncertainty is not newly certified.')
    write(SP / f'{cid}_first_source_cutoff.json', result)
    return result


if __name__ == '__main__':
    for cid in sys.argv[1:]:
        print(audit(cid))
