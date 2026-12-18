"""Actual selected Capture on the original legal C105 prefix until first fork."""
import sys,os
from types import SimpleNamespace
import h5py,numpy as np
from PIL import Image
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES,candidate_hash


def run(method,cid='C105'):
    directory=CANDIDATES/method;sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
    from geometric_capture import Capture
    from robot import Robot
    from routes import Routes
    c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];ev=events(root,c['episodes'][0]);pred=next(e for e in ev if e['skill_event']=='choice27_active_view_prediction');s=pred['capture_state'];tick=pred['input_cutoff_tick'];viewobs={e['input_cutoff_tick']:e for e in ev if e['skill_event']=='choice27_active_view_observation'};anchor=next(e for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis');identity=[e for e in ev if e['skill_event']=='choice27_identity_observation'];layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);prior=read(directory/'capture_prior.json');logs=[]
    detector=SimpleNamespace(plane=np.asarray(s['plane']),memory=SimpleNamespace(select=lambda *args:None))
    def update(t,*args):
        current=next((e for e in reversed(identity) if e['input_cutoff_tick']<=t),None)
        if current is not None and current['support_plane'] is not None:detector.plane=np.asarray(current['support_plane'])
        if t in viewobs:
            d=viewobs[t]['observation'];return None if d is None else dict(d,center=np.asarray(d['center']))
        return None
    detector.update=update
    p=SimpleNamespace(robot=robot,routes=routes,layout=layout,t=tick+1,last_target=np.asarray(pred['previous_target'],np.float32),golf_observer=detector,golf_local=np.asarray(prior['held_center_local_m']),calibration=read(directory/'calibration.json'),act_queries=0,measured_step=0.,event=lambda event,**kw:logs.append(dict(skill_event=event,**kw)),box_anchor=np.asarray(anchor['center']),stereo_box=SimpleNamespace(samples=pred['box_envelope']['observations']))
    source=next((root/'recordings').rglob('*.hdf5'));rows=[]
    with h5py.File(source) as f:
        cap=Capture(p,Obs(q=f['robot/qpos'][tick],rgb={},instruction=''));cap.R=np.asarray(s['R']);cap.local=np.asarray(s['local']);cap.goal=np.asarray(s['goal']);cap.hand=dict(s['hand']);cap.C=np.asarray(s['center']);cap.Ctick=s['center_tick'];cap.phase=s['phase'];cap.age=s['age']-1;cap.total=s['total']-1;cap.yaw_decided=True;cap.integrator_announced=True
        for t in range(tick,max(viewobs)+1):
            p.t=t+1;p.last_target=f['action/commanded'][t-1].copy();rgb={} if t not in viewobs else {name:np.asarray(Image.open(root/'audit'/d['artifact']).convert('RGB')) for name,d in viewobs[t]['raw_RGB'].items()};obs=Obs(q=f['robot/qpos'][t],rgb=rgb,instruction='');target=cap.step(obs);live=f['action/commanded'][t];delta=float(np.max(abs(target-live)));rows.append(dict(tick=t,phase=cap.phase,done=cap.done,reason=cap.reason,target=target.tolist(),parent_reconstruction_difference_rad=delta))
            if delta>1e-6:break
    changed=[r for r in rows if r['parent_reconstruction_difference_rad']>1e-6];out=dict(method=method,card=cid,candidate_hash=candidate_hash(directory),legal_inputs_only=True,actual_offline_command_divergence=bool(changed),first_fork=None if not changed else changed[0]['tick'],rows=rows,events=logs,source_sha256=sha(source),scope='Actual Capture.step on original q/issued commands until FIRST changed command only; exact lossless current wrist images. No future parent feedback used after fork; native object/score never read. Not a physical child result.')
    write(SP/f'{method}_{cid}_post_view_wrist_proof.json',out);print(method,'firstfork',out['first_fork'],'last',rows[-1]['phase'],rows[-1]['reason'],'delta',rows[-1]['parent_reconstruction_difference_rad'],flush=True)

if __name__=='__main__':run(*sys.argv[1:])
