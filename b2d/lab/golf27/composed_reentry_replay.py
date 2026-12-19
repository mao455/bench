"""Actual original/candidate shape classes, same legal inputs, stop at first fork."""
import sys
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import *
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP

def main():
 path=PROJECT/'research/work/golf27/B/rep1/thumb_reentry_v1';sys.path.insert(0,str(path));from preshape import Preshape as Child
 from one_shot_shape import Preshape as Parent
 from robot import Robot
 G=Geometry();robot=Robot(URDF);out=[]
 for cid in ['G007','G014','G016','G017','G019','G020']:
  rp=SP/'records'/f'golf27_{cid}.json'
  if not rp.exists():continue
  r=read(rp);c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));parent=Parent();child=Child();first=None;errors=[];checks=0
  for e in lines(run/'audit/attempt27_layers.jsonl'):
   state=e['legal_controller_state_before_observe'];t=e['tick'];raw=e['clipped_proposal'];nom=next((x['command'] for x in e['layers'] if x['layer']=='preshape_parent.Policy'),None);actual=next((x['command'] for x in e['layers'] if x['layer']=='reference_base.Policy'),None)
   if t<400 or raw is None or nom is None or state.get('owned') or state.get('downstream_stopped') or not state.get('bridge_done'):continue
   p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=G),robot=robot,t=t+1,last_target=np.array(e['last_command']),B=state.get('B'),event=lambda *a,**kw:None);obs=Obs(q=np.array(e['q']),rgb={},instruction='');base=parent.step(p,obs,np.array(nom),np.array(raw));candidate=child.step(p,obs,np.array(nom),np.array(raw));checks+=1
   if actual is not None:errors.append(float(max(abs(base-actual))))
   delta=float(max(abs(candidate-base)))
   if delta>1e-7:first=dict(tick=t,delta_rad=delta,reentry_cycle=child.reentries,changed_joints=[layout.names[i] for i in np.flatnonzero(abs(candidate-base)>1e-7)]);break
  f=r['joint60_data']['first_formal'];row=dict(card=cid,checks=checks,first_command=first,parent_reconstruction_max_rad=max(errors,default=None),lead_physics_steps=None if first is None or f is None else f['physics_step']-3*first['tick'],actual_class=True,extra_ACT_calls=0,scope='first fork on recorded legal q/ACT output/history; no candidate dynamics');out.append(row)
 write(SP/'composed_reentry_replay.json',dict(records=out));print(out)
if __name__=='__main__':main()
