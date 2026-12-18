"""Additional nominal grasp-route checks, separate from actual tracking success."""
import sys,numpy as np
from b2d.lab.core import PROJECT,read,write
from b2d.lab.reach27.geometry import Geometry
from .signals import SP,card_source,extract

def main():
 c,r=card_source('C035');x,m=extract(r,c['episodes'][0]);g=Geometry();prior=read(PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r/prior.json');names=m['names'];q0=dict(zip(names,map(float,x['q'][6])));arm=m['groups']['right_arm'];ai=[names.index(n) for n in arm];table=m['sample']['spatial']['table_height']['height_offset_m'];bits=np.array([[x,y,z] for x in [0,1] for y in [0,1] for z in [0,1]]);corners={name:g.bounds[i,0]+bits*(g.bounds[i,1]-g.bounds[i,0]) for i,name in enumerate(g.names) if name.startswith('right_finger')};out=[]
 for row in read(SP/'C035_first_grasp_equal_solver_budget.json')['rows']:
  chosen=row['selected']
  if chosen is None:out.append(dict(input=row['input'],order=row['order'],status='finite_solver_not_found'));continue
  chain=[np.array([q0[n] for n in arm])]+[np.asarray(v) for v in chosen['chain']];low=[];samples=0
  for stage,(a,b) in enumerate(zip(chain,chain[1:])):
   q=q0.copy();q.update(prior['open_hand'] if stage<2 else prior['closed_hand']);best=float('inf')
   for f in np.linspace(0,1,max(3,int(np.ceil(max(abs(b-a))/.03))+1)):
    q.update(zip(arm,a+f*(b-a)));poses=g.poses(q);z=min(float((v@poses[name][:3,:3].T+poses[name][:3,3])[:,2].min()) for name,v in corners.items());best=min(best,z-table);samples+=1
   low.append(best)
  wrists=[i for i,n in enumerate(arm) if 'wrist' in n];span=np.ptp(np.asarray(chain)[:,wrists],axis=0).tolist();out.append(dict(input=row['input'],order=row['order'],cost_rad=chosen['cost_rad'],minimum_joint_limit_margin_rad=chosen['limit_margin_rad'],wrist_joint_spans_rad=span,stage_finger_support_clearance_mm=[1000*v for v in low],samples=samples,transport_endpoint_q=chain[-1].tolist(),next_golf_entry='unknown until actual release, withdrawal, bridge, current RGB and time are observed',scope='nominal mesh AABB bounds and joint-linear route; hand closure transition simplified as original planner, not a native collision/force result'))
 write(SP/'C035_first_grasp_route_quality.json',dict(rows=out,decision='nominal lower joint-travel cost is insufficient to replace original successful family; neither route has demonstrated equivalent tracking/capture/downstream robustness under perturbations'))
 for r in out[:2]:print(r)
if __name__=='__main__':main()
