"""Audit physical episodes without treating incidental proximity as a grasp.
This labels evidence and count intervals; it never supplies controller inputs.
"""
import numpy as np
from .attempts import segments
from .signals import blocks

def classify(x,m,rows,delivery_ticks,noise_scale=1.):
 out=[];names=m['names'];P=x['palm'][:,:,:3,3]
 for source in rows:
  r=dict(source);a,b=r['start'],r['end'];o=r['object_index'];side=0 if r['side']=='right' else 1;C=x['C'][a:b,o];gap=x['gap'][a:b,o,side];d=delivery_ticks[o]
  own_motion=float(np.max(np.linalg.norm(C-C[0],axis=1)));relative=np.einsum('nji,nj->ni',x['palm'][a:b,side,:3,:3],C-P[a:b,side]);stable=[]
  for j in range(max(0,len(C)-7)):
   high=float(np.min(C[j:j+8,2]-C[0,2]))>.03
   drift=float(np.max(np.linalg.norm(relative[j:j+8]-np.mean(relative[j:j+8],axis=0),axis=1)))
   if high and drift<.02:stable.append(a+j)
  competitors=[]
  for other in range(4):
   if other==o:continue
   closer=x['gap'][a:b,other,side]+.015*noise_scale<gap
   other_motion=float(np.max(np.linalg.norm(x['C'][a:b,other]-x['C'][a,other],axis=1)))
   competitors.append(dict(object=other,closer_fraction=float(closer.mean()),motion_m=other_motion))
  incidental=own_motion<.005*noise_scale and any(z['closer_fraction']>.7 and z['motion_m']>.01*noise_scale for z in competitors)
  post=d is not None and a>d
  touch_possible=bool(np.min(gap)<.01*noise_scale)
  close=[p for p in r['close_windows'] if p['kind']=='measured_closing']
  capture=bool(stable or (touch_possible and close and not incidental))
  label='post_delivery_interaction' if post else 'incidental_proximity' if incidental else 'capture_attempt' if capture else 'prior_sweep_or_undetermined_entry'
  r.update(attribution=label,countable=bool(capture and not post),uncertain=label=='prior_sweep_or_undetermined_entry',controlled_relative_lift_ticks=stable,competitors=competitors,maximum_object_motion_m=own_motion,release_or_reset_basis='original measured distance/recession hysteresis; small corrections inside episode stay together',intent='not inferred from appearance',observation_class='measured q/object motion; nominal hand/sphere geometry',controller_source=None,prediction=None,next_entry=dict(center_m=r['exit_center_m'],speed_m_s=r['exit_speed_m_s']),allowable_count=(0 if post or incidental else 1),remaining_ticks=1190-a)
  out.append(r)
 return out

def audit(x,m,delivery_ticks):
 variants={str(s):classify(x,m,segments(x,m,s),delivery_ticks,s) for s in [.8,1.,1.2]};counts={};stages=[]
 for scale,rows in variants.items():counts[scale]=[[sum(r['object_index']==o and r['countable'] for r in rows),sum(r['object_index']==o and (r['countable'] or r['uncertain']) for r in rows)] for o in range(4)]
 for o in range(4):
  lo=min(c[o][0] for c in counts.values());hi=max(c[o][1] for c in counts.values());d=delivery_ticks[o];prior=0 if o==0 else delivery_ticks[o-1];reached=prior is not None
  outcome='not_reached' if not reached else 'not_attempted' if hi==0 else 'unknown' if lo!=hi else 'one_attempt_success' if d is not None and lo==1 else 'multiple_attempt_success' if d is not None else 'always_failed' if m['n']>=1190 else 'censored_unknown'
  stages.append(dict(object=o,reached_in_order=reached,delivery_tick=d,attempt_count_interval=[lo,hi],status=outcome,screen_first_capture_success=None if lo!=hi or hi==0 else bool(d is not None and lo==1)))
 return dict(rows=variants['1.0'],stages=stages,count_sensitivity=counts,scope='strictly provisional until multiview review; geometric overlap is not native contact, ambiguous sweeps remain in upper count bound; post-delivery work excluded from initial-capture denominator')
