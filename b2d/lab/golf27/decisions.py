"""Prospective observations -> H001 judgment -> handoff -> next experiment.
Privileged records are consumed only after a run ends, never by the service.
"""
from collections import Counter
import numpy as np
from b2d.lab.core import LAB,PROJECT,read,write,lines,sha,digest
from b2d.lab.handoff27.research_loop import discrimination,assess_handoff,decide,first_physical_failure
from .state import SP,mutex


def sustained_first(mask,n=3):
    if len(mask)<n:return None
    v=np.flatnonzero(np.convolve(np.asarray(mask,int),np.ones(n,int),'valid')==n)
    return int(v[0]) if len(v) else None


def prefix(a,b,cutoff,threshold=.03):
    if cutoff is None:return dict(comparable=None,reason='no verified intervention command')
    if not a or not b:return dict(comparable=None,reason='missing layer records')
    aa={r['tick']:r for r in a};bb={r['tick']:r for r in b}
    for t in range(cutoff+1):
        if t not in aa or t not in bb:return dict(comparable=None,reason='missing prefix tick',tick=t)
        x,y=aa[t],bb[t]
        if x.get('rgb_sha256') is None or y.get('rgb_sha256') is None:return dict(comparable=None,reason='missing five RGB hashes',tick=t)
        if len(x['rgb_sha256'])!=5 or len(y['rgb_sha256'])!=5:return dict(comparable=None,reason='incomplete five RGB',tick=t)
        if x['rgb_sha256']!=y['rgb_sha256']:return dict(comparable=False,reason='RGB mismatch',tick=t)
        if x.get('names')!=y.get('names'):return dict(comparable=False,reason='joint names mismatch',tick=t)
        if np.max(abs(np.asarray(x['q'])-y['q']))>threshold:return dict(comparable=False,reason='measured q mismatch',tick=t)
        if x.get('legal_controller_state_before_observe')!=y.get('legal_controller_state_before_observe'):return dict(comparable=False,reason='controller history mismatch',tick=t)
        if x.get('ACT_calls')!=y.get('ACT_calls') or x.get('ACT_output_model_order')!=y.get('ACT_output_model_order'):return dict(comparable=False,reason='ACT history/proposal mismatch',tick=t)
        if t<cutoff and np.max(abs(np.asarray(x['issued'])-y['issued']))>threshold:return dict(comparable=False,reason='earlier final command mismatch',tick=t)
    return dict(comparable=True,through_tick=cutoff,timing_tolerance_ticks=2,reason='same indexed input prefix; no temporal shifting used to conceal input differences')


def classify(obs):
    """H001 outcome and mechanism interpretation are deliberately distinct."""
    if obs.get('comparable') is not True:return None,'input prefix mismatch or unknown; layout-level effects only'
    if not obs.get('changed_commands'):return None,'no verified final command change'
    if obs.get('sufficient_motion_lead') is not True:return None,'actual motion too late, absent or unmeasured'
    if obs.get('candidate_joint_event') is True:return 'no_early_failure_and_golf_delivered','feasibility evidence; interaction remains a hypothesis'
    if obs.get('reference_delivered') is True and obs.get('candidate_delivered') is False and obs.get('candidate_complete') is True:return 'golf_delivery_lost','reject this ablation; optional-shape coupling is NOT disproved'
    if obs.get('same_first_failure') is True:return 'early_joint_failure_persists_after_verified_early_change','optional-shape removal insufficient; thumb/approach/execution explanation remains'
    return None,'failure substitution, missing delivery or insufficiently distinct observation'


def decision_chain(spec,obs,reference_handoff,candidate_handoff,history=()):
    outcome,mechanism=classify(obs)
    d=discrimination(spec['discrimination'],{'paired_observed_mechanism_outcome':outcome})
    h=assess_handoff(reference_handoff,candidate_handoff,obs.get('comparable'))
    entry=dict(batch=obs['batch'],complete_batch=obs.get('complete_batch',False),arrivals=obs.get('arrivals'),changed_commands=obs.get('changed_commands'),first_failure=first_physical_failure(obs.get('physical_events',[])),joint_failure=obs.get('candidate_joint_failure'),discrimination=d,handoff=h)
    decision=decide([*history,entry])
    if obs.get('comparable') is False:
        decision=dict(decision,research_action='redesign_comparison',next_method='randomized_layout_effect_with_within_run_motion_audit',reason='unmatched initial inputs cannot be repaired by repeated counterfactual replay; require separately powered layout-level strategy comparison')
    elif not obs.get('changed_commands') or obs.get('sufficient_motion_lead') is False:
        decision=dict(decision,research_action='audit_upstream_coverage',next_method='replan_golf_approach_and_capture_pose',reason='no timely physical intervention; do not infer mechanism falsification')
    return dict(observation=obs,H001_outcome=outcome,H001_discrimination=d,mechanism_interpretation=mechanism,handoff=h,entry=entry,next_experiment=decision)


