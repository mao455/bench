"""Route screen at each development trajectory's first current unique target.

Uses every trajectory with a unique observation, never filters by outcome or
truth error. Current estimates are not assumed to be correct.
"""
import sys
import numpy as np
from collections import Counter
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'))
    from robot import Robot
    from arm_route_v3 import plan
    robot=Robot(URDF);geometry=Geometry();source=SP/'action_calibrated_v2_probe.json';targets=read(source)['rows'];seen=set();selected=[]
    for row in targets:
        if row['status']=='observed' and row['card'] not in seen:selected.append(row);seen.add(row['card'])
    nominal=PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1/nominal_grasps.json';grasp=read(nominal)['plans'][0];spec=SP/'evidence/mesh_route_v3_spec.json';value=dict(source_sha256=sha(source),grasp_sha256=sha(nominal),selection='first unique current observation per card, including erroneous ones; no truth/error/outcome selection',selected_inputs=[dict(card=r['card'],tick=r['tick']) for r in selected],route_sha256=sha(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1/arm_route_v3.py'),deadline_seconds_per_input=25,simulation_calls=0)
    if spec.exists() and read(spec)!=value:raise ValueError('Route spec drift')
    if not spec.exists():write(spec,value)
    out=[]
    for r in selected:
        card=read(SP/'cards'/f'{r["card"]}.json');run=LAB/'runs'/card['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json'));e=next(x for x in lines(run/'audit/attempt27_layers.jsonl') if x['tick']==r['tick']);state=e['legal_controller_state_before_observe'];route,report=plan(robot,geometry,layout,np.array(e['q']),r['detection']['center'],state.get('B'),grasp,1190-r['tick']);out.append(dict(card=r['card'],tick=r['tick'],route=route,report=report,observation_uncertainty_m=r['detection']['uncertainty_m'],input_kind=r['alignment']['input_kind']));print(r['card'],r['tick'],report['reason'],round(report.get('elapsed_s',0),1),flush=True)
    write(SP/'mesh_route_v3_probe.json',dict(spec_sha256=sha(spec),rows=out,inputs=len(out),nominal_routes=sum(r['route'] is not None for r in out),simulation_calls=0,truth_used=False,scope='nominal route reachability conditional on current estimated targets; does not admit the observer or certify dynamic manipulation'))
    print(Counter(r['report']['reason'] for r in out),flush=True)

if __name__=='__main__':main()
