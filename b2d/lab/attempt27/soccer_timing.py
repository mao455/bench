"""Measured bilateral timing and actual control-owner evidence for the known case."""
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import Counter
from b2d.lab.core import read,write
from b2d.lab.reach27.geometry import events
from .signals import SP,card_source,extract,blocks

def main():
 c,r=card_source('C035');x,m=extract(r,c['episodes'][0]);ev=events(r,c['episodes'][0]);names=m['names'];P=x['palm'][:,:,:3,3];obj=2;C=x['C'][:,obj];out=[];fig,ax=plt.subplots(4,1,figsize=(14,12),sharex=True)
 for side,s in [('right',0),('left',1)]:
  indices=[names.index(f'{side}_finger{k}_joint1') for k in range(2,6)];q=x['q'][:,indices].mean(1);command=x['a'][:,indices].mean(1)
  ax[0].plot(q,label=side+' measured mean proximal');ax[0].plot(command,'--',label=side+' issued mean proximal',alpha=.7)
  ax[1].plot((P[:,s,2]-C[:,2])*1000,label=side+' palm minus ball z');ax[2].plot(x['gap'][:,obj,s]*1000,label=side+' nominal finger/sphere gap')
 ax[3].plot(np.r_[0,np.linalg.norm(np.diff(C,axis=0),axis=1)*20],label='sphere speed')
 ax[3].plot(np.r_[0,np.linalg.norm(np.diff(P[:,0],axis=0),axis=1)*20],label='right palm speed');ax[3].plot(np.r_[0,np.linalg.norm(np.diff(P[:,1],axis=0),axis=1)*20],label='left palm speed')
 for a,b in [(534,586),(590,611),(619,637),(647,777)]:
  sides={}
  for side,s in [('right',0),('left',1)]:
   indices=[names.index(f'{side}_finger{k}_joint1') for k in range(2,6)];q=x['q'][a:b,indices].mean(1);command=x['a'][a:b,indices].mean(1);cq=blocks(np.r_[False,np.diff(q)>.01],2);cc=blocks(np.r_[False,np.diff(command)>.01],2);near=np.flatnonzero(x['gap'][a:b,obj,s]<.005)
   sides[side]=dict(possible_contact_lower_bound_tick=None if not len(near) else a+int(near[0]),measured_close_windows=[[a+u,a+v] for u,v in cq],issued_close_windows=[[a+u,a+v] for u,v in cc],minimum_gap_mm=float(x['gap'][a:b,obj,s].min()*1000),palm_height_relative_to_equator_range_mm=[float((P[a:b,s,2]-C[a:b,2]).min()*1000),float((P[a:b,s,2]-C[a:b,2]).max()*1000)])
  speed=np.r_[0,np.linalg.norm(np.diff(C[a:b],axis=0),axis=1)*20];moving=blocks(speed>.03,2);gap=np.linalg.norm(P[a:b,0]-P[a:b,1],axis=1);k=a+int(gap.argmin());control=[e for e in ev if a<=e['tick']<b and e['skill_event']=='ACT_measured_reference_choice'];sideeffects=[]
  for o in [0,1,3]:
   movement=float(np.max(np.linalg.norm(x['C'][a:b,o]-x['C'][a,o],axis=1)))
   if movement>.008:sideeffects.append(dict(object=o,max_displacement_m=movement))
  row=dict(object=m['object_order'][obj],start=a,end=b,entry_center_m=C[a].tolist(),exit_center_m=C[b-1].tolist(),sides=sides,first_sustained_object_motion=None if not moving else a+moving[0][0],minimum_palm_gap_tick=k,minimum_palm_gap_m=float(gap.min()),midpoint_error_at_minimum_m=float(np.linalg.norm((P[k,0]+P[k,1])/2-C[k])),object_lift_mm=float((C[a:b,2].max()-C[a,2])*1000),control_source='frozen_ACT with named projection/slew/measured-arm/path protections; no explicit preposition target',tracking_choices=dict(Counter(e['selected'] for e in control)),original_network_proposal=None,prediction=None,side_effects=sideeffects,remaining_ticks=1190-a,clip='media/C035_soccer_520_805.mp4',scope='20Hz issued/measured evidence, AABB distance only possible-contact bound, no force or causal attribution')
  out.append(row);print(a,b,'motion',row['first_sustained_object_motion'],'close',[(s,v['issued_close_windows'],v['measured_close_windows']) for s,v in sides.items()],row['tracking_choices'],flush=True)
  for axis in ax:axis.axvspan(a,b,alpha=.07,color='blue');axis.axvline(a,alpha=.2,color='black')
 for axis in ax:axis.legend(loc='upper left',ncol=3);axis.grid(alpha=.2);axis.set_xlim(520,790)
 ax[0].set_ylabel('rad');ax[1].set_ylabel('height / mm');ax[2].set_ylabel('gap / mm');ax[3].set_ylabel('m/s');ax[3].set_xlabel('20Hz pre-action tick; q matches physical poststep3t-1')
 fig.tight_layout();fig.savefig(SP/'C035_bilateral_command_motion_timeline.png',dpi=150);plt.close(fig);write(SP/'C035_attempt_event_rows.json',out)
if __name__=='__main__':main()
