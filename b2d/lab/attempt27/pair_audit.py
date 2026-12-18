"""Pair comparability from actual RGB, q, commands and physical event timing."""
import sys,cv2,h5py,numpy as np
from b2d.lab.core import LAB,read,write
from b2d.lab.reach27.geometry import events
from .state import SP

def first(v,threshold):
 a=np.flatnonzero(v>threshold);return None if not len(a) else int(a[0])

def pair(a,b,branch_tick=None):
 ca=read(SP/'cards'/f'{a}.json');cb=read(SP/'cards'/f'{b}.json');ra=LAB/'runs'/ca['run_id'];rb=LAB/'runs'/cb['run_id'];ea=events(ra,ca['episodes'][0]);eb=events(rb,cb['episodes'][0]);triggers=[e for e in eb if e['skill_event']=='attempt27_surface_contract' and e.get('changed')]
 if branch_tick is None:branch_tick=triggers[0]['tick'] if triggers else 400
 with h5py.File(next((ra/'recordings').rglob('*.hdf5'))) as fa,h5py.File(next((rb/'recordings').rglob('*.hdf5'))) as fb:
  n=min(len(fa['robot/qpos']),len(fb['robot/qpos']));q=np.max(abs(fa['robot/qpos'][:n]-fb['robot/qpos'][:n]),axis=1);cmd=np.max(abs(fa['action/commanded'][:n]-fb['action/commanded'][:n]),axis=1);images=[]
  for t in sorted(set([0,1,10,50,100,max(0,min(n-1,branch_tick-1))])):
   if t>=n:continue
   row=dict(tick=t,cameras={})
   for name in fa['cameras']:
    ia=cv2.imdecode(fa[f'cameras/{name}/rgb'][t],cv2.IMREAD_COLOR);ib=cv2.imdecode(fb[f'cameras/{name}/rgb'][t],cv2.IMREAD_COLOR);d=abs(ia.astype(float)-ib.astype(float));row['cameras'][name]=dict(exactly_equal=bool(np.array_equal(ia,ib)),mean_abs_8bit=float(d.mean()),fraction_pixels_changed=float((d.max(2)>0).mean()))
   images.append(row)
  timing={}
  for name in ['handoff_to_ACT','choice27_preshape_trigger','choice27_preshape_release','tennis_action_owner_changed']:
   aa=[e['tick'] for e in ea if e['skill_event']==name];bb=[e['tick'] for e in eb if e['skill_event']==name];timing[name]=dict(a=aa,b=bb,within_two_ticks=bool(len(aa)==len(bb) and all(abs(x-y)<=2 for x,y in zip(aa,bb))))
  end=min(n,max(1,branch_tick));matches=bool(q[:end].max()<=.03 and cmd[:end].max()<=.03)
  out=dict(a=a,b=b,layout=ca['episodes'],n=n,comparison_window_end=branch_tick,first_command_difference_rad1e_7=first(cmd,1e-7),first_command_difference_rad003=first(cmd,.03),first_q_difference_rad003=first(q,.03),prefix_max_q_rad=float(q[:end].max()),prefix_max_command_rad=float(cmd[:end].max()),q_and_control_prefix_match=matches,image_samples=images,event_times=timing,attribution_scope='layout-only comparison' if not matches else 'q/command prefix within tolerance; exact image/history and branch timing still require inspection',no_postfork_parent_feedback_as_child=True)
 write(SP/f'{a}_{b}_prefix_review.json',out);print(a,b,out['first_command_difference_rad003'],out['first_q_difference_rad003'],out['prefix_max_q_rad'],out['attribution_scope']);return out
if __name__=='__main__':pair(*sys.argv[1:])
