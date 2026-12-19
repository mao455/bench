"""Replay the complete modified shape/reference/thumb suffix on one input prefix."""
import sys,numpy as np
from types import SimpleNamespace
from b2d.lab.core import *
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP

def main(cid='G020'):
 path=PROJECT/'research/work/golf27/B/rep1/thumb_reentry_v1';sys.path.insert(0,str(path));from preshape import Preshape as Reentry
 from one_shot_shape import Preshape as Original
 from reference_domain import admit as reference
 from grasp_thumb import solve,admit
 from robot import Robot
 robot=Robot(URDF);g=Geometry();prior=read(path/'capture_prior.json');c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));shapes=[Original(),Reentry()];planned=[None,None];last_plan=[None,None];rows=[];first=None;previous=None
 for e in lines(run/'audit/attempt27_layers.jsonl'):
  t=e['tick'];oldq=previous;previous=np.array(e['q']);raw=e['clipped_proposal'];state=e['legal_controller_state_before_observe'];nom=next((x['command'] for x in e['layers'] if x['layer']=='preshape_parent.Policy'),None)
  if t<400 or raw is None or nom is None or state.get('owned') or not state.get('bridge_done'):continue
  p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=g),robot=robot,t=t+1,last_target=np.array(e['last_command'],np.float32),B=state.get('B'),event=lambda *a,**kw:None);obs=Obs(q=np.array(e['q'],np.float32),rgb={},instruction='');out=[]
  for k,shape in enumerate(shapes):
   a=shape.step(p,obs,np.array(nom),np.array(raw)).astype(np.float32);a,_=reference(p,obs,a.astype(float),oldq,True);a=a.astype(np.float32)
   if shape.started and not shape.finished:
    if last_plan[k] is None or p.t-last_plan[k]>=5:planned[k],_=solve(robot,layout,np.array(raw),prior['held_center_local_m'],prior['radius_m']);last_plan[k]=p.t
    a,_=admit(p,obs,a.astype(float),planned[k]);a=a.astype(np.float32)
   out.append(a)
  delta=float(np.max(abs(out[1]-out[0])));err=float(np.max(abs(out[0]-e['issued'])));rows.append(dict(tick=t,parent_reconstruction_error_rad=err,difference_rad=delta))
  if delta>1e-7:first=dict(tick=t,difference_rad=delta,changed_joints=[layout.names[i] for i in np.flatnonzero(abs(out[1]-out[0])>1e-7)]);break
 r=read(SP/'records'/f'golf27_{cid}.json');f=r['joint60_data']['first_formal'];result=dict(card=cid,checks=rows,first_command=first,parent_reconstruction_max_rad=max(v['parent_reconstruction_error_rad'] for v in rows),lead_physics_steps=None if first is None or f is None else f['physics_step']-3*first['tick'],simulation_calls=0,ACT_calls=0,scope='complete modified production suffix, shared recorded pre-shape proposal/current q/history; no detector or network rerun and no candidate dynamics');write(SP/'composed_suffix_replay.json',result);print({k:v for k,v in result.items() if k!='checks'})
if __name__=='__main__':main()
