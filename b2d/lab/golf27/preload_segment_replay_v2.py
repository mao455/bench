"""Production closing boundary on recorded legal inputs; no candidate dynamics."""
import sys,copy
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP,candidate_hash


def run(cid='G035'):
    root=PROJECT/'research/work/golf27/B/rep1/mesh_preload_v1';sys.path.insert(0,str(root));from robot import Robot
    from preload_route import transform
    from mesh_skill import Segment
    c=read(SP/'cards'/f'{cid}.json');directory=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(directory/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));ev=events(directory,c['episodes'][0]);entry=next(e for e in ev if e['skill_event']=='mesh27_domain' and e['status']=='nominal_route_available');original=entry['selected_route'];layers={e['tick']:e for e in lines(directory/'audit/attempt27_layers.jsonl')};controls=[e for e in ev if e['skill_event']=='mesh27_control'];start=next(e['tick'] for e in controls if e['stage']=='close');trial=next(e['tick'] for e in controls if e['stage']=='trial_lift');geometry=Geometry();robot=Robot(URDF);grasp=read(root/'mesh_nominal_grasps.json')['plans'][0];hand=read(root/'preload_hand.json')['hand'];changed,admission=transform(original,np.array(layers[entry['tick']]['q']),geometry,layout,hand,25.)
    rows=[]
    for t in range(start,trial):
        e=layers[t];p=SimpleNamespace(t=t+1,layout=layout,last_target=np.array(e['last_command']),robot=robot,routes=SimpleNamespace(geometry=geometry));obs=SimpleNamespace(q=np.array(e['q']));out=[]
        for route in [original,changed]:
            skill=Segment(copy.deepcopy(route),entry['tick'],grasp);skill.index=next(i for i,w in enumerate(route['waypoints']) if w['name']=='close');skill.age=t-start;skill.total_age=t-entry['tick'];skill.line_index=skill.index;skill.line_start=np.array(layers[start]['last_command']);direction=np.array(route['waypoints'][skill.index]['q'])-skill.line_start;skill.line_fraction=float(np.clip(np.dot(p.last_target-skill.line_start,direction)/max(1e-12,np.dot(direction,direction)),0.,1.));target,report=skill.step(p,obs);out.append((target,report))
        delta=out[1][0]-out[0][0];rows.append(dict(tick=t,parent_reconstruction_error_rad=float(np.max(abs(out[0][0]-e['issued']))),changed=bool(np.max(abs(delta))>1e-7),difference_rad=float(np.max(abs(delta))),changed_joints=[layout.names[i] for i in np.flatnonzero(abs(delta)>1e-7)],parent_command=out[0][0].tolist(),candidate_command=out[1][0].tolist(),parent_report=out[0][1],candidate_report=out[1][1]))
    first=next((r for r in rows if r['changed']),None);large=next((r for r in rows if r['difference_rad']>=.03),None);result=dict(kind='same_input_candidate_pair_closing_boundary',card=cid,candidate_sha256=candidate_hash(root),admission=admission,rows=rows,first_command=first,first_30mrad_command=large,maximum_parent_reconstruction_error_rad=max((r['parent_reconstruction_error_rad'] for r in rows),default=None),lead_to_trial_physics_steps=None if large is None else 3*(trial-large['tick']),trial_start_tick=trial,extra_ACT_calls=0,simulation_calls=0,recorded_route_sha256=sha(directory/'policy.log'),scope='actual new production route transform and path-following Segment.step on identical measured q/last command; current phase and checked line conditioned on recorded entry. Historical controller differs, so parent_reconstruction_error is diagnostic only; no full-parent or candidate-dynamics reconstruction claimed')
    write(SP/'preload_segment_replay_v2.json',result);print('admitted',admission['accepted'],'parent error',result['maximum_parent_reconstruction_error_rad'],'first',None if first is None else first['tick'],'30mrad',None if large is None else large['tick'],'lead',result['lead_to_trial_physics_steps'],flush=True);return result

if __name__=='__main__':run()
