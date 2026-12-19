"""Replay the same proposed thumb posture function used by the candidate."""
import sys,numpy as np
from types import SimpleNamespace
from b2d.lab.core import *
from b2d.lab.reach27.geometry import URDF,events
from .state import SP

def main():
 p=PROJECT/'research/work/golf27/B/rep1/thumb_opposition_v1';sys.path.insert(0,str(p));from robot import Robot
 from routes import Routes
 from grasp_thumb import solve,admit
 robot=Robot(URDF);routes=Routes(robot,URDF);prior=read(p/'capture_prior.json');rows=[]
 for cid in ['G005','G007','G009','G010','G013','G014','G015']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];spec=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');layout=SimpleNamespace(names=spec['active_joint_names'],lower=np.array(spec['lower']),upper=np.array(spec['upper']));ls={e['tick']:e for e in lines(run/'audit/attempt27_layers.jsonl')};rec=read(SP/'records'/f'golf27_{cid}.json');fault=rec['joint60_data']['first_formal'];results=[];shape={e['tick']:e for e in events(run,c['episodes'][0]) if e['skill_event']=='choice27_preshape_command'}
  for t in range(400,min(460,len(ls)),5):
   e=ls[t];nominal=np.array(e['issued']);state=SimpleNamespace(robot=robot,routes=routes,layout=layout,last_target=np.array(ls[t-1]['issued']));planned,report=solve(robot,layout,np.array(shape[t]['raw_ACT_proposal']),prior['held_center_local_m'],prior['radius_m']);target,accept=admit(state,SimpleNamespace(q=np.array(e['q'])),nominal,planned);changed=float(np.max(abs(target-nominal)));results.append(dict(tick=t,plan=report,admission=accept,changed_rad=changed,before_first_formal=None if fault is None else 3*t+6<fault['physics_step']))
  rows.append(dict(card=cid,first_fault=fault,results=results));print(cid,[(r['tick'],round(r['plan']['residual_m']*1000,1),r['admission']['accepted'],round(r['changed_rad'],3),r['before_first_formal']) for r in results],flush=True)
 write(SP/'thumb_opposition_replay.json',dict(rows=rows,simulation_calls=0,scope='same legal input command changes; physical effect untested; plans from legal current command, no truth'))
if __name__=='__main__':main()
