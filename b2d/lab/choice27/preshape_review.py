"""Precontact shape ownership, prospective claims and original task outcomes."""
from collections import Counter
import time
import h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import events
from .state import SP,family
from .physics_audit import audit
from .capture_batch_review import independent_result
from .pairs import compare
from .preshape_cutoff import audit as cutoff_audit

def review(selection):
    s=read(SP/'selections'/f'{selection}.json');results={r['card_id']:r for r in lines(SP/'results.jsonl')}
    missing=[cid for cid in s['order'] if cid not in results]
    if missing:return dict(complete=False,missing=missing)
    dest=SP/'batch_reviews'/f'{selection}.json'
    if dest.exists():return read(dest)
    rows=[]
    for cid in s['order']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
        trigger=next((e for e in ev if e['skill_event']=='choice27_preshape_trigger'),None)
        pred=next((e for e in ev if e['skill_event']=='choice27_preshape_prediction'),None)
        commands=[e for e in ev if e['skill_event']=='choice27_preshape_command'];release=next((e for e in ev if e['skill_event']=='choice27_preshape_release'),None)
        entry=lines(run/'audit/choice27_predictions.jsonl');start=trigger['input_cutoff_tick'] if trigger else entry[0]['input_cutoff_tick'] if entry else None
        layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names']
        di=[names.index(f'right_finger{k}_joint{j}') for k in range(2,6) for j in [3,4]]
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
        complete=read(run/'status.json')['state']=='executed';window=None
        if start is not None:
            end=min(start+100,len(q));owned=independent_result(run,ep,start,end)
            endpoint=min(start+15,len(q)-1)
            window=dict(start=start,end=end,complete_horizon=end==start+100,distal_15tick_measured_delta_rad=(q[endpoint,di]-q[start,di]).tolist(),
                        distal_15tick_target_rad=a[endpoint,di].tolist(),distal_15tick_measured_rad=q[endpoint,di].tolist(),
                        maximum_distal_tracking_rad=float(np.max(abs(q[start:end,di]-a[np.maximum(0,np.arange(start,end)-1)][:,di]))),**owned)
        pp=SP/'physics'/f'{run.name}_{ep}.json'
        if not pp.exists():audit(run,ep)
        phys=read(pp)
        cutoff=cutoff_audit(cid) if pred is not None and 'predictor_inputs' in pred else dict(status='missing_raw_forecast_inputs' if pred else 'not_reached')
        tracking=[float(np.linalg.norm(np.asarray(current['measured_cavity_m'])-np.asarray(previous['issued_cavity_m']))*1000) for previous,current in zip(commands,commands[1:]) if current['tick']==previous['tick']+1]
        rows.append(dict(results[cid],run_complete=complete,trigger=trigger,prediction=pred,release=release,window=window,cutoff_replay=cutoff,actual_cavity_tracking_median_mm=float(np.median(tracking)) if tracking else None,actual_cavity_tracking_max_mm=max(tracking) if tracking else None,
                         command_frames=len(commands),changed_commands=sum(e['accepted'] and e['command_difference_from_parent_rad']>1e-6 for e in commands),
                         path_rejections=sum(not e['accepted'] for e in commands),arm_compensations=sum(e['accepted'] and e['selection']=='cavity_compensated' for e in commands),
                         arm_tracking_fallbacks=sum(e['selection']=='arm_tracking_rejected_distal_only' for e in commands),
                         first_command=commands[0] if commands else None,
                         issued_cavity_residual_median_mm=None if not commands else float(np.median([e['cavity_residual_mm'] for e in commands])),
                         extra_ACT_calls_logged=sum(e['extra_ACT_calls'] for e in commands),full_joint_peaks=phys['per_hand_peak_excess_rad'],
                         final_golf_delivered=results[cid]['retained_stages']>=2 if complete else None,
                         prediction_audit='recorded preaction predictor inputs independently recomputed and aligned with measured/issued history; no rawRGB reconstruction claim' if cutoff['status']=='verified' else 'preaction timing/source recorded but exact forecast input replay unverified'))
    pairs=[]
    for aid,bid in s['pairs']:
        A=next(r for r in rows if r['card_id']==aid);B=next(r for r in rows if r['card_id']==bid);fork=None if B['trigger'] is None else B['trigger']['input_cutoff_tick']
        prefix=compare(aid,bid,fork) if fork is not None else dict(same_history_prefix=None,causal_scope='unreached; not evaluated')
        outcome='unknown' if A['final_golf_delivered'] is None or B['final_golf_delivered'] is None else 'B_only' if B['final_golf_delivered'] and not A['final_golf_delivered'] else 'A_only' if A['final_golf_delivered'] and not B['final_golf_delivered'] else 'both' if A['final_golf_delivered'] else 'neither'
        pairs.append(dict(A=aid,B=bid,layout=A['episode'],prefix=prefix,outcome=outcome,final_retained_difference=B['retained_stages']-A['retained_stages']))
    groups={}
    for version in sorted({r['version'] for r in rows}):
        rr=[r for r in rows if r['version']==version];preds=[r for r in rr if r['prediction']]
        groups[version]=dict(assigned=len(rr),layouts=len({r['episode'] for r in rr}),arrived=sum(r['trigger'] is not None for r in rr),changed=sum(r['changed_commands']>0 for r in rr),
                            controlled_G_100ticks=sum(r['window'] is not None and r['window']['G_owned'] for r in rr),G_unknown_window=sum(r['window'] is None or (not r['window']['complete_horizon'] and not r['window']['G_owned']) for r in rr),final_golf_delivered=sum(r['final_golf_delivered'] is True for r in rr),
                            native_strict=sum(r['native'] is True and r['strict'] is True for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),
                            recorded_prediction_regions=dict(Counter(r['prediction']['zone'] for r in preds)),exact_live_prediction_replay_verified=sum(r['cutoff_replay']['status']=='verified' for r in rr))
        if any(r['prediction'].get('compensate',False) for r in preds):
            groups[version]['recorded_C_G_forecast_outcomes']=dict(hit=sum(r['prediction']['forecast_C_G'] is True and r['window']['G_owned'] for r in preds),
                false_positive=sum(r['prediction']['forecast_C_G'] is True and not r['window']['G_owned'] and r['window']['complete_horizon'] for r in preds),
                unknown=sum(not r['window']['complete_horizon'] or r['prediction']['forecast_C_G'] is None for r in preds),not_reached=len(rr)-len(preds),
                limitation='Recorded counts include all prospective events; see audited_C_G_forecast_outcomes and each row cutoff_replay for independently verified subset.')
        compensated=[r for r in preds if r['prediction'].get('compensate',False)]
        if compensated:
            verified=[r for r in compensated if r['cutoff_replay']['status']=='verified']
            groups[version]['audited_C_G_forecast_outcomes']=dict(
                hit=sum(r['prediction']['forecast_C_G'] is True and r['window']['G_owned'] for r in verified),
                false_positive=sum(r['prediction']['forecast_C_G'] is True and not r['window']['G_owned'] and r['window']['complete_horizon'] for r in verified),
                abstained=sum(r['prediction']['forecast_C_G'] is None for r in verified),
                unknown_horizon=sum(not r['window']['complete_horizon'] and not r['window']['G_owned'] for r in verified),
                unverified=len(compensated)-len(verified),not_reached=len(rr)-len(preds),
                false_negative=None,true_negative=None,
                scope='Only actually executed compensated methods with verified preaction inputs; no negative-G prediction defined. Direct-method counterfactual C forecasts are not extra executed C samples.')
    children=[r for r in rows if r['role']=='intervention']
    recommendation='freeze_and_repeat_shape_with_complete_prediction_input_recording' if any(r['final_golf_delivered'] for r in children) else 'inspect_actual_preshape_contact_or_rejected_path_before_new_local_tuning'
    out=dict(selection=selection,complete=True,assigned=len(rows),layouts=len({r['episode'] for r in rows}),rows=rows,pairs=pairs,groups=groups,new_next=recommendation,time=time.time());write(dest,out)
    for option in s['options']:
        if option['role']!='intervention' or option['name'] not in groups:continue
        g=groups[option['name']]
        append(SP/'evidence.jsonl',dict(family=family(option['method']),batch=selection,complete_batch=True,arrivals=g['arrived'],effective=g['changed']>0,first_failure=recommendation,new_discrimination=g['arrived']>0,handoff_progress=g['final_golf_delivered']>0,evidence=str(dest.relative_to(PROJECT))))
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=recommendation,evidence_sha256=sha(dest),time=time.time()))
    return out

if __name__=='__main__':
    import sys,json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
