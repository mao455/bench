"""Read-only diagnostics called from a small, SHA-pinned upstream hook."""
import hashlib
import json
import os
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from b2d.control import JointLayout
from b2d.fetch import write_json


def array(value):
    return value.detach().cpu().numpy() if hasattr(value, 'detach') else np.asarray(value)


def export_layout(robot, info, robot_key, episode_idx, upstream, initial_full_target=None):
    dest = Path(os.environ['B2D_AUDIT_DIR'])
    import yaml
    maps = yaml.safe_load((Path(upstream)/'robots/active_dof_maps.yml').read_text())['robots'][robot_key]
    urdf = Path(os.environ['DEX2BENCH_DATASET_ROOT'])/maps['urdf_path'].removeprefix('Bench2Dex/')
    joints = {j.attrib['name']:j for j in ET.parse(urdf).getroot().findall('joint')}
    names = list(robot.data.joint_names)
    if names != list(info.full_joint_names):
        raise ValueError('Runtime full layout mismatch')
    if info.full_dof-info.active_dof != len(info.mimic_rules):
        raise ValueError('Incomplete mimic expansion; check robot URDF')
    arm_names = {'shoulder_pan_joint','shoulder_lift_joint','elbow_joint','wrist_1_joint','wrist_2_joint','wrist_3_joint'}
    groups = {k:[] for k in ('left_arm','left_hand','right_arm','right_hand')}
    units = {}
    for name in info.active_joint_names:
        if name in arm_names: group='right_arm'
        elif name.removeprefix('L_arm_') in arm_names and name.startswith('L_arm_'): group='left_arm'
        elif name.startswith('left_'): group='left_hand'
        elif name.startswith('right_'): group='right_hand'
        else: raise ValueError(f'Unclassified joint: {name}')
        groups[group].append(name)
        kind=joints[name].attrib['type']
        units[name]='m' if kind=='prismatic' else 'rad'
    limits=array(robot.data.joint_pos_limits)[0,info.active_indices]
    spec={'robot_key':robot_key,'episode_idx':episode_idx,'upstream_sha':os.environ['B2D_UPSTREAM_SHA'],
          'active_joint_names':info.active_joint_names,'full_joint_names':names,
          'active_indices':info.active_indices.tolist(),'lower':limits[:,0].tolist(),'upper':limits[:,1].tolist(),
          'groups':groups,'units':units,'mimic_rules':[list(x) for x in info.mimic_rules],
          'urdf':str(urdf),'urdf_sha256':hashlib.sha256(urdf.read_bytes()).hexdigest(),
          'source':'Isaac articulation after reset, runtime reindex, physical joint_pos_limits'}
    hold=robot.data.default_joint_pos if initial_full_target is None else initial_full_target
    spec['initial_hold_target']=array(hold)[0,info.active_indices].tolist()
    spec['initial_hold_target_source']='existing native homing controller command, not measured state or task ground truth'
    JointLayout.from_dict(spec)
    write_json(dest/f'layout_episode_{episode_idx:06d}.json',spec)
    write_json(dest/'layout.json',spec)
    print(f'[b2d] runtime layout exported: {len(info.active_joint_names)} active joints',flush=True)


def record_step(episode_idx, step, robot, info, raw_action, full_target, query_count, queued):
    dest=Path(os.environ['B2D_AUDIT_DIR']);dest.mkdir(parents=True,exist_ok=True)
    row={'episode':episode_idx,'physics_step':step,'sim_time_s':(step+1)/60,'wall_monotonic':time.monotonic(),
         'policy_queries':query_count,'queued_actions':queued,'raw_action':array(raw_action).tolist(),
         'full_target':array(full_target)[0].tolist(),'qpos_post_step':array(robot.data.joint_pos)[0].tolist()}
    with (dest/'action_trace.jsonl').open('a') as out:out.write(json.dumps(row)+'\n')


def record_cameras(frames, episode_idx, step):
    rows={}
    for name,frame in frames.items():
        rgb=getattr(frame,'rgb',None)
        rows[name]={'present':rgb is not None,'shape':None if rgb is None else list(rgb.shape),
                    'dtype':None if rgb is None else str(rgb.dtype),'black':None if rgb is None else bool(not np.any(rgb)),
                    'timestamp':str(getattr(frame,'timestamp',None))}
    with (Path(os.environ['B2D_AUDIT_DIR'])/'camera_trace.jsonl').open('a') as out:
        out.write(json.dumps({'episode':episode_idx,'physics_step':step,'source_frames':rows})+'\n')
