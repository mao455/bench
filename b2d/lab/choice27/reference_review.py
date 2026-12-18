"""Offline reference-origin experiment. Never count inherited ownership as the new fork."""
from collections import Counter
import time
import h5py
import numpy as np
from b2d.lab.core import LAB,PROJECT,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,family
from .physics_audit import audit
from .pairs import compare


def summarize_motion(palms, commands, q, lower, upper, tick, goal, end, horizon=10):
    stop=tick+horizon
    if stop>=len(palms):return dict(status='unknown',reason='insufficient recorded horizon')
    goal=np.asarray(goal)
    progress=float(np.linalg.norm(palms[stop]-palms[tick])*1000)
    reduction=float((np.linalg.norm(goal-palms[tick])-np.linalg.norm(goal-palms[stop]))*1000)
    command_change=float(np.max(abs(commands[tick:stop]-commands[max(0,tick-1)])))
    measured_change=float(np.max(abs(q[tick:stop+1]-q[tick])))
    excess=float(np.maximum(np.maximum(lower-q[tick:stop+1],q[tick:stop+1]-upper),0).max())
    owned=stop<end
    return dict(status='observed',horizon_ticks=horizon,owned_whole_horizon=owned,
                palm_progress_mm=progress,goal_error_reduction_mm=reduction,
                command_change_rad=command_change,measured_change_rad=measured_change,
                joint_max_excess_rad=excess,A_stall_prediction_met=owned and progress<2,
                B_motion_prediction_met=owned and progress>=5 and reduction>=5 and excess<=1e-4)


