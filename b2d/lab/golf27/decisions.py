"""Evidence, comparable gains and falsifiable mechanisms; never dispatches work."""
import re
import numpy as np
from b2d.lab.core import digest, read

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
        left_rgb=x.get('rgb_sha256') or {name:camera.get('sha256') for name,camera in x.get('cameras',{}).items()}
        right_rgb=y.get('rgb_sha256') or {name:camera.get('sha256') for name,camera in y.get('cameras',{}).items()}
        if len(left_rgb)!=5 or len(right_rgb)!=5 or None in left_rgb.values() or None in right_rgb.values():return dict(comparable=None,reason='incomplete five RGB hashes',tick=t)
        if left_rgb!=right_rgb:return dict(comparable=False,reason='RGB mismatch',tick=t)
        if x.get('names')!=y.get('names'):return dict(comparable=False,reason='joint names mismatch',tick=t)
        if np.max(abs(np.asarray(x['q'])-y['q']))>threshold:return dict(comparable=False,reason='measured q mismatch',tick=t)
        if x.get('legal_controller_state_before_observe')!=y.get('legal_controller_state_before_observe'):return dict(comparable=False,reason='controller history mismatch',tick=t)
        if x.get('ACT_calls')!=y.get('ACT_calls') or x.get('ACT_output_model_order')!=y.get('ACT_output_model_order'):return dict(comparable=False,reason='ACT history/proposal mismatch',tick=t)
        if t<cutoff and np.max(abs(np.asarray(x['issued'])-y['issued']))>threshold:return dict(comparable=False,reason='earlier final command mismatch',tick=t)
    return dict(comparable=True,through_tick=cutoff,timing_tolerance_ticks=2,reason='same indexed input prefix; no temporal shifting used to conceal input differences')


def handoff(r):
    stages=r.get('physical_stages',[]);conf=r.get('confirmations')
    if conf is None or len(conf)!=4 or len(stages)<3:return None
    golf=stages[1];delivered=conf[1] is not None
    complete=r.get('status')=='complete'
    ordered=conf[0] is not None and delivered and conf[0]<conf[1]
    entry=stages[2].get('entry')
    return dict(complete=complete,object_identity=True if delivered else False if complete else None,
        possession=True if golf.get('measured_carry_lift_spans') or delivered else False if complete and golf.get('never_lifted20mm') is True else None,
        successor_entered=bool(delivered and entry>conf[1]) if entry is not None else False if complete else None,
        retained_previous=r.get('first_ball_retained_through_second'),
        compliant_second=False if delivered and not ordered else r.get('joint_event_success'),
        completed_before_deadline=conf[1]<1190 if delivered else False if complete else None)


def mechanism_key(method):
    def norm(v):
        if isinstance(v,str):
            value=re.sub(r'(?<![a-z])v\d+','v<number>',v.lower())
            return re.sub(r'(?<![A-Za-z])[-+]?\d+(?:\.\d+)?','<number>',value)
        if isinstance(v,list):return [norm(x) for x in v]
        if isinstance(v,dict):return {k:norm(x) for k,x in v.items()}
        return v
    if method.get('mechanism_key') is not None:
        return norm(method['mechanism_key'])
    return digest({k:norm(method.get(k)) for k in ['goal','decision','inputs','freedoms','ownership','assumptions']})


def first_physical_failure(events):
    observed=[e for e in events if e.get('is_failure') is True and e.get('proxy_only') is not True and isinstance(e.get('physics_step'),int)]
    if not observed:return None
    first=min(observed,key=lambda e:e['physics_step'])
    return dict(signature=[first['kind'],first.get('phase')],physics_step=first['physics_step'],event_id=first['id'],causal_decision=first.get('earliest_decision','unknown'),cause='unknown unless independently tested')


def discrimination(predictions,observation):
    """Only prospective, different predictions with an applicable observation count."""
    if not predictions or observation is None:return dict(value=None,reason='missing executable prospective alternatives or observation')
    if predictions.get('registered_before_observation') is not True:return dict(value=None,reason='retrospective hypothesis cannot become a prospective discrimination')
    key=predictions.get('observable');a=predictions.get('preferred_values');b=predictions.get('alternative_values')
    if a is None or b is None or set(a)==set(b):return dict(value=False,reason='competing explanations make no different recorded prediction')
    if key not in observation or observation[key] is None:return dict(value=None,reason='required observation unavailable')
    value=observation[key];pa=value in a;pb=value in b
    if pa==pb:return dict(value=False,verdict='both_supported' if pa else 'both_rejected',observation=value)
    return dict(value=True,verdict='reject_preferred' if pb else 'reject_alternative',observation=value,next_method=predictions.get('alternative_method') if pb else predictions.get('preferred_method'),nonarrival_counterexample=key=='arrived' and value is False)


