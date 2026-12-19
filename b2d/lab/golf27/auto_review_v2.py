"""One immutable review per completed batch; carry measured history across versions."""
import os,time
import numpy as np
from b2d.lab.core import *
from b2d.lab.reach27.geometry import events
from b2d.lab.handoff27.research_loop import discrimination,assess_handoff,first_physical_failure
from .state import SP,mutex,live_pids
from .review import _score
from .signals_v2 import extract
from .audit import audit_record
from .postprocess import process
from .auto_state import record_history,import_h001
from .current import mark
from .current_v3 import update


def legacy_telemetry(c,r):
    if c.get('mechanism_key')=='precontact_source_admission' and c['arm']=='B':
        from .source_review import telemetry as source_telemetry
        return source_telemetry(c,r)
    run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]) if (run/'policy.log').exists() else [];domain=[e for e in ev if e['skill_event']=='golf27_domain_command'];layers={e['tick']:e for e in lines(run/'audit/attempt27_layers.jsonl')};changed=[];arrivals=0;pred={}
    for e in domain:
        arrivals+=e.get('domain')=='available';pred[e.get('prediction','unknown')]=pred.get(e.get('prediction','unknown'),0)+1
        row=layers.get(e['tick']);parent=e.get('parent_command');candidate=e.get('candidate_command')
        if row is not None and parent is not None and candidate is not None:
            if max(abs(np.array(row['issued'])-candidate))<=1e-6 and max(abs(np.array(candidate)-parent))>1e-7:changed.append(e['tick'])
    fault=r.get('joint60_data',{}).get('first_formal');first=None if not changed else changed[0]
    motion=None;changed_joints=[];series=SP/'series'/f'golf27_{c["id"]}.npz'
    if first is not None and series.exists():
        data=np.load(series);q=data['q60'];event=next(e for e in domain if e['tick']==first);delta=np.array(event['candidate_command'])-event['parent_command'];idx=np.flatnonzero(abs(delta)>1e-7);changed_joints=[layers[first]['names'][i] for i in idx];start=3*first
        if len(idx) and start<len(q):
            base=np.array(layers[first]['q'])[idx];response=(q[start:,idx]-base)*np.sign(delta[idx]);mask=(response>.03).any(1)
            from .decisions import sustained_first
            onset=sustained_first(mask,3);motion=None if onset is None else start+onset
    lead=None if first is None or fault is None else fault['physics_step']-3*first
    motion_lead=None if fault is None else motion is not None and motion+6<=fault['physics_step']
    return dict(arrivals=arrivals,changed_commands=len(changed),first_command_tick=first,first_failure=fault,lead_physics_steps=None if first is None or fault is None else fault['physics_step']-3*first,motion_onset_step=motion,motion_before_first_fault=motion_lead,changed_joints=changed_joints,motion_scope='within-run measured response after command, not a matched causal contrast',predictions=pred,domain_events=len(domain),post_guard_declines=sum(e.get('protection_accepted') is False for e in domain))


def telemetry(c,r):
    if c.get('mechanism_key')=='complete_capture_visual_trial_lift':
        from .segment_analysis import telemetry as segment_telemetry
        return segment_telemetry(c,r)
    return legacy_telemetry(c,r)


def observation(rows,telem,arms,target_joint):
    cand=[r for r,a in zip(rows,arms) if a=='B'];control=[r for r,a in zip(rows,arms) if a=='A'];ct=[t for t,a in zip(telem,arms) if a=='B'];joint=sum(r.get('joint_event_success') is True for r in cand);delivered=sum(r.get('confirmations',[None,None])[1] is not None for r in cand)
    if joint:return 'joint_success_observed'
    if not ct or any(r.get('status')!='complete' for r in cand):return None
    if all(t['arrivals']==0 for t in ct):return 'entry_not_reached'
    if all(t['lead_physics_steps'] is not None and t['lead_physics_steps']<0 for t in ct):return 'upstream_failure_precedes_intervention'
    if not any(t['changed_commands'] for t in ct):return None
    if any(t['first_failure'] is not None and t['motion_before_first_fault'] is not True for t in ct):return None
    faults=[r.get('joint60_data',{}).get('first_formal') for r in cand]
    if any(f and f['joint']==target_joint for f in faults):return 'target_joint_failure_persists'
    if any(faults):return 'joint_failure_replaced'
    if not delivered:return 'compliant_but_no_capture'
    return None