def review(selection):
    s=read(SP/'selections'/f'{selection}.json')
    results={r['card_id']:r for r in lines(SP/'results.jsonl')}
    missing=[c for c in s['order'] if c not in results]
    if missing:return dict(complete=False,missing=missing,reason='locked counterparts remain')
    dest=SP/'batch_reviews'/f'{selection}.json'
    if dest.exists():return read(dest)
    rows=[];geometry=Geometry()
    for cid in s['order']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
        ev=events(run,ep);pred=lines(run/'audit/choice27_reference_predictions.jsonl')
        commands=[r for r in ev if r['skill_event']=='choice27_independent_command']
        exits=[r for r in ev if r['skill_event']=='choice27_capture_exit']
        triggers=[r for r in ev if r['skill_event']==c['intervention_event']]
        eligible=[r for r in pred if r['eligible']]
        status=read(run/'status.json');complete=status.get('state')=='executed'
        end=exits[0]['tick'] if exits else commands[-1]['tick']+1 if commands else 0
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
            q=f['robot/qpos'][:];action=f['action/commanded'][:]
        layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names']
        palms=np.array([geometry.poses(dict(zip(names,map(float,x))))['right_palm_link'][:3,3] for x in q])
        pp=SP/'physics'/f'{run.name}_{ep}.json'
        if not pp.exists():audit(run,ep)
        phys=read(pp)
        witness=triggers[0] if triggers else eligible[0] if eligible else None
        tick=None if witness is None else witness.get('input_cutoff_tick',witness.get('tick'))
        before=[r for r in commands if tick is not None and r['tick']<tick]
        goal=before[-1]['goal_m'] if before else commands[0]['goal_m'] if commands else None
        motion=None if tick is None else summarize_motion(palms,action,q,np.array(layout['lower']),np.array(layout['upper']),tick,goal,end)
        first_trigger=triggers[0]['tick'] if triggers else None
        first_hold=phys['golf_first_sustained30mm_lift_tick']
        closure=[r for r in ev if r['skill_event']=='choice27_capture_transition' and r['next']=='close']
        lift=[r for r in ev if r['skill_event']=='choice27_capture_transition' and r['next']=='trial_lift']
        row=dict(results[cid],run_complete=complete,runtime_error=status.get('error'),prospective_frames=len(pred),eligible_frames=len(eligible),first_witness=witness,
                 first_new_intervention_tick=first_trigger,first_owned_tick=commands[0]['tick'] if commands else None,
                 actual_new_trigger_count=len(triggers),motion=motion,exit=exits[0] if exits else None,
                 independent_commands=len(commands),close_tick=closure[0]['tick'] if closure else None,
                 trial_lift_tick=lift[0]['tick'] if lift else None,
                 independent_hold_window=first_hold is not None and first_hold+9<end,
                 golf_first_hold_tick=first_hold,golf_max_lift_mm=phys['golf_max_lift_mm'],
                 joint_peak_rad=phys['peak_excess_rad'],joint_peaks_by_hand=phys['per_hand_peak_excess_rad'],
                 G_delivered=(results[cid]['retained_stages']>=2) if complete else None,
                 scope='predicts reference-induced motion, not a calibrated grasp-success domain')
        rows.append(row)
    pairs=[]
    for a,b in s['pairs']:
        rr=[next(r for r in rows if r['card_id']==x) for x in (a,b)]
        A=next(r for r in rr if r['role']=='frozen_reference');B=next(r for r in rr if r['role'] in ('intervention','retry'))
        fork=B['first_new_intervention_tick']
        prefix=compare(A['card_id'],B['card_id'],fork) if fork is not None else dict(same_history_prefix=None,causal_scope='not_evaluated_branch_not_reached',prefix_max_measured_rad=None)
        outcome='unknown_incomplete' if A['G_delivered'] is None or B['G_delivered'] is None else 'B_only' if B['G_delivered'] and not A['G_delivered'] else 'A_only' if A['G_delivered'] and not B['G_delivered'] else 'both' if B['G_delivered'] else 'neither'
        pairs.append(dict(A=A['card_id'],B=B['card_id'],prefix=prefix,outcome=outcome,retained_difference=B['retained_stages']-A['retained_stages']))
    children=[r for r in rows if r['role'] in ('intervention','retry')];parents=[r for r in rows if r['role']=='frozen_reference']
    triggered=[r for r in children if r['actual_new_trigger_count']]
    moves=[r for r in triggered if r['motion'] and r['motion'].get('B_motion_prediction_met')]
    counts=dict(assigned=len(rows),layouts=len({r['episode'] for r in rows}),predictor_arrivals=sum(r['prospective_frames']>0 for r in rows),
                eligible_witnesses=sum(r['first_witness'] is not None for r in rows),candidate_new_triggered=len(triggered),
                candidate_new_command_changed=sum(r['motion'] is not None and r['motion'].get('command_change_rad',0)>1e-6 for r in triggered),
                B_motion_hits=len(moves),B_motion_false_positives=sum(r['motion'] is not None and not r['motion'].get('B_motion_prediction_met',False) for r in triggered),
                A_stall_hits=sum(r['motion'] is not None and r['motion'].get('A_stall_prediction_met',False) for r in parents),
                B_G_predictions=0,B_G_abstained=len(rows),closure=sum(r['close_tick'] is not None for r in children),
                independent_lift=sum(r['independent_hold_window'] for r in children),outcomes=dict(Counter(p['outcome'] for p in pairs)))
    failure=Counter((r['exit'] or {}).get('reason','runtime_policy_failure' if not r['run_complete'] else 'not_reached') for r in children).most_common(1)[0][0]
    if any(not r['run_complete'] for r in rows):choice='repair_deterministic_runtime_exit_before_physical_handoff_claim'
    elif not triggered:choice='backtrack_to_unreached_reference_witness'
    elif moves and not any(r['independent_hold_window'] for r in children):choice='inspect_first_postreference_capture_geometry_or_tracking_guard'
    elif not moves:choice='inspect_changed_command_without_predicted_motion_before_any_reference_gain_tuning'
    else:choice='freeze_capture_and_test_transport_handoff_on_new_layouts'
    observations=dict(failure=failure,triggered=len(triggered),motion_hits=len(moves),closure=counts['closure'],independent_lift=counts['independent_lift'])
    old=[r for r in lines(SP/'evidence.jsonl') if r.get('observations')==observations]
    report=dict(selection=selection,complete=True,rows=rows,pairs=pairs,counts=counts,observations=observations,new_next=choice,
                prior_next=s['without_new_evidence_next'],time=time.time())
    write(dest,report)
    for o in s['options']:
        if o['name'] not in s['chosen'] or o.get('role') not in ('intervention','retry'):continue
        append(SP/'evidence.jsonl',dict(family=family(o['method']),batch=selection,complete_batch=True,arrivals=len(triggered),effective=counts['candidate_new_command_changed']>0,
            first_failure=failure,new_discrimination=bool(triggered) and not old,handoff_progress=bool(counts['independent_lift']),observations=observations,
            selection_change=choice,evidence=str(dest.relative_to(PROJECT))))
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=choice,evidence_sha256=sha(dest),time=time.time()))
    return report

if __name__=='__main__':
    import sys,json
    print(json.dumps(review(sys.argv[1]),ensure_ascii=False,indent=2))