def assess_handoff(reference,candidate,comparable):
    if comparable is not True or reference is None or candidate is None:return dict(value=None,reason='unmatched prefix or missing successor evidence')
    if reference.get('complete') is not True or candidate.get('complete') is not True:
        return dict(value=None,reason='truncated handoff evidence')
    from .review import intersection
    needed=['object_identity','possession','successor_entered','retained_previous','completed_before_deadline','compliant_second']
    reference_accepted=intersection(*(reference.get(key) for key in needed))
    candidate_accepted=intersection(*(candidate.get(key) for key in needed))
    gain=intersection(candidate_accepted,None if reference_accepted is None else not reference_accepted)
    return dict(value=gain,reference_accepted=reference_accepted,candidate_accepted=candidate_accepted)


def decide(history):
    if history:
        scope=history[-1].get('history_scope')
        history=[row for row in history if row.get('history_scope')==scope]
    groups={row['batch']:row for row in history}
    tail=list(groups.values())[-2:]
    result=dict(qualification_eligible=not any(row.get('joint_failure') is True for row in history),
        history_batches=[row['batch'] for row in tail],research_action='collect_or_audit_evidence',
        reason='missing completed, observable attempts',missing_evidence=[])
    current_scopes=[row['scope'] for row in tail[-1].get('per_run_failures',[])] if tail else []
    refuted=[dict(row,refutations=[item for item in row.get('refutations',[]) if item['scope'] in current_scopes])
        for row in tail if row.get('single_refutation') is True]
    refuted=[row for row in refuted if row['refutations']]
    if refuted:
        return dict(result,research_action='retract_mechanism',reason='executed observable attempt contradicts a necessary prediction',
                    return_to=refuted[-1].get('return_to','contact_or_entry'),domain=refuted[-1].get('domain'),
                    refuted_assertions=refuted[-1].get('refutations',[]),
                    invalidated_dependents=refuted[-1].get('dependents',[]))
    known=[row for row in tail if row.get('complete_batch') and row.get('coverage_complete') is True]
    if len(known)==2 and all(row.get('arrivals')==0 for row in known):
        return dict(result,research_action='backtrack_entry',return_to='entry_perception_upstream',reason='two fully observed batches never reached the intended branch')
    for row in tail[-1:]:
        if row.get('handoff',{}).get('value') is True:
            return dict(result,research_action='validate_successor_gain',reason='comparable measured handoff gain; independent validation required')
        evidence=row.get('discrimination',{})
        if evidence.get('value') is True:
            return dict(result,research_action='follow_discriminating_evidence',reason=evidence.get('verdict'),next_method=evidence.get('next_method'))
    if len(known)==2:
        signatures=[set(row.get('executed_failure_distribution',{})) for row in known]
        repeated=signatures[0]&signatures[1]
        executed=all((row.get('measured_motion') or 0)>0 for row in known)
        homogeneous=all(len(signature)==1 for signature in signatures)
        no_new=all(row.get('new_explanation') is False for row in known)
        if repeated and homogeneous and executed and no_new:
            return dict(result,research_action='backtrack_mechanism',return_to=known[-1].get('return_to','contact_or_execution'),reason='two executed observable batches repeat one failure without new explanatory evidence')
    if tail:
        missing=[]
        if any(row.get('coverage_complete') is not True for row in tail):missing.append('complete stage/command/response coverage')
        if any(row.get('handoff',{}).get('value') is None for row in tail):missing.append('comparable prefix and successor evidence')
        if any(not row.get('failure_distribution') for row in tail):missing.append('observable per-run failure or verified gain')
        if missing:return dict(result,research_action='resolve_unknown_offline',missing_evidence=missing,reason='unknown cannot support zero-arrival or mechanism rejection')
    return result


def next_action(history_decision,discrimination=None):
    action=history_decision.get('research_action','collect_or_audit_evidence')
    if action=='follow_discriminating_evidence':
        return history_decision.get('next_method') or action
    return action


def qualification(records):
    independent=[row for row in records if row.get('split')=='validation' and row.get('frozen') is True and not row.get('used_for_selection')]
    groups={}
    for row in independent:groups.setdefault(row.get('source_hash'),{})[row['layout']]=row
    return any(version and len(rows)>=6 and sum(row.get('native') is True and row.get('strict') is True for row in rows.values())>=4 for version,rows in groups.items())


def validate_abandonment(spec):
    rule=spec.get('abandon_if',{})
    if not rule.get('observable') or not rule.get('possible_values') or not rule.get('alternative_method'):raise ValueError('State a possible observation that abandons the preferred explanation for another method')
    if rule['alternative_method']==spec.get('method'):raise ValueError('All outcomes retain the same method')
    current=spec.get('mechanism_key');alternative=rule.get('alternative_mechanism_key')
    if current is None or alternative is None or mechanism_key(dict(mechanism_key=current))==mechanism_key(dict(mechanism_key=alternative)):
        raise ValueError('Renaming or tuning the same mechanism is not an alternative')
    return rule
