"""Probe the earliest observed support-entry rejection, without changing active runs."""
import sys,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_entry_rescue_v1'));from robot import Robot
    from entry_rescue import propose
    robot=Robot(URDF);geometry=Geometry();inputs=[]
    for row in read(SP/'mesh_route_v3_probe.json')['rows']:
        if row['route'] is None and any(v['stages'][-1]['name']=='entry_raise' for v in row['report']['records']):inputs.append((row['card'],row['tick'],'historical_route_rejection'))
    c=read(SP/'cards/G029.json');run=LAB/'runs'/c['run_id'];failure=next((e for e in events(run,c['episodes'][0]) if e['skill_event']=='mesh27_domain' and e.get('status')=='finite_route_search_failed'),None)
    if failure is not None:inputs.append(('G029',failure['tick'],'first_live_route_rejection'))
    rows=[];source=PROJECT/'research/work/golf27/B/rep1/mesh_entry_rescue_v1/entry_rescue.py';spec=SP/'evidence/entry_rescue_spec.json';value=dict(inputs=inputs,source_sha256=sha(source),scope='diagnose earlier entry failure, not change the active frozen batch; no current/future outcome selection')
    if spec.exists() and read(spec)!=dict(value,inputs=[list(x) for x in inputs]):raise ValueError('Entry rescue spec drift')
    if not spec.exists():write(spec,value)
    for cid,t,origin in inputs:
        card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json'));e=next(e for e in lines(run/'audit/attempt27_layers.jsonl') if e['tick']==t);state=e['legal_controller_state_before_observe'];cal=state.get('support_source',{}).get('calibration')
        if cid=='G029':cal=failure['observation']['stereo']['calibration']
        else:
            r=next(r for r in read(SP/'action_calibrated_v2_probe.json')['rows'] if r.get('card')==cid and r.get('tick')==t);cal=r['observation_report']['calibration']
        table=cal['plane_corrected'][2]-.75;target,report=propose(robot,geometry,layout,e['q'],table,state.get('B'));rows.append(dict(card=cid,tick=t,origin=origin,target=None if target is None else target.tolist(),report=report));print(cid,t,report['reason'],report.get('initial_upper_gap_m'),report.get('largest_nominal_endpoint_gap_m'),flush=True)
    write(SP/'entry_rescue_probe.json',dict(spec_sha256=sha(spec),rows=rows,simulation_calls=0,truth_used=False))
if __name__=='__main__':main()
