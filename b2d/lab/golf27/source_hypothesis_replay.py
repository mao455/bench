"""Recorded detector-hypothesis interface replay; no reconstructed RGB or dynamics."""
import sys,os,copy
import numpy as np
from b2d.lab.core import *
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import events
from .state import SP

def replay(cid):
 path=PROJECT/'research/work/golf27/B/rep1/precontact_source_v1';sys.path.insert(0,str(path));os.chdir(PROJECT/'data/Bench2Dex')
 import first_ball
 from source_domain import choose,hand_gap
 from vision import BASE_R,BASE_T
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]);support={e['tick']:e for e in ev if e['skill_event']=='attempt27_supported_source'};logs={e['tick']:e for e in lines(run/'audit/attempt27_layers.jsonl')};spec=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');layout=JointLayout.from_dict(spec);start=min(support);state=logs[start]['legal_controller_state_before_observe'];players=[first_ball.Policy(layout),first_ball.Policy(layout)];context={};gate=[]
 arrays={'C','B','goal','velocity','last_center','initial_center','lift_origin','held_local','start_R','cart_ref','cart_step','carry_local','capture_R','box_anchor','route_target','route_center','reclaim_C'}
 for p in players:
  for key,value in state.items():
   if key=='support_source':continue
   if key in arrays and value is not None:value=np.array(value)
   if key=='box_anchor_samples':value=[np.array(v) for v in value]
   setattr(p,key,copy.deepcopy(value))
  p.initial_q=np.array(logs[0]['q']);p.last_target=np.array(logs[start]['last_command'],np.float32);p.event=lambda *args,**kw:None;p.box_tracker.update=lambda *args:None
 class Adapter:
  def __init__(self,enabled):self.enabled=enabled
  def choose(self,p,obs,primary,alternatives):
   r=context['report'];result=primary
   if r.get('changed'):
    C=r.get('selected_center_m');result=None if C is None else dict(center=np.array(C),radius=p.radius,fill=1.,source=r.get('selected_source','recorded'))
   if self.enabled:
    cal=r.get('calibration',{});plane=cal.get('plane_corrected') if cal.get('available') else None
    result,g=choose(result,alternatives,plane,r.get('plane_age_ticks'),p.C,p.radius,hand_gap(p.routes.geometry,p.layout.names,obs.q,p.C,p.radius),BASE_R,BASE_T);gate.append(dict(tick=p.t-1,**g))
   return result,r
 players[0].support_source=Adapter(False);players[1].support_source=Adapter(True)
 first_ball.orange=lambda *args:copy.deepcopy(context['proposal']);first_ball.wrist_ball=lambda *args:None;first_ball.multiview=lambda *args:None
 rows=[];first=None
 for t in range(start,min(180,len(logs))):
  if t not in support:break
  e=logs[t];report=support[t];observations=report.get('observations',[]);context['report']=report
  context['proposal']=None if not observations else dict(center=np.array(observations[0]['center_m']),radius=.05,fill=1.,source='overhead_nominal')
  if len(observations)>1:break
  obs=Obs(q=np.array(e['q'],np.float32),rgb={k:None for k in ['cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right']},instruction='');outputs=[]
  for p in players:p.observe(obs);a=p.act(obs);p.last_target=a[0].copy();outputs.append(a[0])
  delta=float(np.max(abs(outputs[0]-outputs[1])));error=float(np.max(abs(outputs[0]-e['issued'])));rows.append(dict(tick=t,parent_reconstruction_error_rad=error,command_difference_rad=delta,child_reconstruction_error_rad=float(np.max(abs(outputs[1]-e['issued'])))))
  if delta>1e-5:
   first=dict(tick=t,difference_rad=delta,changed_joints=[layout.names[j] for j in np.flatnonzero(abs(outputs[0]-outputs[1])>1e-5)],parent_mode=players[0].mode,child_mode=players[1].mode,parent_center=players[0].C.tolist(),child_center=players[1].C.tolist());break
 out=dict(card=cid,first_command=first,first_source_change=next((g['tick'] for g in gate if g['changed']),None),checks=rows,source_checks=gate,maximum_parent_reconstruction_error_rad=max((v['parent_reconstruction_error_rad'] for v in rows),default=None),maximum_child_reconstruction_error_rad=max((v['child_reconstruction_error_rad'] for v in rows),default=None),ACT_calls=0,simulation_calls=0,scope='production first-ball suffix and source function with identical recorded detector hypotheses/q; raw detector outputs beyond an internal-state fork remain conditional and are not candidate closed-loop perception; stop at first issued fork')
 write(SP/'replays'/f'{cid}_source_hypotheses.json',out);print({k:v for k,v in out.items() if k not in ['checks','source_checks']},flush=True)
if __name__=='__main__':replay(sys.argv[1])