def handoff(r):
    stages=r.get('physical_stages',[]);conf=r.get('confirmations',[None]*4)
    if len(stages)<3:return None
    golf=stages[1];delivered=conf[1] is not None
    return dict(object_identity=delivered,possession=True if golf.get('measured_carry_lift_spans') else None,successor_entered=stages[2].get('entry') is not None,retained_previous=r.get('first_ball_retained_through_second'),completed_before_deadline=delivered and conf[1]<1190)


def compare_pair(a,b,rules):
    ra=read(SP/'records'/f'golf27_{a["id"]}.json');rb=read(SP/'records'/f'golf27_{b["id"]}.json')
    runa=LAB/'runs'/a['run_id'];runb=LAB/'runs'/b['run_id']
    loga=lines(runa/'audit/attempt27_layers.jsonl');logb=lines(runb/'audit/attempt27_layers.jsonl');g=lines(runb/'audit/golf27_layers.jsonl')
    changes=[v for v in g if v.get('changed_final_indices')];f=None if not changes else changes[0]['tick']
    pre=prefix(loga,logb,f,rules['prefix_q_rad']);obs=dict(batch='G001',complete_batch=True,pair_layout=a['episodes'][0],comparable=pre['comparable'],prefix=pre,first_final_command_tick=f,arrivals=sum(v.get('arrived',False) for v in g),changed_commands=len(changes),admission_counts=dict(Counter((v.get('report') or {}).get('decision','not_reached') for v in g)),candidate_joint_event=rb.get('joint_event_success'),candidate_complete=rb.get('status')=='complete',reference_delivered=ra.get('confirmations',[None,None])[1] is not None,candidate_delivered=rb.get('confirmations',[None,None])[1] is not None,candidate_joint_failure=rb.get('joint60')=='fail',sufficient_motion_lead=None,same_first_failure=None,physical_events=[])
    ja=ra.get('joint60_data',{}).get('first_formal');jb=rb.get('joint60_data',{}).get('first_formal')
    if jb:obs['physical_events']=[dict(id=b['id']+':first_formal',kind='joint_limit:'+jb['joint'],phase='measured_task_window',physics_step=jb['physics_step'],is_failure=True)]
    if ja and jb:obs['same_first_failure']=ja['joint']==jb['joint'] and abs(ja['physics_step']-jb['physics_step'])<=rules['failure_timing_physics_steps']
    pa=SP/'series'/f'golf27_{a["id"]}.npz';pb=SP/'series'/f'golf27_{b["id"]}.npz'
    if pa.exists() and pb.exists() and f is not None and logb:
        xa,xb=dict(np.load(pa)),dict(np.load(pb));n=min(len(xa['q60']),len(xb['q60']));names=logb[0]['names'];diff=abs(xa['q60'][:n]-xb['q60'][:n]);start=3*f
        groups={'direct_distal':[i for i,name in enumerate(names) if name in {f'right_finger{k}_joint{j}' for k in range(2,6) for j in (3,4)}],'untouched_thumb':[i for i,name in enumerate(names) if name.startswith('right_finger1_')],'wrist':[i for i,name in enumerate(names) if 'wrist_' in name and not name.startswith('L_')]}
        motion={}
        for key,idx in groups.items():
            historical=float(diff[:start,idx].max()) if start else 0.;threshold=max(rules['motion_rad'],historical+rules['noise_margin_rad']);onset=sustained_first(diff[start:,idx].max(1)>threshold,rules['motion_persistence_physics_steps'])
            motion[key]=dict(first_physics_step=None if onset is None else start+onset,threshold_rad=threshold,pre_intervention_max_rad=historical)
        faults=[v['physics_step'] for v in (ja,jb) if v];end=min(faults) if faults else (3*rb['confirmations'][1]-1 if rb.get('confirmations',[None,None])[1] is not None else None)
        onset=motion['direct_distal']['first_physics_step'];obs.update(motion=motion,sufficient_motion_lead=None if end is None else onset is not None and onset+rules['minimum_motion_lead_physics_steps']<=end)
        obs['direct_and_thumb_peaks_rad']={}
        for key,idx in groups.items():
            values={}
            for label,xx,rr in [('reference',xa,ra),('candidate',xb,rb)]:
                confirmation=rr.get('confirmations',[None,None])[1]
                cut=len(xx['ex60']) if confirmation is None else min(len(xx['ex60']),3*confirmation)
                values[label]=dict(through_confirmation_rad=float(xx['ex60'][:cut,idx].max()),end_step=cut-1,delivered=confirmation is not None,full_rad=float(xx['ex60'][:,idx].max()))
            obs['direct_and_thumb_peaks_rad'][key]=values
        obs['first_fault_joint_replaced']=bool(ja and jb and ja['joint']!=jb['joint'])
    obs['first_ball_response_difference_tick']=None
    signal_paths=[SP/'signals'/f'{c["run_id"]}_{c["episodes"][0]}.npz' for c in (a,b)]
    if f is not None and all(path.exists() for path in signal_paths):
        ca=np.load(signal_paths[0])['C'][:,1];cb=np.load(signal_paths[1])['C'][:,1];length=min(len(ca),len(cb));delta=np.linalg.norm(ca[:length]-cb[:length],axis=1)
        threshold=max(rules['ball_motion_m'],float(delta[:f].max())+rules['ball_motion_m'] if f else 0.)
        onset=sustained_first(delta[f:]>threshold,rules['ball_motion_persistence_ticks'])
        obs['first_ball_response_difference_tick']=None if onset is None else f+onset
        obs['ball_response_threshold_m']=threshold
        obs['ball_response_scope']='paired physical response only if prefix comparable; otherwise descriptive layout-level difference'
    return obs,ra,rb


