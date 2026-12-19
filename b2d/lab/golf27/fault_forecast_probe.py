"""Pre-command finger-risk coverage; labels are joined only after chronological scan."""
import numpy as np
from b2d.lab.core import *
from .state import SP

def risk(names,lo,hi,q,previous,last):
 if previous is None or last is None:return []
 dq=np.asarray(q)-previous;q=np.asarray(q);last=np.asarray(last);lo=np.asarray(lo);hi=np.asarray(hi);out=[]
 for i,n in enumerate(names):
  if 'finger' not in n:continue
  lower=q[i]-lo[i];upper=hi[i]-q[i];sign=-1 if lower<upper else 1;gap=min(lower,upper);speed=sign*dq[i];forecast=gap-4*max(0.,speed);command_reserve=min(last[i]-lo[i],hi[i]-last[i]);passive=sign*(q[i]-last[i])>.08
  if gap>.0001 and forecast<.04 and speed>.005:
   out.append(dict(joint=n,margin_rad=float(gap),outward_rad_per_tick=float(speed),forecast_four_ticks_rad=float(forecast),last_command_margin_rad=float(command_reserve),large_outward_tracking_residual=bool(passive),interpretation='kinematic risk only, external contact is not identified'))
 return out

def main():
 results=[]
 for cid in ['G001','G002','G003','G004','G005']:
  path=SP/'records'/f'golf27_{cid}.json'
  if not path.exists():continue
  r=read(path);c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');previous=None;found=[]
  for e in lines(run/'audit/attempt27_layers.jsonl'):
   rr=risk(e['names'],layout['lower'],layout['upper'],e['q'],previous,e['last_command']);previous=np.array(e['q'])
   if rr:found.append(dict(tick=e['tick'],risks=rr,mode=e['legal_controller_state_before_observe'].get('mode')))
  f=r.get('joint60_data',{}).get('first_formal');same=[] if f is None else [e for e in found if any(x['joint']==f['joint'] for x in e['risks']) and 0<f['physics_step']-3*e['tick']<=60];result=dict(card=cid,first_fault=f,first_risk=None if not found else found[0],first_same_joint_risk=None if not same else same[0],lead_physics_steps=None if not same else f['physics_step']-3*same[0]['tick'],risk_ticks=len(found),passive_risk_ticks=sum(any(x['large_outward_tracking_residual'] for x in e['risks']) for e in found));results.append(result);print(cid,result)
 write(SP/'fault_forecast_probe.json',dict(records=results,offline_only=True,forecast_is_not_certified_dynamics=True))
if __name__=='__main__':main()
