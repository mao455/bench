"""Offline onset context, including numerical crossings hidden by 20Hz sampling."""
import sys,numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,read,write,lines
from b2d.lab.reach27.geometry import Geometry
from .signals import SP,card_source,extract,BR,BT
from .physics_compliance import audit

def box_vertices():
 from pxr import Usd,UsdGeom
 asset=PROJECT/'data/dex2bench_dataset/Objects/154_wooden_box/usd_decomposition_linux/base0.usd';s=Usd.Stage.Open(str(asset));cache=UsdGeom.XformCache();out=[]
 for prim in s.Traverse():
  if prim.GetTypeName()=='Mesh' and prim.GetAttribute('physics:collisionEnabled').Get():
   pts=np.asarray(UsdGeom.Mesh(prim).GetPointsAttr().Get());M=np.asarray(cache.GetLocalToWorldTransform(prim));out.append((np.c_[pts,np.ones(len(pts))]@M)[:,:3]*.15)
 return np.concatenate(out)

def main(cid,study='attempt27'):
 c,r=card_source(cid,study);x,m=extract(r,c['episodes'][0]);phys=audit(r,c['episodes'][0]);g=Geometry();v=box_vertices();blo,bhi=v.min(0),v.max(0);bits=np.array([[i,j,k] for i in [0,1] for j in [0,1] for k in [0,1]]);table=m['sample']['spatial']['table_height']['height_offset_m'];layout=read(r/f'audit/layout_episode_{m["episode"]:06d}.json');rows=[]
 for source in phys['joints']:
  t=source['first_step']//3;side=source['joint'].split('_')[0];s=0 if side=='right' else 1;j=m['names'].index(source['joint']);poses=g.poses(dict(zip(m['names'],map(float,x['q'][t]))));pts=[]
  for i,n in enumerate(g.names):
   if n.startswith(side+'_finger'):
    corners=g.bounds[i,0]+bits*(g.bounds[i,1]-g.bounds[i,0]);pts.append(corners@poses[n][:3,:3].T+poses[n][:3,3])
  pts=np.concatenate(pts)@BR.T+BT;bp=x['boxpose'][t];local=(pts-bp[:3])@Rotation.from_quat(bp[3:]).as_matrix();hlo,hhi=local.min(0),local.max(0);gap=float(np.linalg.norm(np.maximum(np.maximum(blo-hhi,hlo-bhi),0)))
  ballgap=float(x['gap'][t,:,s].min());supportgap=float(x['finger_min'][t,s,2]-table);cmd=x['a'][max(0,t-10):t+1,j];stop=float(np.min(np.minimum(cmd-layout['lower'][j],layout['upper'][j]-cmd)))
  clear=bool(gap>.03 and ballgap>.03 and supportgap>.03)
  rows.append(dict(joint=source['joint'],first_step=source['first_step'],precommand_tick=t,peak_excess_rad=source['peak_excess_rad'],table_clearance_lower_bound_m=supportgap,all_ball_gap_lower_bound_m=ballgap,box_AABB_separation_lower_bound_m=gap,preceding_command_stop_margin_rad=stop,nominal_task_contacts_far=clear,near_stop_command=stop<.001,kind='near_stop_without_nominal_task_contact' if clear and stop<.001 else 'external_contact_or_tracking_unresolved',scope='offline nominal geometric exclusion, not native force/contact proof; other clutter and articulated inertial effects remain unresolved'))
 result=dict(card=cid,run=r.name,layout=m['episode'],rows=rows,full_measured_joint_status=phys['status'],interpretation='do not merge tiny free-approach crossings with later large contact-associated excursions')
 write(SP/f'{cid}_joint_onset_context.json',result);print(cid,[(a['joint'],a['precommand_tick'],a['kind'],round(a['box_AABB_separation_lower_bound_m'],3)) for a in rows[:8]],flush=True);return result

def choose(contexts):
 examples=[dict(card=c['card'],joint=r['joint'],step=r['first_step']) for c in contexts for r in c['rows'] if r['nominal_task_contacts_far'] and r['near_stop_command']]
 return dict(surface_only_explanation_sufficient=not examples,counterexamples=examples,next_experiment='interior_joint_setpoint_with_same_parent_arm_control' if examples else 'inspect_surface_or_contact_model',not_deployment_qualification=True)
if __name__=='__main__':
 contexts=[main(cid) for cid in sys.argv[1:]];write(SP/'joint_context_choice.json',choose(contexts))
