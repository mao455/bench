"""Same legal input and finite solver budget; compare actual first-grasp ordering."""
import sys,time,itertools
import numpy as np,h5py
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,read,write
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import events,URDF
from .signals import SP,card_source

def search(route,q,arm,lo,hi,C,B,prior,order,cap=21,seconds=25,solver_cap=49):
 start=time.monotonic();seed=np.array([q[n] for n in arm]);original=np.array(prior['orientation']);local=np.array(prior['held_visual_center']);away=C[:2]-B[:2];old=-original@local;base=np.arctan2(away[1],away[0])-np.arctan2(old[1],old[0]);yaws=[0,np.pi/6,-np.pi/6,np.pi/3,-np.pi/3,np.pi/2,-np.pi/2,2*np.pi/3,-2*np.pi/3,5*np.pi/6,-5*np.pi/6,np.pi];seeds=[seed.copy()]
 for flip in [-1,1]:
  s=seed.copy();s[3]+=flip*np.pi;s[4]*=-1;s[5]+=flip*np.pi;seeds.append(s)
 for elbow,wrist in itertools.product([-1,1],repeat=2):
  s=seed.copy();s[1]+=elbow*.9;s[2]*=-1;s[3]+=wrist*1.6;s[4]=-s[4];seeds.append(s)
 schedule=list(itertools.product(range(len(yaws)),range(len(seeds)))) if order=='original' else [(i,j) for j in range(len(seeds)) for i in range(len(yaws))]
 candidates=[];valid=[];solver_calls=0
 for yi,si in schedule[:cap]:
  if time.monotonic()-start>=seconds or solver_calls>=solver_cap:break
  R=Rotation.from_euler('z',base+yaws[yi]).as_matrix()@original;offset=-R@local+[0,0,-.01];capture=C+offset;approach=capture+[0,0,.3];x=route.solve(q,arm,seeds[si],approach,R,lo,hi);solver_calls+=1;rec=dict(yaw_offset_rad=yaws[yi],seed=si,status='finite_solver_not_found')
  if x is not None:
   rec['status']='approach_path_blocked'
   if route.segment(q,arm,seed,x):
    chain=[x];qq=q.copy();prev=x;transport=B-R@local;transport[2]=max(B[2]+.25,transport[2]+.09);pts=[capture,capture+[0,0,.07],np.r_[capture[:2],max(capture[2]+.07,B[2]+.23)],transport];rec['status']='complete_nominal_route'
    for i,point in enumerate(pts):
     if i>=1:qq.update(prior['closed_hand'])
     if solver_calls>=solver_cap:rec.update(status='solver_call_budget_exhausted',stage=i);break
     v=route.solve(qq,arm,prev,point,R,lo,hi);solver_calls+=1
     if v is None:rec.update(status='downstream_finite_solver_not_found',stage=i);break
     if not route.segment(qq,arm,prev,v):rec.update(status='downstream_path_blocked',stage=i,blocking=route.last_reject);break
     chain.append(v);prev=v
    if rec['status']=='complete_nominal_route':
     cost=float(sum(np.max(np.abs(b-a)) for a,b in zip([seed]+chain,chain)));margin=float(min(np.min(np.asarray(chain)-lo),np.min(hi-np.asarray(chain))))
     rec.update(cost_rad=cost,limit_margin_rad=margin,chain=[v.tolist() for v in chain],R=R.tolist());valid.append(rec.copy())
  candidates.append(rec)
 # Original stopping rule selects within the first successful yaw family.
 eligible=valid if order!='original' or not valid else [v for v in valid if v['yaw_offset_rad']==valid[0]['yaw_offset_rad']]
 selected=min(eligible,key=lambda v:v['cost_rad']) if eligible else None
 return dict(order=order,candidate_cap=cap,wall_cap_s=seconds,candidates=candidates,selected=selected,solver_calls=solver_calls,solver_cap=solver_cap,spent_s=time.monotonic()-start,termination='wall_timeout' if time.monotonic()-start>=seconds else 'finite_candidate_budget',infeasibility_claim=False)

def main():
 src=PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r';sys.path.insert(0,str(src));from routes import Routes;from robot import Robot
 c,r=card_source('C035');ev=events(r,1830);d=next(e for e in ev if e['tick']==6 and e['skill_event']=='decision');l=JointLayout.from_dict(read(r/'audit/layout_episode_001830.json'));arm=l.groups['right_arm'];ai=[l.names.index(n) for n in arm]
 with h5py.File(next((r/'recordings').rglob('*.hdf5'))) as f:q=dict(zip(l.names,map(float,f['robot/qpos'][6])))
 prior=read(src/'prior.json');C=np.array(d['center']);B=np.array(d['box']);route=Routes(Robot(URDF),URDF);rows=[]
 for label,delta in [('original_input',[0,0,0]),('x_plus_10mm',[.01,0,0]),('x_minus_10mm',[-.01,0,0]),('y_plus_10mm',[0,.01,0]),('y_minus_10mm',[0,-.01,0]),('z_plus_10mm',[0,0,.01]),('z_minus_10mm',[0,0,-.01])]:
  for order in ['original','cross_direction']:
   result=search(route,q,arm,l.lower[ai],l.upper[ai],C+delta,B,prior,order);rows.append(dict(input=label,**result));best=result['selected'];print(label,order,'selected',None if best is None else (best['yaw_offset_rad'],best['seed'],best['cost_rad']),'calls',result['solver_calls'],flush=True)
 write(SP/'C035_first_grasp_equal_solver_budget.json',dict(rows=rows,source='original tick6 legal estimated center/box and measured q; same21-candidate ceiling,49 solver calls,90 nfev per call and25s cap each',limitations=['finite IK failure is not physical infeasibility','both methods obey49 solve-call ceiling; actual nfev varies and no global optimality is claimed','10mm perturbations are sensitivity probes, not a certified domain','table collision and actual tracking still need independent checks','original comparison evaluates unused budget while preserving original first-successful-yaw choice']))
if __name__=='__main__':main()
