"""Recompute old judgments from the same measured episode inventory, once per batch."""
from collections import Counter,defaultdict
import numpy as np
from b2d.lab.core import read,write,lines,digest,LAB,sha
from b2d.lab.reach27.geometry import events
from b2d.lab.attempt27.state import eligibility as old_eligibility
from .audit import SP,OLD,summarize,blocks,ordered_exposure
from .research_loop import first_physical_failure,mechanism_key,discrimination,decide
from .state import record_batch


def branch_metrics(card,method,ev):
    proof=None
    if method=='phase_reference_v1':proof=OLD/f'{card}_phase_actual_attribution.json'
    if method=='golf_overlay_ablation_v1':proof=OLD/f'{card}_golf_actual_attribution.json'
    if proof is not None and proof.exists():
        p=read(proof);error=p.get('maximum_candidate_reconstruction_error_rad');valid=error is not None and error<=1e-6
        arrived=sum(e.get('arrived') is True for e in ev if e['skill_event']=='attempt27_phase_contract') if method=='phase_reference_v1' else p.get('eligible_feedback_frames')
        return dict(arrival_frames=arrived,changed_commands=p.get('actual_new_command_frames') if valid else None,first_changed_tick=p.get('first_tick') if valid else None,source=str(proof.relative_to(LAB)),source_sha256=sha(proof),scope='production same-input boundary reconstruction on actual child states')
    if method=='static_support_v1':
        r=[e for e in ev if 'static_model_prediction' in e]
        return dict(arrival_frames=sum(e.get('static_model_prediction') is True for e in r) if r else None,changed_commands=sum(e.get('changed') is True and e.get('static_model_prediction') is True for e in r) if r else None,scope='new expired-model branch only, excludes inherited fresh-model corrections')
    if method=='preparation_exit_v1':
        r=[e for e in ev if e['skill_event']=='attempt27_preparation_contract'];requests=sum(e.get('cancel') is True for e in r)
        return dict(arrival_frames=requests if r else None,changed_commands=0 if r and requests==0 else None,scope='new cancellation branch; no cancellation proves no new command, request alone does not prove issued change')
    contracts=[e for e in ev if e['skill_event'].startswith('attempt27_')]
    # Mere reporting is not a domain arrival. Observer changes are not final command changes.
    positive=[e for e in contracts if e.get('arrived') is True or e.get('changed') is True or e.get('original_hand_motion_exit') is True]
    return dict(arrival_frames=len(positive) if positive else None,changed_commands=None,reported_changed_frames=sum(e.get('changed') is True for e in contracts),scope='positive decision evidence; independent final-command attribution absent, not imputed zero')


def enrich(row):
    if 'joint60_data' not in row:return dict(row,events=[],id=f'{row["run"]}:{row["layout"]}')
    r=dict(row);f=r['joint60_data']['first_formal'];conf=r['confirmations'];series=np.load(SP/'series'/f'{r["study"]}_{r["card"]}.npz');ex=series['ex60'];inside=series['inside'];new=[]
    def add(kind,step,**values):
        event=dict(kind=kind,physics_step=step,**values);event['id']=digest([r['run'],r['layout'],event]);new.append(event)
    if f:
        phase=next((i for i,v in enumerate(conf) if v is None or f['physics_step']<=3*v-1),3)
        add('joint_violation',f['physics_step'],phase=['first_ball','golf','soccer','tennis'][phase],constraint_violation=True,is_failure=True,earliest_decision='issued_reference_to_measured_motion',joint=f['joint'],threshold_rad=1e-4)
    if conf[0] is not None:
        for a,b in blocks(~inside[:,0]):
            if a>conf[0]:add('geometric_exit_after_delivery',3*a-1,phase='retention',is_failure=True,spatial_delivery_loss=True,earliest_decision='container_interaction_or_delivery_handoff')
    for stage in r.get('physical_stages',[]):
        for slip in stage.get('slip_candidates',[]):add('possible_slip_after_carry_lift',3*slip['tick']-1,phase=['first_ball','golf','soccer','tennis'][stage['object']],is_failure=True,earliest_decision='possession_to_transport',proxy_only=True)
    run=LAB/'runs'/r['run'];ev=events(run,r['layout']) if (run/'policy.log').exists() else [];r['ownership_transitions']=[e for e in ev if e['skill_event'] in ['handoff_to_ACT','prepare_ACT_handoff','bridge_measured_arrival','choice27_preshape_trigger','choice27_preshape_release','choice27_preshape_finished','ACT_choice_revoked','transition','route_selected']]
    meta=read(OLD/'signals'/f'{r["run"]}_{r["layout"]}.json');plane=meta['sample']['spatial']['table_height']['height_offset_m'];r['offline_table_height_base_m']=plane
    for label in ['first_formal_context','peak_context']:
        c=r.get(label)
        if c:
            c['nominal_finger_table_clearance_m']=(np.array(c['nominal_finger_min_z_m'])-plane).tolist();c['ownership_events_before_command']=[e for e in r['ownership_transitions'] if e.get('tick',9999)<=c['issued_policy_tick']][-8:]
    # Ordered phase exposure cannot jump to tennis merely because soccer entered early.
    exposure=ordered_exposure(conf,r['n'],ex,f,r['joint60_data']['initial_q_compliant'],True,r['status']=='complete')
    r['stage_exposure']=exposure;r['events']=new;r['id']=f'{r["run"]}:{r["layout"]}';r['first_physical_failure']=first_physical_failure(new)
    r['actual_approach_legal_entry']=dict()
    for s in r.get('physical_stages',[]):
        t=s.get('entry');r['actual_approach_legal_entry'][str(s['object'])]=None if t is None else bool(r['joint60_data']['initial_q_compliant'] and (f is None or f['physics_step']>=3*t))
    return r


