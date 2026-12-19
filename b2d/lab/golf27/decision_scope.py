"""Derived evidence scopes over immutable reviews, without a second research ledger.

An unreached branch can change experiment design. It cannot refute the physical
mechanism unless an explicit prospective arrival prediction was contradicted.
"""
import copy
from b2d.lab.core import PROJECT,read,write,sha,LabError
from b2d.lab.handoff27.research_loop import decide
from .state import SP

def scope(entry):
    effective=copy.deepcopy(entry);old=effective.get('discrimination',{});change=None
    if entry.get('arrivals')==0 and old.get('value') is True and old.get('nonarrival_counterexample') is not True:
        effective['discrimination']=dict(value=None,reason='no reached branch; no explicit prospective arrival prediction was contradicted',observed_execution=old.get('observation'),mechanism_verdict='unknown')
        change=dict(field='discrimination',original=old,effective=effective['discrimination'],scope='coverage/nonarrival may justify another design, not physical-mechanism rejection')
    return effective,change

def history(mechanism):
    original=[read(p) for p in sorted((SP/'auto_history').glob('*.json'))]
    relevant=[r for r in original if r['mechanism']==mechanism];effective=[];changes=[]
    for row in relevant:
        source=PROJECT/row['source']
        if sha(source)!=row['source_sha256']:raise LabError('Immutable review source drift')
        entry,change=scope(row['entry']);effective.append(entry)
        if change:changes.append(dict(batch=row['batch'],source=row['source'],source_sha256=row['source_sha256'],**change))
    return dict(history_batches=[r['batch'] for r in relevant],entries=effective,changes=changes,original_decision=decide([r['entry'] for r in relevant]),effective_decision=decide(effective))

def review(bid):
    source=SP/'batch_reviews'/f'{bid}.json';r=read(source);h=history(r['mechanism']);entry,change=scope(r['entry'])
    result=dict(batch=bid,source=str(source.relative_to(PROJECT)),source_sha256=sha(source),scope_function_sha256=sha(PROJECT/'b2d/lab/golf27/decision_scope.py'),entry=entry,change=change,history=h,
                research_direction='repair_experiment_coverage_or_build_capture_controller' if entry.get('arrivals')==0 else r['next_experiment']['action'],
                physical_mechanism_verdict='unknown' if entry.get('arrivals')==0 else 'retain original outcome limits; layout comparisons are not same-state counterfactuals',
                allocation_effect='no new simulation until a new candidate has a verified final-command opportunity; do not repeat the untriggered source trial')
    dest=SP/'decision_scopes'/f'{bid}.json'
    if dest.exists() and read(dest)!=result:raise LabError('Derived scope changed; explicit version required')
    if not dest.exists():write(dest,result)
    return result

if __name__=='__main__':
    import sys,json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k not in ['entry','history']},ensure_ascii=False));print(r['history']['original_decision']);print(r['history']['effective_decision'])
