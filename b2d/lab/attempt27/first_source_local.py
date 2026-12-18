"""Reconstruct original legal first-ball state before a local source decision."""
import sys,os,contextlib,cv2,h5py,numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,read,write
from b2d.lab.reach27.geometry import events
from b2d.control import Obs,JointLayout
from .signals import SP,card_source,extract
from .state import CANDIDATES,candidate_hash

def main(method,cid,tick,study='attempt27'):
 tick=int(tick);directory=CANDIDATES/method;sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex');from first_ball import Policy
 c,r=card_source(cid,study);x,m=extract(r,c['episodes'][0]);ev=events(r,c['episodes'][0]);dec={e['tick']:e for e in ev if e['skill_event']=='decision'};previous=dec[tick-1];layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));p=Policy(layout)
 away=next(e for e in ev if e['skill_event']=='approach_away_from_container');route=next(e for e in ev if e['skill_event']=='route_selected');p.capture_R=Rotation.from_euler('z',away['yaw_delta_rad']+route['yaw_offset_rad']).as_matrix()@np.array(p.prior['orientation']);p.t=tick+1;p.mode=previous['mode'];start=max(e['tick'] for e in ev if e['skill_event']=='transition' and e['tick']<tick and e['next_mode']==p.mode);p.age=tick-start-1;p.C=np.array(previous['center']);p.last_center=p.C.copy();p.last_visible=max(e['tick']+1 for e in dec.values() if e['tick']<tick and e.get('visible'));p.goal=np.array(previous['goal']);p.B=np.array(previous['box']);p.last_target=x['a'][tick-1].copy();p.radius=p.prior['physical_radius_prior_m'];p.box_history=[(e['tick']+1,np.array(e['box'])) for e in dec.values() if e['tick']<tick and e.get('box') is not None][-10:];p.box_seen=tick
 p.cart_ref=x['palm'][start,0,:3,3].copy();p.cart_step=np.zeros(3)
 for t in range(start,tick):
  goal=np.array(dec[t]['goal']);delta=goal-p.cart_ref;desired=delta*min(1.,.005/max(1e-9,np.linalg.norm(delta)));accel=desired-p.cart_step;p.cart_step+=accel*min(1.,.001/max(1e-9,np.linalg.norm(accel)))
  if np.linalg.norm(p.cart_step)>np.linalg.norm(delta):p.cart_step=delta
  p.cart_ref+=p.cart_step
 before=dict(mode=p.mode,age=p.age,center=p.C.tolist(),goal=p.goal.tolist(),cart_ref=p.cart_ref.tolist(),cart_step=p.cart_step.tolist(),capture_R=p.capture_R.tolist(),input_cutoff=tick)
 with h5py.File(PROJECT/m['source']) as f:
  rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][tick],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in f['cameras']};obs=Obs(q=x['q'][tick],rgb=rgb,instruction='')
  with (SP/f'{method}_{cid}_{tick}_first_local.log').open('w') as log,contextlib.redirect_stdout(log):out=p.act(obs)[0]
 result=dict(method=method,card=cid,tick=tick,candidate_hash=candidate_hash(directory),legal_inputs_only=True,ACT_calls=0,state_before=before,command=out.tolist(),original_command=x['a'][tick].tolist(),difference_from_original_rad=float(np.max(abs(out-x['a'][tick]))),center_after=None if p.C is None else p.C.tolist(),goal_after=None if p.goal is None else p.goal.tolist(),scope='local actual first_ball.Policy using restored logged route/observation/integrator state and current JPEG RGB/q; no future input; independent samples, not continuation after a hypothetical earlier fork')
 write(SP/f'{method}_{cid}_{tick}_first_local.json',result);print(method,cid,tick,result['difference_from_original_rad'],flush=True)
if __name__=='__main__':main(*sys.argv[1:])
