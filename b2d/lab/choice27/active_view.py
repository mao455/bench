"""Causal, bounded active view from RGB hypotheses and nominal robot geometry.

No recording, native state, result, layout ID, or future frame is an input.
Visibility gain forecasts reacquisition; it does not certify object identity.
"""
import hashlib
import os
from pathlib import Path

import fcl
import numpy as np

from .identity_boundary import robot_mask


class BoxRecorder:
    """Remember outputs of existing calls without adding or changing calls."""
    def __init__(self, original, policy):
        self.original = getattr(original, 'original', original)
        self.policy = policy
        self.samples = []

    def __getattr__(self, name):
        return getattr(self.original, name)

    def box(self, *args, **kwargs):
        result = self.original.box(*args, **kwargs)
        d, _ = result
        if d is None:
            self.samples = []
        else:
            row = dict(tick=self.policy.t-1, center_m=np.asarray(d['center']).tolist(),
                       dimensions_m=list(d['dimensions_m']), rim_m=float(d['rim_above_support_m']))
            self.samples = (self.samples+[row])[-3:]
            frames={name:frame for name,frame in zip(['cam_stereo_left','cam_stereo_right'],args) if isinstance(frame,np.ndarray) and frame.ndim==3}
            self.policy.event('choice27_initial_box_dimensions', raw_RGB=raw_artifacts(frames,self.policy.t-1), **row)
        return result


def envelope(policy):
    samples = getattr(policy.stereo_box, 'samples', [])
    if len(samples) < 3 or policy.box_anchor is None:
        return None
    side = max(max(x['dimensions_m']) for x in samples)+.08
    rim = max(x['rim_m'] for x in samples)
    center = np.asarray(policy.box_anchor, float).copy()
    center[2] -= rim/2
    return dict(center_m=center.tolist(), size_m=[side, side, rim+.08],
                source_tick=max(x['tick'] for x in samples), uncertainty_m=.04,
                observations=samples, current_pose_measured=False)


def visibility(geometry, poses, center):
    R = np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]])
    W = R@center+[.5, -.43, .75]
    depth = 1.8-W[2]
    if depth <= 0:
        return dict(uncovered_fraction=None, region_pixels=0)
    F = 640*15/20.955
    pixel = np.array([320+F*W[0]/depth, 240-F*W[1]/depth])
    rad = F*(.021+.015)/depth
    yy, xx = np.ogrid[:480, :640]
    area = (xx-pixel[0])**2+(yy-pixel[1])**2 <= rad**2
    mask = robot_mask(geometry, poses, (480,640,3))
    return dict(uncovered_fraction=float(np.mean(mask[area]==0)) if area.any() else None,
                pixel=pixel.tolist(), radius_px=float(rad), region_pixels=int(area.sum()))


def environment_path(geometry, names, measured, target, box, surface):
    """Conservative solid box with original40mm positional band, sampled path."""
    if box is None or surface is None:
        return dict(clear=False, reason='missing_RGB_box_or_support', samples=0)
    body = fcl.CollisionObject(fcl.Box(*box['size_m']),
                              fcl.Transform(np.eye(3), np.asarray(box['center_m'])))
    steps = max(1, int(np.ceil(np.max(abs(target-measured))/.02)))
    minimum, lowest = float('inf'), float('inf')
    for u in np.linspace(0, 1, steps+1):
        poses = geometry.poses(dict(zip(names, measured+u*(target-measured))))
        for name, model, mesh in zip(geometry.names, geometry.models, geometry.meshes):
            if name.startswith(('left_', 'L_')):
                continue
            T = poses[name]
            obj = fcl.CollisionObject(model, fcl.Transform(T[:3,:3], T[:3,3]))
            res = fcl.CollisionResult()
            fcl.collide(obj, body, fcl.CollisionRequest(), res)
            if res.is_collision:
                return dict(clear=False, reason='RGB_box_envelope_overlap', link=name,
                            fraction=float(u), samples=steps+1)
            minimum = min(minimum, max(0., float(fcl.distance(obj, body, fcl.DistanceRequest(), fcl.DistanceResult()))))
            if name.startswith('right_finger'):
                lowest = min(lowest, float((mesh[0]@T[:3,:3].T+T[:3,3])[:,2].min()))
    return dict(clear=bool(lowest-surface>=.005), reason='clear' if lowest-surface>=.005 else 'floor_margin',
                minimum_box_gap_m=minimum, floor_margin_m=lowest-surface, samples=steps+1)