def update_batch(bid):
    if bid=='G001':
        from .h001_review_v2 import update_batch as old_review
        r=old_review(bid);import_h001();return r
    b=read(SP/'batches'/f'{bid}.json');p=b['plan'];cards=b['cards'];scores={r['card_id']:r for r in lines(SP/'results.jsonl')};dest=SP/'batch_reviews'/f'{bid}.json'
    if any(c['id'] not in scores or not (SP/'records'/f'golf27_{c["id"]}.json').exists() for c in cards):return dict(state='awaiting_complete_batch')
    hashes={c['id']:sha(SP/'records'/f'golf27_{c["id"]}.json') for c in cards}
    if dest.exists():
        result=read(dest)
        if result['input_hashes']!=hashes:raise LabError('Reviewed physical evidence changed; explicit revision required')
        record_history(bid,result['entry'],dest,p['mechanism_key']);return result
    rows=[read(SP/'records'/f'golf27_{c["id"]}.json') for c in cards];t=[telemetry(c,r) for c,r in zip(cards,rows)];outcome=observation(rows,t,[c['arm'] for c in cards],p.get('target_joint','right_finger1_joint2'))
    if p['mechanism_key']=='precontact_source_admission':
        from .source_review import outcome as source_outcome
        outcome=source_outcome(rows,t,[c['arm'] for c in cards],[scores[c['id']] for c in cards])
    d=discrimination(p['discrimination'],{'batch_outcome':outcome})
    # Randomized layout effects are not same-state handoff counterfactuals.
    h=assess_handoff(None,None,False);physical=[]
    for c,r in zip(cards,rows):
        f=r.get('joint60_data',{}).get('first_formal')
        if c['arm']=='B' and f:physical.append(dict(id=c['id']+':joint',physics_step=f['physics_step'],kind='joint_limit:'+f['joint'],phase='observed_stage',is_failure=True))
    entry=dict(batch=bid,complete_batch=True,arrivals=sum(x['arrivals'] for x,c in zip(t,cards) if c['arm']=='B'),changed_commands=sum(x['changed_commands'] for x,c in zip(t,cards) if c['arm']=='B'),first_failure=first_physical_failure(physical),joint_failure=any(r.get('joint60')=='fail' for r,c in zip(rows,cards) if c['arm']=='B'),discrimination=d,handoff=h)
    from .selection_chain import decision as history_decision,next_action
    historical=history_decision(entry,p['mechanism_key'])
    groups={}
    for arm in sorted(set(c['arm'] for c in cards)):
        rr=[r for r,c in zip(rows,cards) if c['arm']==arm];sc=[scores[c['id']] for c in cards if c['arm']==arm];legal=[r for r in rr if len(r.get('stage_exposure',[]))>1 and r['stage_exposure'][1].get('entered_compliant') is True]
        groups[arm]=dict(allocated=len(rr),compliant_golf_entry=len(legal),joint_second=sum(r.get('joint_event_success') is True for r in rr),joint_second_unknown=sum(r.get('joint_event_success') is None for r in rr),golf_confirmed=sum(r.get('confirmations',[None,None])[1] is not None for r in rr),native_strict=sum(s.get('native') is True and s.get('strict') is True for s in sc),native_strict_Jfull=sum(s.get('native_strict_Jfull') is True for s in sc),Jfull=sum(s.get('Jfull')=='pass' for s in sc),J60full=sum(r.get('joint60')=='pass' for r in rr),native_strict_J60full=sum(s.get('native') is True and s.get('strict') is True and r.get('joint60')=='pass' for s,r in zip(sc,rr)))
    result=dict(batch=bid,method=p['method'],mechanism=p['mechanism_key'],outcome=outcome,entry=entry,groups=groups,telemetry=t,input_hashes=hashes,records=[dict(card=c['id'],arm=c['arm'],layout=c['episodes'][0],**scores[c['id']],joint_second=r.get('joint_event_success'),confirmations=r.get('confirmations'),first_failure=r.get('joint60_data',{}).get('first_formal')) for c,r in zip(cards,rows)],history_decision=historical,next_experiment=dict(action=next_action(historical,d),local_discrimination_action=d.get('next_method'),mechanistic_comparability='layout-level outcome; causal same-state contrast unavailable'),created=time.time())
    with mutex():
        if dest.exists():raise LabError('Concurrent batch review')
        write(dest,result)
    history=record_history(bid,entry,dest,p['mechanism_key']);write(SP/'choices_after_evidence'/f'{bid}.json',dict(batch=bid,history=history,selected_next=result['next_experiment'],evidence_sha256=sha(dest)));mark('batch_review_complete',batch=bid,outcome=outcome,next_experiment=result['next_experiment']);update();return result


def harvest(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id']
    if any(pid!=os.getpid() for pid in live_pids(run)):raise LabError('Run still active')
    score=_score(cid)
    if 'already_harvested' in score:score=next(r for r in lines(SP/'results.jsonl') if r['card_id']==cid)
    dest=SP/'records'/f'golf27_{cid}.json'
    if dest.exists():record=read(dest)
    else:
        try:
            extract(run,c['episodes'][0]);record=audit_record(dict(card=cid,study='golf27',run=run.name,layout=c['episodes'][0],aliases=[cid],registration=c,score=score));process(record)
        except Exception as e:record=dict(card=cid,run=run.name,status='audit_error',error=repr(e),joint_event_success=None);write(dest,record)
    update_batch(c['batch']);return dict(score,joint_second=record.get('joint_event_success'))
