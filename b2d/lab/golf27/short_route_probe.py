"""Reconstruct unique logged input hypotheses, compare finite legal route searches."""
import sys,importlib.util,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP
from .reconstruct_cap import reconstruct


def main():
    root=PROJECT/'research/work/golf27/B/rep1/mesh_short_route_v1';old=PROJECT/'research/work/golf27/B/rep1/mesh_segment_v1';sys.path.insert(0,str(root));from robot import Robot
    from mesh_arm_route import plan as new_plan
    from joint_equivalents import minimum_ticks
    from stereo_surface import F,ORIGIN,ROT
    from vision import BASE_R,BASE_T
    spec=importlib.util.spec_from_file_location('golf27_old_route',old/'mesh_arm_route.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);g=Geometry();robot=Robot(URDF);grasp=read(root/'mesh_nominal_grasps.json')['plans'][0];rows=[]
    for cid in ['G033','G034']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));ev=next(e for e in events(run,c['episodes'][0]) if e['skill_event']=='mesh27_domain' and e['status']=='nominal_route_available');tick=ev['tick'];hypotheses=reconstruct(ev['observation']['stereo'],F,ORIGIN,ROT,BASE_R,BASE_T);row=dict(card=cid,tick=tick,hypotheses=hypotheses,comparisons=[])
        if len(hypotheses)!=1:row['scope']='selected target not uniquely reconstructable';rows.append(row);continue
        e=next(e for e in lines(run/'audit/attempt27_layers.jsonl') if e['tick']==tick);q=np.array(e['q']);B=np.array(e['legal_controller_state_before_observe']['B']);C=np.array(hypotheses[0]['center'])
        for label,fn in [('original',module.plan),('equivalent_time_checked',new_plan)]:
            route,report=fn(robot,g,layout,q,C,B,grasp,1190-tick);stages=[];previous=q
            if route:
                for w in route['waypoints']:
                    a=np.array(w['q']);stages.append(dict(stage=w['name'],minimum_ticks=minimum_ticks(previous,a,layout),maximum_delta_rad=float(np.max(abs(a-previous))),q=w['q']));previous=a
            row['comparisons'].append(dict(method=label,route=route,report=report,stage_times=stages));print(cid,label,report['reason'],[(s['stage'],s['minimum_ticks']) for s in stages],flush=True)
        row['scope']='one unique logged stereo target; independent route search, not a reconstruction of timed-out solver state or new dynamics';rows.append(row)
    write(SP/'short_route_probe.json',dict(rows=rows,source_sha256=sha(root/'mesh_arm_route.py'),simulation_calls=0,truth_used=False))
if __name__=='__main__':main()
