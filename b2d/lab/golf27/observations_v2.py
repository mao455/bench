"""Policy input tick t equals recorded pre-action frame t, not t-1."""
import io
import numpy as np
from PIL import Image
from b2d.control import Obs

CAMS=['cam_overhead','cam_stereo_left','cam_stereo_right','cam_wrist_left','cam_wrist_right']

def load_current(run,episode,tick,recording,expected_q=None):
    path=run/'audit/observations'/f'{episode}_{tick+1}.npz'
    if path.exists():
        raw=np.load(path);q=raw['q'];rgb={k:raw[k] for k in CAMS};kind='exact_saved_policy_packet'
    else:
        q=recording['robot/qpos'][tick]
        rgb={k:np.asarray(Image.open(io.BytesIO(np.asarray(recording[f'cameras/{k}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for k in CAMS}
        kind='same_tick_recorded_JPEG_not_bit_exact_RGB'
    reference=recording['robot/qpos'][tick] if expected_q is None else np.asarray(expected_q)
    error=float(np.max(abs(np.asarray(q)-reference)))
    if error>1e-6:raise ValueError(f'Input/recorded q mismatch at {tick}: {error}')
    return Obs(q=np.asarray(q).copy(),rgb=rgb,instruction=''),dict(input_tick=tick,recorded_frame=tick,q_reconstruction_error_rad=error,input_kind=kind,truth_label_frame=tick)
