"""Observed evidence, not arrival or a method description, determines backtracking."""
import re
from b2d.lab.core import digest


def mechanism_key(method):
    def norm(v):
        if isinstance(v,str):return re.sub(r'(?<![A-Za-z])[-+]?\d+(?:\.\d+)?','<number>',v.lower())
        if isinstance(v,list):return [norm(x) for x in v]
        if isinstance(v,dict):return {k:norm(x) for k,x in v.items()}
        return v
    # A prefilled failure label or a renamed numerical trigger cannot reset history.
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
    needed=['object_identity','possession','successor_entered','retained_previous','completed_before_deadline']
    if any(reference.get(k) is None or candidate.get(k) is None for k in needed):return dict(value=None,reason='handoff conditions missing')
    r=all(reference[k] for k in needed);c=all(candidate[k] for k in needed)
    return dict(value=c and not r,reference_accepted=r,candidate_accepted=c)


def decide(history):
    groups={r['batch']:r for r in history if r.get('complete_batch')}
    tail=list(groups.values())[-2:]
    qualified=not any(r.get('joint_failure') is True for r in history)
    out=dict(qualification_eligible=qualified,history_batches=[r['batch'] for r in tail],research_action='collect_or_audit_evidence',reason='insufficient comparable batches')
    if len(tail)==2 and all(r.get('arrivals')==0 for r in tail):return dict(out,research_action='backtrack_entry',reason='two complete batches never reached the intended branch')
    if any(r.get('discrimination',{}).get('value') is True for r in tail):
        d=next(r['discrimination'] for r in reversed(tail) if r.get('discrimination',{}).get('value') is True)
        return dict(out,research_action='follow_discriminating_evidence',reason=d.get('verdict'),next_method=d.get('next_method'))
    if any(r.get('handoff',{}).get('value') is True for r in tail):return dict(out,research_action='validate_successor_gain',reason='actual comparable handoff improved; whole-task qualification remains separate')
    if len(tail)==2:
        failures=[r.get('first_failure') for r in tail]
        same=all(f is not None for f in failures) and tuple(failures[0]['signature'])==tuple(failures[1]['signature'])
        effective=all(isinstance(r.get('changed_commands'),int) and r['changed_commands']>0 and isinstance(r.get('arrivals'),int) and r['arrivals']>0 for r in tail)
        no_discrimination=all(r.get('discrimination',{}).get('value') is False for r in tail)
        no_gain=all(r.get('handoff',{}).get('value') is False for r in tail)
        if same and effective and no_discrimination and no_gain:return dict(out,research_action='backtrack_mechanism',reason='two reached and changed batches repeat measured first failure without discrimination or successor gain')
    if any(r.get('discrimination',{}).get('value') is None or r.get('handoff',{}).get('value') is None or r.get('first_failure') is None for r in tail):return dict(out,research_action='resolve_unknown_offline',reason='unknown is neither a negative result nor evidence for continued parameter tuning')
    return out


def validate_abandonment(spec):
    rule=spec.get('abandon_if',{})
    if not rule.get('observable') or not rule.get('possible_values') or not rule.get('alternative_method'):raise ValueError('State a possible observation that abandons the preferred explanation for another method')
    if rule['alternative_method']==spec.get('method'):raise ValueError('All outcomes retain the same method')
    current=spec.get('mechanism_key');alternative=rule.get('alternative_mechanism_key')
    if current is None or alternative is None or current==alternative:raise ValueError('Renaming or tuning the same mechanism is not an alternative')
    return rule
