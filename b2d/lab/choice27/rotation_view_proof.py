"""Actual Capture first command at recorded stale rotation arrival, stopping at fork."""
import io,os,sys
from types import SimpleNamespace
import h5py,numpy as np
from PIL import Image
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES,candidate_hash
from .active_view import plan
from .identity_cutoff import equivalent


def run(name,cid='C109'):
    directory=CANDIDATES/name;sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
    from geometric_capture import Capture
    from robot import Robot
    from routes import Routes
    from tracking_guard import checked
    c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];ev=events(root,c['episodes'][0]);arrival=next(e for e in ev if e['skill_event']=='choice27_away_arrived');t=arrival['tick'];trig=next(e for e in ev if e['skill_event']=='choice27_away_trigger');pred=next(e for e in ev if e['skill_event']=='choice27_away_prediction');v=pred['predictor_inputs'];prev=next(e for e in reversed(ev) if e['skill_event']=='choice27_independent_command' and e['tick']<t);start=next(e['tick'] for e in ev if e['skill_event']=='choice27_supported_takeover');ident=next(e for e in reversed(ev) if e['skill_event']=='choice27_identity_observation' and e['input_cutoff_tick']<=t);anchor=next(e for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis');layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);logs=[]
    old=dict(center=np.asarray(prev['sphere_m']),observed_tick=prev['tick']-prev['observation_age_ticks']);detector=SimpleNamespace(plane=np.asarray(ident['support_plane']),memory=SimpleNamespace(select=lambda *args:old),update=lambda *args:old);source=next((root/'recordings').rglob('*.hdf5'))
    with h5py.File(source) as f:
        p=SimpleNamespace(t=start+1,robot=robot,routes=routes,layout=layout,last_target=f['action/commanded'][start-1].copy(),golf_observer=detector,golf_local=np.asarray(read(directory/'capture_prior.json')['held_center_local_m']),calibration=read(directory/'calibration.json'),act_queries=0,measured_step=0.,event=lambda event,**kw:logs.append(dict(skill_event=event,**kw)),box_anchor=np.asarray(anchor['center']),stereo_box=SimpleNamespace(samples=[e for e in ev if e['skill_event']=='choice27_initial_box_dimensions'][-3:]))
        cap=Capture(p,Obs(q=f['robot/qpos'][start],rgb={},instruction=''));cap.phase='rotate_away';cap.age=t-trig['tick']-1;cap.total=t-start;cap.yaw_decided=True;cap.yaw_target=np.asarray(trig['rotation_target']);cap.yaw_R=np.asarray(pred['selected']['R']);cap.yaw_start=trig['tick'];cap.goal=np.asarray(prev['goal_m']);cap.hand=dict(v['hand_goals']);cap.C=old['center'];cap.Ctick=old['observed_tick'];p.t=t+1;p.last_target=f['action/commanded'][t-1].copy();rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][t],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']};obs=Obs(q=f['robot/qpos'][t],rgb=rgb,instruction='');target=cap.step(obs);live=f['action/commanded'][t];delta=float(np.max(abs(target-live)))
    e=next(e for e in logs if e['skill_event']=='choice27_rotation_view_prediction');again=plan(p,obs,np.asarray(e['center_m']),e['support_z_m'],checked);changed=plan(p,SimpleNamespace(q=obs.q,rgb=obs.rgb,future_reward=999,future_native_center=[999]*3),np.asarray(e['center_m']),e['support_z_m'],checked);assert equivalent(again,e) and again==changed
    out=dict(candidate_hash=candidate_hash(directory),method=name,card=cid,tick=t,legal_inputs_only=True,actual_offline_command_divergence=delta>1e-4,command_difference_rad=delta,first_fork=t if delta>1e-4 else None,phase=cap.phase,done=cap.done,reason=cap.reason,target=target.tolist(),events=logs,cutoff_verified=True,source_sha256=sha(source),scope='Actual Capture on original named q/issued target until first changed command only. Current detector result reconstructed from recorded state; all original view calculations use legal vectors. JPEG frames only logged, not consumed by this numeric view planner. No postfork parent feedback or native input.')
    write(SP/f'{name}_{cid}_rotation_view_proof.json',out);print(name,t,delta,cap.phase,cap.reason,flush=True)
if __name__=='__main__':run(*sys.argv[1:])
