"""Evaluate actual limit forecasts and measured arm holds separately from capture."""
import sys,time
from collections import Counter
import h5py,numpy as np
from b2d.lab.core import LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import events,Geometry
from .state import SP
from .preshape_review import review as shape_review
from .thumb_limit_cutoff import audit as cutoff
from .pairs import compare


def review(selection):
    base=shape_review(selection)
    if not base.get('complete'):return base
    dest=SP/'batch_reviews'/f'{selection}_contact_hold.json'
    if dest.exists():return read(dest)
    rows=[];g=Geometry()
    for r in base['rows']:
        cid=r['card_id'];c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
        forecasts=[e for e in ev if e['skill_event']=='choice27_thumb_limit_prediction'];warning=next((e for e in forecasts if e['eligible']),None);trigger=next((e for e in ev if e['skill_event']=='choice27_contact_hold_trigger'),None)
        commands=[e for e in ev if e['skill_event']=='choice27_contact_hold_command'];release=next((e for e in ev if e['skill_event']=='choice27_contact_hold_release'),None)
        layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names'];trace=[e for e in lines(run/'audit/action_trace.jsonl') if e['episode']==ep];steps=np.asarray([e['physics_step'] for e in trace]);q60=np.asarray([e['qpos_post_step'] for e in trace]);risk=None;response=None
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
        if warning:
            tick=warning['input_cutoff_tick'];j=names.index(warning['joint']);ids=np.flatnonzero((steps>=3*tick)&(steps<3*(tick+5)));ex=np.maximum(layout['lower'][j]-q60[ids,j],0);complete=bool(len(ids)==15)
            risk=dict(tick=tick,joint=names[j],complete_5tick_horizon=complete,lower_excess_peak_rad=float(ex.max()) if len(ex) else None,crossed_original_tolerance=bool(np.any(ex>1e-4)) if len(ex) else None,crossed_diagnostic005=bool(np.any(ex>.005)) if len(ex) else None,first_crossing_physics_step=next((int(steps[i]) for i,e in zip(ids,ex) if e>1e-4),None),forecast_role='actual_fixed_A' if not warning['hold_enabled'] else 'counterfactual_A_under_B_intervention')
        if trigger:
            tick=trigger['input_cutoff_tick'];ref=np.asarray(trigger['reference_palm_m']);after=tick+3
            error=None if after>=len(q) else float(np.linalg.norm(g.poses(dict(zip(names,map(float,q[after]))))['right_palm_link'][:3,3]-ref)*1000)
            measured=[]
            for e in commands:
                t=e['input_cutoff_tick']
                if t>=len(a):continue
                P=g.poses(dict(zip(names,map(float,a[t]))))['right_palm_link'][:3,3]
                measured.append(float(np.linalg.norm(P-np.asarray(e['issued_palm_m']))*1000))
            response=dict(position_error_after3ticks_mm=error,within5mm_after3ticks=None if error is None else error<=5,accepted_commands=sum(e['accepted'] for e in commands),actual_changed_commands=sum(e['accepted'] and e['command_difference_from_parent_rad']>1e-6 for e in commands),logged_vs_actual_issued_palm_max_error_mm=max(measured) if measured else None,maximum_logged_arm_step_rad=max((e['arm_step_rad'] for e in commands),default=None))
        rows.append(dict(card=cid,method=r['version'],assigned=True,preshape_arrived=r['trigger'] is not None,predictions=len(forecasts),cutoff=cutoff(cid),warning=warning,risk=risk,trigger=trigger,response=response,release=release,G100_since_preshape=None if r['window'] is None else r['window']['G_owned'],final_golf=r['final_golf_delivered'],retained=r['retained_stages'],native=r['native'],strict_status=r['strict_status'],J400=r['J400'],Jfull=r['Jfull'],full_joint_peaks=r['full_joint_peaks']))
    s=read(SP/'selections'/f'{selection}.json');pairs=[]
    for x,y in s['pairs']:
        pair=[next(r for r in rows if r['card']==c) for c in [x,y]];B=next(r for r in pair if r['method']=='contact_hold_v12');A=next(r for r in pair if r['method']!='contact_hold_v12');fork=None if B['trigger'] is None else B['trigger']['input_cutoff_tick']
        prefix=compare(A['card'],B['card'],fork) if fork is not None else dict(same_history_prefix=None,causal_scope='hold branch unreached; not evaluated')
        pairs.append(dict(A=A['card'],B=B['card'],actual_hold_fork=fork,prefix=prefix,G_A=A['G100_since_preshape'],G_B=B['G100_since_preshape'],final_golf_A=A['final_golf'],final_golf_B=B['final_golf'],retained_B_minus_A=B['retained']-A['retained']))
    groups={}
    for method in sorted({r['method'] for r in rows}):
        rr=[r for r in rows if r['method']==method];fixed=[r for r in rr if r['risk'] and r['risk']['forecast_role']=='actual_fixed_A' and r['cutoff']['status']=='verified']
        groups[method]=dict(assigned=len(rr),preshape_arrived=sum(r['preshape_arrived'] for r in rr),warned=sum(r['warning'] is not None for r in rr),verified=sum(r['cutoff']['status']=='verified' for r in rr),held=sum(r['response'] is not None and r['response']['actual_changed_commands']>0 for r in rr),G100=sum(r['G100_since_preshape'] is True for r in rr),final_golf=sum(r['final_golf'] is True for r in rr),final_unknown=sum(r['final_golf'] is None for r in rr),native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),A_risk_hits=sum(r['risk']['crossed_original_tolerance'] is True for r in fixed),A_risk_false_positive=sum(r['risk']['crossed_original_tolerance'] is False and r['risk']['complete_5tick_horizon'] for r in fixed),A_risk_unknown=sum(not r['risk']['complete_5tick_horizon'] and r['risk']['crossed_original_tolerance'] is not True for r in fixed))
    children=[r for r in rows if r['method']=='contact_hold_v12'];effective=[r for r in children if r['response'] and r['response']['actual_changed_commands']>0]
    next_action='inspect_warning_coverage_without_blind_repetition' if not effective else 'repeat_supported_capture_and_audit_later_scope' if any(r['G100_since_preshape'] for r in effective) else 'reject_measured_hold_sufficiency_and_backtrack_to_support_geometry'
    result=dict(selection=selection,complete=True,rows=rows,pairs=pairs,groups=groups,next_action=next_action,scope='G100 starts at initial preshape entry, consistent with inherited capture outcome. Five-tick risk and three-tick hold response start at actual warning. Only fixed-A outcomes calibrate A risk predictions; B counterfactual forecasts do not add A samples. Physical prefixes separately audited at actual hold fork.',time=time.time());write(dest,result)
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=base['new_next'],selected_next=next_action,evidence_sha256=sha(dest),time=time.time()));return result


if __name__=='__main__':
    import json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
