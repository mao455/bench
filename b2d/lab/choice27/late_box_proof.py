"""Actual first_ball.Policy command from archived legal carry state, stop at first fork."""
import io,os,sys
import h5py,numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES,candidate_hash


def run(name,cid='C113'):
 directory=CANDIDATES/name;sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex');import first_ball
 c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];ev=events(root,c['episodes'][0]);ds={e['tick']:e for e in ev if e['skill_event']=='decision'};solvers={e['tick']:e for e in ev if e['skill_event']=='solver_diagnostics'};away=next(e for e in ev if e['skill_event']=='approach_away_from_container');route=next(e for e in ev if e['skill_event']=='route_selected');held=next(e['tick'] for e in ev if e['skill_event']=='transition' and e.get('next_mode')=='raise');layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));p=first_ball.Policy(layout);logs=[];rows=[];source=next((root/'recordings').rglob('*.hdf5'));current={}
 def detection(*args,**kwargs):return current.get('ball')
 first_ball.orange=detection;first_ball.wrist_ball=lambda *a,**k:None;first_ball.multiview=lambda *a,**k:None
 p.box_tracker.update=lambda *a,**k:current.get('box')
 p.event=lambda event,**kw:logs.append(dict({'skill_event':event,'tick':p.t-1,'mode':p.mode},**kw))
 with h5py.File(source) as f:
  start=400;old=ds[start-1];P=p.robot.pose(dict(zip(layout.names,map(float,f['robot/qpos'][held]))));p.carry_local=P[:3,:3].T@(np.asarray(ds[held]['center'])-P[:3,3]);p.held_local=p.carry_local.copy();p.capture_R=Rotation.from_euler('z',away['yaw_delta_rad']+route['yaw_offset_rad']).as_matrix()@np.asarray(p.prior['orientation']);p.mode=old['mode'];phase=max(e['tick'] for e in ev if e['skill_event']=='transition' and e['tick']<start);p.age=start-phase-1;p.C=np.asarray(old['center']);p.last_center=p.C.copy();p.last_visible=max(e['tick']+1 for e in ev if e['skill_event']=='decision' and e['tick']<start and e.get('visible'));p.goal=np.asarray(old['goal']);p.B=np.asarray(old['box']);p.box_seen=start;p.cart_ref=np.asarray(solvers[start-1]['limited_reference']);p.cart_step=p.cart_ref-np.asarray(solvers[start-2]['limited_reference']);p.loss_count=old['loss_count'];p.recoveries=old['recoveries'];p.attempts=old['retry'];p.route_target=None;p.radius=p.prior['physical_radius_prior_m'];p.box_history=[(i+1,np.asarray(ds[i]['box'])) for i in range(start-10,start) if ds[i].get('box') is not None];p.choice27_late_box.history=[dict(tick=i,center_m=ds[i]['box'],source='recorded_original_box_output') for i in range(start-10,start) if ds[i].get('box') is not None]
  for t in range(start,431):
   d=ds[t];current['ball']=None if not d['visible'] else dict(center=np.asarray(d['center']),radius=d['radius'],source=d['vision_source']);current['box']=None if d['box'] is None else dict(center=np.asarray(d['box']),source='recorded_original_box_output');p.t=t+1;p.last_target=f['action/commanded'][t-1].copy();rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][t],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']};obs=Obs(q=f['robot/qpos'][t],rgb=rgb,instruction='');a=p.act(obs)[0];delta=float(np.max(abs(a-f['action/commanded'][t])));rows.append(dict(tick=t,phase=p.mode,command_difference_rad=delta,target=a.tolist(),selected_box=None if p.B is None else p.B.tolist()))
   if delta>1e-6:break
 out=dict(method=name,card=cid,candidate_hash=candidate_hash(directory),legal_inputs_only=True,actual_offline_command_divergence=any(r['command_difference_rad']>1e-4 for r in rows),first_fork=next((r['tick'] for r in rows if r['command_difference_rad']>1e-6),None),rows=rows,events=logs,source_sha256=sha(source),scope='Actual production first_ball.Policy.act reconstructed from archived current legal carry/route/reference/encoder/issued-target state. Existing ball and overhead-box outputs supplied from actual logged decisions; modified MaskedBox reads current archived JPEG stereo. Stop at first changed command, never borrow parent physical feedback after fork. Not bitwise originalRGB replay or child physical outcome.');write(SP/f'{name}_{cid}_late_box_proof.json',out);print(name,'fork',out['first_fork'],'last',rows[-1]['phase'],rows[-1]['command_difference_rad'],flush=True)
if __name__=='__main__':run(*sys.argv[1:])
