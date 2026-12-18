"""Independent input-cutoff replay of view choice and post-motion permission."""
import hashlib,sys
from types import SimpleNamespace
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from b2d.control import JointLayout,Obs
from .state import SP,CANDIDATES
from .identity_cutoff import equivalent
from . import active_view


def audit(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
    sys.path.insert(0,str(CANDIDATES/c['option']))
    from robot import Robot
    from routes import Routes
    from tracking_guard import checked
    from stereo_surface import StereoSurface
    layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
    urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf)
    p=SimpleNamespace(robot=robot,routes=routes,layout=layout,calibration=read(CANDIDATES/c['option']/'calibration.json'))
    ev=events(run,ep);bad=[];count=0;obs_count=0;box_count=0;history=[]
    dims={e['tick']:e for e in ev if e['skill_event']=='choice27_initial_box_dimensions'}
    anchor=next((e for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis'),None)
    source=next((run/'recordings').rglob('*.hdf5'))
    def raw(e):
        rgb={}
        for name,d in e.get('raw_RGB',{}).items():
            frame=np.asarray(Image.open(run/'audit'/d['artifact']).convert('RGB'))
            if hashlib.sha256(frame.tobytes()).hexdigest()!=d['sha256']:bad.append([e['tick'],'raw_RGB_hash'])
            rgb[name]=frame
        return rgb
    with h5py.File(source) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
    for e in ev:
        if e['skill_event']=='choice27_rotation_view_prediction':
            raw(e);tick=e['input_cutoff_tick'];p.t=tick+1;p.last_target=np.asarray(e['previous_target']);p.box_anchor=None if anchor is None else np.asarray(anchor['center'])
            if not np.array_equal(q[tick],e['q_measured']) or not np.array_equal(a[tick-1],e['previous_target']):bad.append([tick,'recorded_q_or_previous_command'])
            box=e['box_envelope'];samples=[]
            if box is not None:
                for sample in box['observations']:
                    stamp=sample['tick'];d=dims[stamp];rgb=raw(d);detected,_=StereoSurface().box(rgb['cam_stereo_left'],rgb['cam_stereo_right'])
                    recomputed=dict(tick=stamp,center_m=detected['center'].tolist(),dimensions_m=detected['dimensions_m'],rim_m=detected['rim_above_support_m'])
                    if stamp>tick or not equivalent(recomputed,sample):bad.append([tick,'initial_RGB_box_reconstruction'])
                    samples.append(recomputed);box_count+=1
            p.stereo_box=SimpleNamespace(samples=samples)
            obs=Obs(q=q[tick],rgb={},instruction='');result=active_view.plan(p,obs,np.asarray(e['center_m']),e['support_z_m'],checked)
            if not equivalent(result,e):bad.append([tick,'view_prediction_replay'])
            mutant=SimpleNamespace(q=q[tick].copy(),rgb={'future':np.ones((1,1,3))},future_native=[999]*3,future_score=True)
            if active_view.plan(p,mutant,np.asarray(e['center_m']),e['support_z_m'],checked)!=result:bad.append([tick,'future_dependence'])
            count+=1
        elif e['skill_event']=='choice27_active_view_observation':
            tick=e['input_cutoff_tick'];rgb=raw(e);d=e['observation']
            if not np.array_equal(q[tick],e['q_measured']) or not np.array_equal(a[tick-1],e['previous_target']):bad.append([tick,'observation_q_or_command'])
            obs=Obs(q=q[tick],rgb=rgb,instruction='')
            wrist=[] if d is None else active_view.wrist_observations(p,obs,np.asarray(d['center']),e['support_z_m'])
            history,out=active_view.confirm(history,d,tick,e['arrived_tick'],wrist)
            if not equivalent(wrist,e['wrist_observations']) or not equivalent(history,e['history']) or not equivalent(out,e):bad.append([tick,'post_motion_permission_replay'])
            if d is not None and d['observed_tick']>tick:bad.append([tick,'future_supported_observation'])
            obs_count+=1
        elif e['skill_event']=='choice27_active_view_command':
            if np.max(abs(np.asarray(e['target'])-a[e['input_cutoff_tick']]))>1e-6:bad.append([e['tick'],'unissued_view_target'])
    out=dict(card=cid,status='failed' if bad else 'verified' if count else 'not_reached',predictions=count,initial_RGB_reconstructed=box_count,post_motion_observations=obs_count,failures=bad,source_sha256=sha(source),scope='Exact lossless RGB box/wrist reconstruction, legal recorded supported-observer outputs with source timestamps, measured q/issued history, actual forecast and permission functions. Native state and future fields cannot affect forecast. Full supported detector raw replay remains covered by the separate identity audit.')
    write(SP/f'{cid}_rotation_view_cutoff.json',out);return out

if __name__=='__main__':print(audit(sys.argv[1]))
