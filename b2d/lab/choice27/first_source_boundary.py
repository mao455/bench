"""Causal arbitration of already computed first-ball observation sources."""
import hashlib
import os
from pathlib import Path

import numpy as np

PRECONTACT = ('clearance', 'approach', 'descend', 'retry_open')


def serial(value):
    if isinstance(value, dict):
        return {k: serial(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serial(v) for v in value]
    return value.tolist() if hasattr(value, 'tolist') else value


def choose(monocular, triangulated, previous, phase):
    """No images, native labels, run identities, future frames or scores here."""
    out = dict(choice='original', source_conflict=False, reason='original_source_priority',
               separation_m=None, uncertainty_sum_m=None, wrist_innovation_m=None,
               innovation_limit_m=.06)
    if phase not in PRECONTACT or monocular is None or triangulated is None:
        return out
    source = monocular.get('source', '')
    if not (source.startswith('fresh_') and source.endswith('_wrist')):
        return out
    m = np.asarray(monocular['center'], dtype=float)
    t = np.asarray(triangulated['center'], dtype=float)
    bound = float(monocular['uncertainty']) + float(triangulated['uncertainty'])
    separation = float(np.linalg.norm(m - t))
    innovation = None if previous is None else float(np.linalg.norm(m - np.asarray(previous, dtype=float)))
    if not np.all(np.isfinite(np.r_[m, t, bound])) or bound <= 0:
        return dict(out, choice='unknown', reason='invalid_source_geometry')
    out.update(separation_m=separation, uncertainty_sum_m=bound, wrist_innovation_m=innovation)
    if separation <= bound:
        return out
    out['source_conflict'] = True
    if innovation is not None and np.isfinite(innovation) and innovation <= out['innovation_limit_m']:
        return dict(out, choice='monocular', reason='continuous_known_radius_wrist_conflicts_with_free_radius_triangulation')
    return dict(out, choice='unknown', reason='source_conflict_without_continuous_wrist')


def record(policy, obs, monocular, triangulated, enabled):
    result = choose(monocular, triangulated, policy.C, policy.mode)
    if policy.mode not in PRECONTACT or triangulated is None:
        return result
    tick = policy.t - 1
    artifacts = {}
    hashes = {}
    root = os.environ.get('B2D_AUDIT_DIR')
    for camera in ('cam_overhead', 'cam_wrist_right', 'cam_wrist_left'):
        rgb = np.asarray(obs.rgb[camera])
        hashes[camera] = hashlib.sha256(rgb.tobytes()).hexdigest()
        if root:
            from PIL import Image
            relative = f'choice27_first_sources_{os.getpid()}/{tick:06d}_{camera}.png'
            path = Path(root) / relative
            path.parent.mkdir(exist_ok=True)
            Image.fromarray(rgb).save(path)
            artifacts[camera] = relative
    sequence = getattr(policy, 'first_source_sequence', 0)
    policy.first_source_sequence = sequence + 1
    policy.event('choice27_first_source_prediction', sequence=sequence,
                 input_cutoff_tick=tick, before_divergent_action=True, enabled=bool(enabled),
                 phase=policy.mode, previous_center=serial(policy.C),
                 monocular=serial(monocular), triangulated=serial(triangulated),
                 names=list(policy.layout.names), q_measured=np.asarray(obs.q).tolist(),
                 previous_target=policy.last_target.tolist(), radius_prior_m=float(policy.radius),
                 raw_RGB_sha256=hashes, raw_RGB_artifacts=artifacts,
                 G_prediction='avoid_source_induced_retry_then_test_original_Q1_and_M' if result['choice'] == 'monocular' else None,
                 **result)
    return result
