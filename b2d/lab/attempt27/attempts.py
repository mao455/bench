"""Segment measured physical approaches independently of controller phase labels.

This is a conservative screen, not a contact oracle. Count intervals remain
unknown when changing the predeclared distance/noise bands changes the count.
"""
import numpy as np
from .signals import blocks

def segments(x,m,scale=1.):
 n=len(x['q']);rows=[];names=m['names']
 for obj in range(4):
  C=x['C'][:,obj];gap=x['gap'][:,obj];palm=x['palm'][:,:,:3,3]
  dist=np.linalg.norm(palm-C[:,None,:],axis=2)
  hand=np.array([np.mean(x['q'][:,[names.index(f'{s}_finger{k}_joint1') for k in range(2,6)]],axis=1) for s in ['right','left']]).T
  near=gap.min(1)<.035*scale;both=gap.max(1)<.045*scale
  speed=np.r_[0,np.linalg.norm(np.diff(C,axis=0),axis=1)*20]
  active=False;start=0;far=0;was_both=False;last_both=None;prev_end=None
  for t in range(n):
   if not active and near[t]:active=True;start=max(0,t-5);far=0;was_both=False;last_both=None
   if not active:continue
   if both[t]:was_both=True;last_both=t
   # An actual withdrawal, not a small finger correction: distance and time
   # hysteresis, or both-hand enclosure released with both palms receding.
   away=(gap[t].min()>.075*scale)
   if was_both and last_both is not None and t-last_both>=5:
    lo=max(start,t-5);receded=np.min(dist[t]-dist[lo])>.025*scale
    away=away or (gap[t].max()>.105*scale and gap[t].min()>.018*scale and receded)
   far=far+1 if away else 0
   if far>=4 or t==n-1:
    end=t-3 if far>=4 else t+1
    if end-start>=5:
     z=C[start:end,2];lift=float(z.max()-C[start,2]);dv=float(np.linalg.norm(C[end-1]-C[start]));h=hand[start:end];side=int(np.argmin(np.median(gap[start:end],axis=0)))
     close=blocks(np.r_[False,np.diff(h[:,side])>.012*scale],2)
     catch=bool(lift>.03 and any(b-a>=8 for a,b in blocks(z>C[start,2]+.03)))
     support_drop=bool(catch and C[end-1,2]<z.max()-.06 and C[end-1,2]<C[start,2]+.04)
     phases=[]
     for a,b in blocks(speed[start:end]>.03,2):phases.append(dict(kind='object_motion',start=start+a,end=start+b))
     for a,b in close:phases.append(dict(kind='measured_closing',start=start+a,end=start+b))
     rows.append(dict(object=m['object_order'][obj],object_index=obj,start=start,end=end,side=['right','left'][side],bilateral_encirclement=was_both,first_bilateral=None if not np.any(both[start:end]) else start+int(np.flatnonzero(both[start:end])[0]),close_windows=phases,lift_mm=lift*1000,displacement_mm=dv*1000,controlled_lift_screen=catch,lost_after_lift_screen=support_drop,entry_center_m=C[start].tolist(),exit_center_m=C[end-1].tolist(),entry_speed_m_s=float(speed[start]),exit_speed_m_s=float(speed[end-1]),remaining_ticks=1190-start,min_gap_mm=float(gap[start:end].min()*1000),first_start_after_previous_gap=None if prev_end is None else start-prev_end,classification='lift_then_loss' if support_drop else 'lift' if catch else 'contact_or_sweep_without_lift' if dv>.008 else 'approach_without_lift',contact_certainty='nominal geometry and motion only; native contacts unknown'))
     prev_end=end
    active=False;was_both=False
 return rows

def audit(x,m):
 versions={str(s):segments(x,m,s) for s in [.8,1.,1.2]};counts={k:[sum(e['object_index']==o for e in v) for o in range(4)] for k,v in versions.items()}
 return dict(rows=versions['1.0'],count_by_scale=counts,count_intervals=[[min(c[o] for c in counts.values()),max(c[o] for c in counts.values())] for o in range(4)],thresholds=dict(entry_gap_m=.035,release_gap_m=.075,release_duration_ticks=4,bilateral_gap_m=.045,bilateral_release_gap_m=.105,recession_m=.025,uncertainty_perturbation=[.8,1.,1.2]),scope='physical approach episodes include prior sweeps; a count is provisional until multiview review; no controller phase input')
