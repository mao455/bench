"""Separate actual yaw execution from earlier warm-capture ownership."""
import sys
import time
import h5py
import numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP
from .supported_review import review as supported_review
from .away_capture_cutoff import audit as cutoff
from .pairs import compare


def review(selection):
    base=supported_review(selection)
    if not base.get('complete'):return base
    dest=SP/'batch_reviews'/f'{selection}_away.json'
    if dest.exists():return read(dest)
    rows=[];g=Geometry()
    for original in base['rows']:
        cid=original['card_id'];c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
        ev=events(run,ep);pred=next((e for e in ev if e['skill_event']=='choice27_away_prediction'),None)
        trigger=next((e for e in ev if e['skill_event']=='choice27_away_trigger'),None)
        commands=[e for e in ev if e['skill_event']=='choice27_away_command']
        arrived=next((e for e in ev if e['skill_event']=='choice27_away_arrived'),None)
        names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];motion=None
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
        if trigger:
            t=trigger['input_cutoff_tick'];after=min(t+15,len(q)-1)
            R0=g.poses(dict(zip(names,map(float,q[t]))))['right_palm_link'][:3,:3]
            R1=g.poses(dict(zip(names,map(float,q[after]))))['right_palm_link'][:3,:3]
            motion=dict(measured15_orientation_change_rad=float(np.linalg.norm(Rotation.from_matrix(R0.T@R1).as_rotvec())),
                        first_issued_step_rad=float(np.max(abs(a[t]-a[t-1]))),
                        changed_command_frames=int(sum(np.max(abs(a[e['input_cutoff_tick']]-a[e['input_cutoff_tick']-1]))>1e-6 for e in commands)),
                        maximum_logged_tracking_rad=max((e['tracking_rad'] for e in commands),default=None),
                        arrival_forecast_horizon=trigger['rotation_forecast_ticks'],
                        arrival_forecast_result=bool(arrived and arrived['elapsed_ticks']<=trigger['rotation_forecast_ticks']))
        rows.append(dict(card=cid,version=original['version'],role=original['role'],prediction=pred,trigger=trigger,
                         cutoff=cutoff(cid),motion=motion,arrival=arrived,independent_G=original['owned_G'],
                         phases=original['phase_transitions'],exit=original['exit'],retained=original['retained_stages'],
                         native=original['native'],strict_status=original['strict_status'],J400=original['J400'],Jfull=original['Jfull'],
                         full_joint_peaks=original['full_joint_peaks'],final_golf=original['final_golf']))
    s=read(SP/'selections'/f'{selection}.json');pairs=[]
    for x,y in s['pairs']:
        rr=[next(r for r in rows if r['card']==cid) for cid in [x,y]]
        A=next(r for r in rr if r['role']=='frozen_reference');B=next(r for r in rr if r['role']=='intervention')
        fork=None if B['trigger'] is None else B['trigger']['input_cutoff_tick']
        prefix=dict(same_history_prefix=None,causal_scope='yaw unreached; not evaluated') if fork is None else compare(A['card'],B['card'],fork)
        pairs.append(dict(A=A['card'],B=B['card'],actual_yaw_fork=fork,prefix=prefix,
                          independent_G=[None if r['independent_G'] is None else r['independent_G']['G_owned'] for r in [A,B]],
                          final_golf_A=A['final_golf'],final_golf_B=B['final_golf'],retained_B_minus_A=B['retained']-A['retained']))
    groups={}
    for name in sorted({r['version'] for r in rows}):
        rr=[r for r in rows if r['version']==name]
        groups[name]=dict(assigned=len(rr),yaw_prediction_arrived=sum(r['prediction'] is not None for r in rr),
                         selected_nominal_yaw=sum(r['prediction'] is not None and r['prediction']['selected'] is not None for r in rr),
                         actual_yaw=sum(r['trigger'] is not None for r in rr),actual_arrival=sum(r['arrival'] is not None for r in rr),
                         forecast_hit=sum(r['motion'] is not None and r['motion']['arrival_forecast_result'] for r in rr),
                         cutoff_verified=sum(r['cutoff']['status']=='verified' for r in rr),
                         close_arrived=sum(any(e['next']=='close' for e in r['phases']) for r in rr),
                         independent_G=sum(r['independent_G'] is not None and r['independent_G']['G_owned'] for r in rr),
                         final_golf=sum(r['final_golf'] is True for r in rr),retained=[r['retained'] for r in rr],
                         native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr))
    B=next(g for n,g in groups.items() if n=='away_capture_v15')
    decision='trace_yaw_gate_or_rotation_execution' if not B['actual_arrival'] else 'change_support_or_closure_geometry_after_reached_yaw' if not B['independent_G'] else 'repeat_owned_yaw_capture_and_audit_handoff'
    result=dict(selection=selection,complete=True,rows=rows,pairs=pairs,groups=groups,selected_next=decision,
                scope='Earlier independent-capture takeover and actual yaw fork are different events. Shadow plans do not execute. Nominal outward projection is not a native-contact or success certificate.',time=time.time())
    write(dest,result)
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=base['selected_next'],selected_next=decision,evidence_sha256=sha(dest),time=time.time()))
    return result


if __name__=='__main__':
    import json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