def plan(policy, obs, center, surface, checked):
    g=policy.routes.geometry; layout=policy.layout; names=layout.names
    measured=np.asarray(obs.q, float); last=np.asarray(policy.last_target, float)
    q=dict(zip(names, measured)); P=policy.robot.pose(q); ai=[names.index(n) for n in layout.groups['right_arm']]
    box=envelope(policy); before=visibility(g, g.poses(q), center); rows=[]
    if box is not None and surface is not None and before['uncovered_fraction'] is not None:
        for theta in np.arange(8)*np.pi/4:
            offset=.04*np.array([np.cos(theta),np.sin(theta),0.]);goal=P[:3,3]+offset
            fit=policy.routes.solve(q, layout.groups['right_arm'], measured[ai], goal, P[:3,:3], layout.lower[ai]+1e-5, layout.upper[ai]-1e-5)
            if fit is None:
                rows.append(dict(offset_m=offset.tolist(), eligible=False, reason='endpoint_unsolved'));continue
            target=last.copy();target[ai]=fit
            valid,bad,samples=checked(g,names,measured,target)
            env=environment_path(g,names,measured,target,box,surface)
            v=visibility(g,g.poses(dict(zip(names,target))),center)
            gain=None if v['uncovered_fraction'] is None else v['uncovered_fraction']-before['uncovered_fraction']
            delta=target[ai]-last[ai];first=last.copy();first[ai]+=delta*min(1.,.04/max(1e-9,float(abs(delta).max())))
            tracking=float(np.max(abs(first[ai]-measured[ai])))
            eligible=valid and env['clear'] and tracking<=.08 and gain is not None and gain>0
            rows.append(dict(offset_m=offset.tolist(), goal_m=goal.tolist(), target=target.tolist(),
                             path_valid=bool(valid), blocking_pairs=bad, path_samples=samples,
                             environment=env, visibility=v, view_gain=gain, initial_tracking_rad=tracking,
                             nominal_ticks=max(int(np.ceil(abs(delta).max()/.04)),8), eligible=bool(eligible)))
    eligible=[r for r in rows if r['eligible']]
    selected=max(eligible,key=lambda r:(r['view_gain'],-r['nominal_ticks'])) if eligible else None
    return dict(input_cutoff_tick=policy.t-1, before_divergent_action=True,
                names=list(names), q_measured=measured.tolist(), previous_target=last.tolist(),
                center_m=np.asarray(center).tolist(), support_z_m=surface, box_envelope=box,
                before=before, rows=rows, selected=selected,
                prediction='current_supported_sphere_reacquired_within15ticks_at_view_pose' if selected else 'no_model_clear_view_in_registered_search',
                predicts_grasp_success=False)


def wrist_observations(policy, obs, center, surface):
    # Existing detector/nominal calibration; current named encoders only.
    from golf_vision import circles
    q=dict(zip(policy.layout.names,map(float,obs.q)));out=[]
    for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
        cc=policy.calibration[side];T=policy.robot.pose(q,link)@np.asarray(cc['mount'])
        for pix,ray,alpha,fill in circles(obs.rgb['cam_wrist_'+side],np.asarray(cc['K']),np.asarray(cc['dist'])):
            if not .015<alpha<.9:continue
            C=T[:3,3]+T[:3,:3]@ray*.021/np.sin(alpha)
            gap=float(np.linalg.norm(C-center))
            if -.1<C[2]<.65 and np.linalg.norm(C)<1.1 and gap<=.035 and (surface is None or abs(C[2]-(surface+.021))<=.035):
                out.append(dict(center_m=C.tolist(), view=side, pixel=pix, radius_m=.021, disagreement_m=gap, fill=fill))
    return out


def confirm(history, observation, tick, arrived_tick, wrist):
    """Only three distinct, post-motion observations can authorize resumption."""
    history=list(history)
    if observation is not None:
        stamp=int(observation.get('observed_tick',tick))
        if arrived_tick<stamp<=tick and tick-stamp<=10 and all(x['tick']!=stamp for x in history):
            history.append(dict(tick=stamp,center_m=np.asarray(observation['center']).tolist()))
    history=[x for x in history[-3:] if 0<=tick-x['tick']<=15]
    spread=None if not history else float(np.max(np.linalg.norm(np.array([x['center_m'] for x in history])-np.median([x['center_m'] for x in history],axis=0),axis=1)))
    accepted=len(history)==3 and spread<=.015 and bool(wrist)
    return history, dict(accepted=bool(accepted), distinct_observations=len(history), spread_m=spread,
                         post_motion_only=True, wrist_compatible=bool(wrist))


def raw_artifacts(rgb,tick):
    result={};root=os.environ.get('B2D_AUDIT_DIR')
    for name,frame in rgb.items():
        a=np.asarray(frame);relative=None
        if root:
            from PIL import Image
            relative=f'choice27_active_view_rgb_{os.getpid()}/{tick:06d}_{name}.png'
            path=Path(root)/relative;path.parent.mkdir(exist_ok=True);Image.fromarray(a).save(path)
        result[name]=dict(sha256=hashlib.sha256(a.tobytes()).hexdigest(),artifact=relative)
    return result
