"""Static shared-coordinate timelines from original measurements only."""
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.spatial.transform import Rotation
from b2d.lab.core import read,write,LAB
from .signals import SP,card_source,extract,blocks

def main():
 c,r=card_source('C035');x,m=extract(r,c['episodes'][0]);t=np.arange(m['n']);C=x['C'][:,2];P=x['palm'][:,:,:3,3];tips=x['tips'];table=m['sample']['spatial']['table_height']['height_offset_m'];f,axes=plt.subplots(5,1,figsize=(13,13),sharex=True)
 for j,axis in enumerate('xyz'):
  axes[0].plot(t,C[:,j]*1000,label='ball '+axis)
 axes[0].set_ylabel('soccer center / mm');axes[0].legend(ncol=3)
 axes[1].plot(t,np.linalg.norm(P[:,0]-P[:,1],axis=1)*1000,label='palm gap');axes[1].plot(t,np.linalg.norm((P[:,0]+P[:,1])/2-C,axis=1)*1000,label='palm midpoint error');axes[1].legend();axes[1].set_ylabel('distance / mm')
 for s,side in enumerate(['right','left']):
  axes[2].plot(t,x['gap'][:,2,s]*1000,label=side+' AABB/sphere gap lower bound')
  axes[3].plot(t,(x['finger_min'][:,s,2]-table)*1000,label=side+' min mesh AABB - table')
 axes[2].axhline(0,color='black',lw=.5);axes[2].set_ylabel('gap / mm');axes[2].legend()
 axes[3].axhline(0,color='black',lw=.5);axes[3].set_ylabel('height / mm');axes[3].legend()
 axes[4].plot(t,np.r_[0,np.linalg.norm(np.diff(C,axis=0),axis=1)*20],label='ball speed')
 for s,side in enumerate(['right','left']):axes[4].plot(t,np.r_[0,np.linalg.norm(np.diff(P[:,s],axis=0),axis=1)*20],label=side+' palm speed',alpha=.7)
 axes[4].legend();axes[4].set_ylabel('speed m/s');axes[4].set_xlabel('20Hz pre-action tick; seconds = tick / 20');axes[4].set_xlim(520,790)
 for ax in axes:
  ax.grid(alpha=.25)
  for k in [550,568,600,625,660,684,710]:ax.axvline(k,color='gray',alpha=.2)
 f.suptitle('C035 original trajectory; shared robot-base coordinates; no native force inference');f.tight_layout();f.savefig(SP/'media/C035_soccer_timeline.png',dpi=160);plt.close(f)
 R=x['boxrot'];rel=np.einsum('nij,kj->nik',R,R[0]);angles=Rotation.from_matrix(rel).as_euler('xyz',degrees=True);d=(x['box']-x['box'][0])*1000
 f,ax=plt.subplots(3,1,figsize=(13,8),sharex=True)
 for j,k in enumerate('xyz'):ax[0].plot(t,d[:,j],label=k)
 for j,k in enumerate(['roll','pitch','yaw']):ax[1].plot(t,angles[:,j],label=k)
 for o in range(4):ax[2].plot(t,x['C'][:,o,2]*1000,label=str(o+1))
 ax[0].set_ylabel('box translation mm');ax[1].set_ylabel('relative rotation deg');ax[2].set_ylabel('ball center height mm');ax[2].set_xlim(770,1000);ax[2].set_xlabel('20Hz pre-action tick')
 for a in ax:a.legend(ncol=4);a.grid(alpha=.25)
 f.suptitle('C035 box: rotation relative to initial pose (asset starts rotated 90 deg)');f.tight_layout();f.savefig(SP/'media/C035_box_timeline.png',dpi=160);plt.close(f)
 c2,r2=card_source('C036');y,my=extract(r2,c2['episodes'][0]);n=min(len(x['q']),len(y['q']));dq=np.max(np.abs(x['q'][:n]-y['q'][:n]),axis=1);da=np.max(np.abs(x['a'][:n]-y['a'][:n]),axis=1)
 def first(a,th):
  i=np.flatnonzero(a>th);return None if not len(i) else int(i[0])
 out=dict(first_q_difference_over003=first(dq,.03),first_command_difference_over003=first(da,.03),max_q_prefix400=float(dq[:400].max()),max_command_prefix400=float(da[:400].max()),known_candidate_override_tick=400,causal_scope='layout comparison only if initial prefix exceeds fixed tolerance',golf=[])
 for label,z in [('C035',x),('C036',y)]:
  ball=z['C'][:,1];p=z['palm'][:,0];local=np.einsum('nji,nj->ni',p[:,:3,:3],ball-p[:,:3,3]);speed=np.r_[0,np.linalg.norm(np.diff(local,axis=0),axis=1)*20]
  out['golf'].append(dict(card=label,rows=[dict(tick=k,center_m=ball[k].tolist(),local_m=local[k].tolist(),local_speed_m_s=float(speed[k]),gap_mm=float(z['gap'][k,1,0]*1000)) for k in range(430,506)]))
 write(SP/'C035_C036_first_fork.json',out);print({k:v for k,v in out.items() if k!='golf'})
 # Freeze a geometric cross-screen before computing it; no dynamic counterfactual.
 rule=dict(H1=[540,587],Hk=[650,711],B1_tick=539,Bk_tick=649,coordinate='robot base',align='closure progression, preserve measured left/right phase',encirclement='each side nominal finger AABB within 15mm of sphere for >=5 ticks with palms on opposite sides',support='at least one hand fingertip below center by >=10mm and above table-3mm',exit='screen only; no force, rolling or obstacle dynamics',uncertainty_m=.015,known_success_check='Hk/Bk must be admitted or criterion is invalid')
 write(SP/'cross_geometry_rule.json',rule)
 print('figures and cross-screen rule written')
if __name__=='__main__':main()