def main():
    rows=[enrich(r) for r in read(SP/'records.json')];lookup={r['card']:r for r in rows if r['study']=='attempt27'};original=lines(OLD/'evidence.jsonl');selections=lines(OLD/'selections.jsonl');history=defaultdict(list);changes=[]
    for selection in selections:
        derived=[];original_batch=[e for e in original if e.get('batch')==selection['id']]
        for opt in selection['options']:
            cards=[read(OLD/'cards'/f'{c}.json') for c in selection['order']];cards=[c for c in cards if c['option']==opt['name']]
            if not cards:continue
            metrics=[]
            for c in cards:
                r=lookup[c['id']];run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]) if (run/'policy.log').exists() else [];m=branch_metrics(c['id'],opt['name'],ev);m['card']=c['id'];m['successor_output']=dict(confirmations=r.get('confirmations'),joint_event_success=r.get('joint_event_success'),first_ball_retained=r.get('first_ball_retained_through_second'));metrics.append(m)
                if r.get('events') is not None:
                    e=dict(kind='method_execution',physics_step=None,phase='method_domain',arrived=None if m['arrival_frames'] is None else m['arrival_frames']>0,changed_command=None if m['changed_commands'] is None else m['changed_commands']>0,earliest_decision='method_entry');e['id']=digest([r['id'],opt['name'],e]);r['events'].append(e)
            arrivals=None if any(m['arrival_frames'] is None for m in metrics) else sum(m['arrival_frames']>0 for m in metrics);changed=None if any(m['changed_commands'] is None for m in metrics) else sum(m['changed_commands'] for m in metrics)
            failures=[lookup[c['id']].get('first_physical_failure') for c in cards];signatures={tuple(f['signature']) for f in failures if f};failure=failures[0] if len(signatures)==1 and all(f is not None for f in failures) else None
            entry=dict(batch=selection['id'],option=opt['name'],mechanism_key=mechanism_key(opt['method']),complete_batch=True,arrivals=arrivals,changed_commands=changed,discrimination=discrimination(None,None),prospective_text=selection.get('prediction'),outcome_branch_text=selection.get('outcomes_change_next'),handoff=dict(value=None,reason='old layout pairs did not establish matched prefix and complete successor evidence; measured outputs retained separately'),first_failure=failure,first_failure_distribution=dict(Counter('unknown' if f is None else '/'.join(f['signature']) for f in failures)),joint_failure=any(lookup[c['id']]['score'].get('Jfull')=='fail' for c in cards),metrics=metrics)
            history[entry['mechanism_key']].append(entry);entry['next_decision']=decide(history[entry['mechanism_key']]);old_candidates=[e for e in original_batch if e.get('option')==opt['name']];old=old_candidates[-1] if old_candidates else {};old_e=old_eligibility(opt['method'],[e for e in original if e.get('batch','')<=selection['id']])
            changes.append(dict(batch=selection['id'],option=opt['name'],old_new_discrimination=old.get('new_discrimination'),new_discrimination=entry['discrimination'],old_handoff_progress=old.get('handoff_progress'),new_handoff=entry['handoff'],old_first_failure=old.get('first_failure'),new_first_failure_distribution=entry['first_failure_distribution'],old_eligibility=old_e,new_next_decision=entry['next_decision'],qualification_changed=old_e['eligible']!=entry['next_decision']['qualification_eligible'],executed_historical_experiment_changed=False,counterfactual_only=True))
            derived.append(entry)
        record_batch(selection['id'],derived,original_batch)
    for r in rows:write(SP/'records'/f'{r["study"]}_{r["card"]}.json',r)
    write(SP/'records.json',rows);write(SP/'evidence_snapshot.json',[dict(id=r['id'],layout=r['layout'],events=r['events']) for r in rows]);write(SP/'historical_decision_differences.json',dict(rows=changes,old_source_sha256=sha(OLD/'evidence.jsonl'),new_discrimination_requires_executable_alternatives=True,unknown_does_not_authorize_parameter_repetition=True))
    summary=summarize(rows);ret=[r for r in rows if r['study']=='attempt27' and (r['score'].get('retained_stages') or 0)>=2]
    d=Counter('none' if r['joint60_data']['first_diagnostic'] is None else 'before_confirmation' if r['joint60_data']['first_diagnostic']['physics_step']<=3*r['confirmations'][1]-1 else 'after_confirmation' for r in ret);summary['retained2_diagnostic_relation']=dict(d);summary['actual_golf_approach_compliant']=sum(r.get('actual_approach_legal_entry',{}).get('1') is True for r in rows if r['study']=='attempt27');write(SP/'audit_summary.json',summary)
    print('historical judgments',len(changes),'diagnostic relation',dict(d),'late6',[(c['batch'],c['option'],c['new_next_decision']['research_action']) for c in changes[-8:]])

if __name__=='__main__':main()
