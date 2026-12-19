"""Actual candidate planning/first-command boundary on recorded legal inputs."""
import sys,copy
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP,candidate_hash


def main():
    root=PROJECT/'research/work/golf27/B/rep1/mesh_cartesian_v1';sys.path.insert(0,str(root))
    from robot import Robot
    from cartesian_route import transform
    from cartesian_skill import Segment as Candidate
    from mesh_skill import Segment as Reference
    geometry=Geometry();robot=Robot(URDF);grasp=read(root/'mesh_nominal_grasps.json')['plans'][0];rows=[]
    for cid in ['G035','G038','G039','G040']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]);entry=next(e for e in ev if e.get('selected_route'));original=entry['selected_route'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));route,report=transform(original,robot,geometry,layout,1190-entry['tick'],20.);row=dict(card=cid,admission=report,route=route,first_command=None)
        if report['accepted']:
            first_index=next(i for i,(a,b) in enumerate(zip(original['waypoints'],route['waypoints'])) if np.max(abs(np.array(a['q'])-b['q']))>1e-7 or b.get('cartesian_nodes'));first_stage=route['waypoints'][first_index]['name'];t=next(e['tick'] for e in ev if e['skill_event']=='mesh27_control' and e['stage']==first_stage);layer=next(e for e in lines(run/'audit/attempt27_layers.jsonl') if e['tick']==t);p=SimpleNamespace(t=t+1,layout=layout,last_target=np.array(layer['last_command']),robot=robot,routes=SimpleNamespace(geometry=geometry));obs=SimpleNamespace(q=np.array(layer['q']));out=[]
            for cls,plan in [(Reference,original),(Candidate,route)]:
                skill=cls(copy.deepcopy(plan),entry['tick'],grasp);skill.index=first_index;skill.total_age=t-entry['tick'];target,control=skill.step(p,obs);out.append((target,control))
            source_error=float(np.max(abs(out[0][0]-layer['issued'])));difference=float(np.max(abs(out[1][0]-out[0][0])));row['first_command']=dict(tick=t,difference_rad=difference,parent_reconstruction_error_rad=source_error,reference_report=out[0][1],candidate_report=out[1][1],changed_joints=[layout.names[i] for i in np.flatnonzero(abs(out[1][0]-out[0][0])>1e-7)],reference_command=out[0][0].tolist(),candidate_command=out[1][0].tolist())
        rows.append(row);print(cid,'accepted',report['accepted'],report['reason'],'first',None if row['first_command'] is None else {k:row['first_command'][k] for k in ['tick','difference_rad','parent_reconstruction_error_rad']},flush=True)
    write(SP/'cartesian_probe.json',dict(rows=rows,candidate_sha256=candidate_hash(root),ACT_calls=0,simulation_calls=0,scope='production transform and first protected approach command on identical legal q/command history; planned Cartesian geometry is not realized motion; original images are not replayed because this decision receives the previously observed frozen route'))

if __name__=='__main__':main()
