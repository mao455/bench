"""Recheck all proposed mesh cavities without relying on signed BVH distances."""
import sys
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP
from .grasp_wrench_probe import support

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'))
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'))
    from robot import Robot
    from mesh_contact import audit_pose,local_meshes
    geometry=Geometry();robot=Robot(URDF);card=read(SP/'cards/G021.json');run=LAB/'runs'/card['run_id'];names=read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json')['active_joint_names'];base=dict(zip(names,lines(run/'audit/attempt27_layers.jsonl')[0]['q']));source=SP/'grasp_wrench_probe.json';rows=[]
    for i,old in enumerate(read(source)['rows']):
        plan=old['plan'];named=dict(base,**plan['closed_hand']);closed=audit_pose(geometry,robot,named,plan);opened=audit_pose(geometry,robot,dict(base,**plan['open_hand']),plan)
        contacts=[c['normal_local'] for c in closed['contacts'] if c['surface_gap_m']<=.0005 and not c['inner_collision']]
        gravity=support(contacts,plan['orientation'],plan['radius_m'],.3)
        endpoint_pass=not (closed['inner_penetrations'] or closed['internal_intersections'] or opened['inner_penetrations'] or opened['internal_intersections'])
        sweep=[]
        if endpoint_pass and gravity['feasible']:
            for alpha in np.linspace(0,1,17)[1:-1]:
                q=dict(base,**{k:(1-alpha)*plan['open_hand'][k]+alpha*v for k,v in plan['closed_hand'].items()});audit=audit_pose(geometry,robot,q,plan)
                sweep.append(dict(alpha=float(alpha),table_clearance_m=audit['table_clearance_m'],inner_penetrations=audit['inner_penetrations'],internal_intersections=audit['internal_intersections']))
        minimum=min([opened['table_clearance_m'],closed['table_clearance_m']]+[r['table_clearance_m'] for r in sweep]);passed=endpoint_pass and gravity['feasible'] and minimum>=.01 and not any(r['inner_penetrations'] or r['internal_intersections'] for r in sweep)
        rows.append(dict(index=i,style=old['style'],blend=old['blend'],plan_index=old['plan_index'],old_low_friction_accepted=bool(not old['self_collision_pairs'] and old['table_clearance_m']>=.01 and old['gravity_support']['0.3']['feasible']),endpoint_pass=endpoint_pass,closed=closed,opened=opened,gravity_support=gravity,sweep=sweep,sampled_clearance_m=minimum,accepted=bool(passed),plan=plan))
        if i%20==0:print(i,'accepted',sum(r['accepted'] for r in rows),flush=True)
    # Arm-pose invariance is a software geometry check, not an execution claim.
    plan=rows[0]['plan'];q=dict(base,**plan['closed_hand']);first=local_meshes(geometry,robot,q)
    for k in q:
        if k.startswith('R_'):q[k]+=.13
    second=local_meshes(geometry,robot,q);error=max(float(np.max(abs(a[1]-b[1]))) for a,b in zip(first,second))
    result=dict(source_sha256=sha(source),rows=rows,plans=len(rows),old_accepted=sum(r['old_low_friction_accepted'] for r in rows),accepted=sum(r['accepted'] for r in rows),old_accepted_inner_collision=sum(r['old_low_friction_accepted'] and bool(r['closed']['inner_penetrations']) for r in rows),palm_local_invariance_error_m=error,simulation_calls=0,scope='Explicit sphere/BVH collision, center/triangle closest point and nonadjacent intra-hand intersections; closure17samples is not continuous or dynamic certification')
    write(SP/'mesh_contact_audit.json',result);print({k:v for k,v in result.items() if k!='rows'},flush=True)

if __name__=='__main__':main()