def update_batch(batch_id):
    batch=read(SP/'batches'/f'{batch_id}.json');cards=batch['cards'];scores={r['card_id']:r for r in lines(SP/'results.jsonl')}
    if any(c['id'] not in scores or not (SP/'records'/f'golf27_{c["id"]}.json').exists() for c in cards):return dict(state='awaiting_complete_batch')
    pairs=[]
    for layout in batch['layouts']:
        a=next(c for c in cards if c['episodes']==[layout] and c['arm']=='A');b=next(c for c in cards if c['episodes']==[layout] and c['arm']=='B')
        obs,ra,rb=compare_pair(a,b,batch['plan']['preregistration']);pairs.append(decision_chain(batch['plan']['H001'],obs,handoff(ra),handoff(rb)))
    outcomes={p['H001_outcome'] for p in pairs};common=next(iter(outcomes)) if len(outcomes)==1 else None
    # A pair is not a batch. Pass exactly one aggregate entry for the four-run batch.
    d=discrimination(batch['plan']['H001']['discrimination'],{'paired_observed_mechanism_outcome':common})
    hvalues=[p['handoff']['value'] for p in pairs];h=dict(value=None if None in hvalues else any(hvalues))
    entry=dict(batch=batch_id,complete_batch=True,arrivals=sum(p['observation']['arrivals'] for p in pairs),changed_commands=sum(p['observation']['changed_commands'] for p in pairs),first_failure=next((p['entry']['first_failure'] for p in pairs if p['entry']['first_failure']),None),joint_failure=any(p['entry']['joint_failure'] is True for p in pairs),discrimination=d,handoff=h)
    decision=decide([entry]);mismatch=any(p['observation']['comparable'] is False for p in pairs)
    if mismatch:decision=dict(decision,research_action='redesign_comparison',next_method='randomized_layout_effect_with_within_run_motion_audit',reason='prefix mismatch; no mechanistic counterfactual claimed')
    records=[read(SP/'records'/f'golf27_{c["id"]}.json') for c in cards]
    legal=[r for r in records if len(r.get('stage_exposure',[]))>1 and r['stage_exposure'][1].get('entered_compliant') is True]
    result=dict(batch=batch_id,pairs=pairs,entry=entry,next_experiment=decision,denominators=dict(allocated=len(cards),joint_success=sum(r.get('joint_event_success') is True for r in records),joint_unknown=sum(r.get('joint_event_success') is None for r in records),compliant_golf_arrivals=len(legal),joint_success_after_legal_arrival=sum(r.get('joint_event_success') is True for r in legal)),four_run_table=[dict(card=c['id'],arm=c['arm'],layout=c['episodes'][0],**scores[c['id']],joint_event=records[i].get('joint_event_success')) for i,c in enumerate(cards)],input_hashes={str(SP/'records'/f'golf27_{c["id"]}.json'):sha(SP/'records'/f'golf27_{c["id"]}.json') for c in cards})
    with mutex():
        dest=SP/'batch_reviews'/f'{batch_id}.json'
        if dest.exists():
            if read(dest)!=result:raise ValueError('Immutable batch review changed; explicit new revision required')
        else:write(dest,result)
    return result
