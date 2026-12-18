"""C035 commanded/measured hand motion and box response; no force inference."""
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.spatial.transform import Rotation
from b2d.lab.core import read,write
from b2d.lab.reach27.geometry import Geometry,events
from .signals import SP,card_source,extract

def main():
 c,r=card_source('C035');x,m=extract(r,c['episodes'][0]);G=Geometry();t=np.arange(m['n']);command=np.empty((m['n'],2,3));P=x['palm'][:,:,:3,3];box=x['box'];start=790;end=min(966,m['n'])
 for tick in range(start,end):
  poses=G.poses(dict(zip(m['names'],map(float,x['a'][tick]))));command[tick]=[poses[side+'_palm_link'][:3,3] for side in ['right','left']]
 R=x['boxrot'];rel=np.einsum('nij,kj->nik',R,R[0]);angles=Rotation.from_matrix(rel).as_euler('xyz',degrees=True);corners=read(SP/'C035_box_bottom_corners.json');gap=np.array([v['corner_gaps_mm'] for v in corners['rows']]);delta=(box-box[0])*1000;relative=np.einsum('nji,nkj->nki',R,P-box[:,None,:]);rows=[];ev=events(r,m['episode'])
 for tick in range(start,end):
  local_events=[e for e in ev if e['tick']==tick];owner=[e.get('actor') for e in local_events if e.get('actor')]
  rows.append(dict(tick=tick,box_desired_displacement=None,reason='no explicit box-motion objective found in active controller branch',box_measured_displacement_mm=delta[tick].tolist(),box_relative_rpy_deg=angles[tick].tolist(),bottom_corner_gaps_mm=gap[tick].tolist(),commanded_palm_m=command[tick].tolist(),measured_palm_m=P[tick].tolist(),palm_in_current_box_frame_m=relative[tick].tolist(),ball_centers_m=x['C'][tick].tolist(),actor_declarations=owner,contact='unknown; relative motion is not native contact or force'))
 write(SP/'C035_box_command_measured_profile.json',dict(rows=rows,coordinate='fixed robot base shares vertical with table; box-relative coordinates explicitly separate',desired_box_target_available=False,scope='commanded palm FK is a robot target, never relabelled desired box motion; actual box pose from offline audit only'))
 f,axes=plt.subplots(6,1,figsize=(14,17),sharex=True);w=slice(start,end)
 for j,label in enumerate('xyz'):axes[0].plot(t[w],delta[w,j],label='box '+label)
 for j,label in enumerate(['roll','pitch','yaw']):axes[1].plot(t[w],angles[w,j],label=label)
 for j in range(4):axes[2].plot(t[w],gap[w,j],label=f'bottom corner{j+1}')
 for s,side in enumerate(['right','left']):
  axes[3].plot(t[w],(P[w,s,2]-P[start,s,2])*1000,label=side+' measured z');axes[3].plot(t[w],(command[w,s,2]-P[start,s,2])*1000,ls='--',label=side+' commanded palm z')
  axes[4].plot(t[w],np.linalg.norm(relative[w,s,:2],axis=1)*1000,label=side+' box-relative horizontal radius')
 for o in range(4):axes[5].plot(t[w],(x['C'][w,o,2]-box[w,2])*1000,label=f'ball{o+1} relative height')
 for a,label in zip(axes,['box displacement mm','relative angles deg','bottom gaps mm','hand vertical delta mm','hand / box radius mm','ball minus box-root z mm']):a.set_ylabel(label);a.legend(ncol=4);a.grid(alpha=.25)
 axes[-1].set_xlabel('20Hz pre-action tick');f.suptitle('C035: box response and commanded/measured hand motion; desired box target absent; no force inference');f.tight_layout();f.savefig(SP/'media/C035_box_full_profile.png',dpi=160);plt.close(f);print('box profile rows',len(rows))
if __name__=='__main__':main()
