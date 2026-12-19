"""As-of-batch evidence scopes; later batches cannot repair an earlier verdict."""
from b2d.lab.core import PROJECT,read,write,sha,LabError
from b2d.lab.handoff27.research_loop import decide
from .state import SP
from .decision_scope import scope

def as_of(rows,bid):
    limit=int(bid[1:4])
    return [r for r in rows if int(r['batch'][1:4])<=limit]

def review(bid):
    source=SP/'batch_reviews'/f'{bid}.json';r=read(source)
    rows=as_of([read(p) for p in sorted((SP/'auto_history').glob('*.json'))],bid)
    rows=[x for x in rows if x['mechanism']==r['mechanism']];entries=[];changes=[]
    for row in rows:
        if sha(PROJECT/row['source'])!=row['source_sha256']:raise LabError('Immutable review drift')
        effective,change=scope(row['entry']);entries.append(effective)
        if change:changes.append(dict(batch=row['batch'],**change))
    entry,change=scope(r['entry']);result=dict(batch=bid,version=2,source=str(source.relative_to(PROJECT)),source_sha256=sha(source),scope_function_sha256=sha(PROJECT/'b2d/lab/golf27/decision_scope.py'),as_of_function_sha256=sha(PROJECT/'b2d/lab/golf27/decision_scope_v2.py'),
        entry=entry,change=change,history=dict(history_batches=[x['batch'] for x in rows],entries=entries,changes=changes,original_decision=decide([x['entry'] for x in rows]),effective_decision=decide(entries)),
        research_direction='repair_experiment_coverage_or_build_capture_controller' if entry.get('arrivals')==0 else r['next_experiment']['action'],physical_mechanism_verdict='unknown' if entry.get('arrivals')==0 else 'retain original comparability limits',
        allocation_effect='use scoped_admission with verified timely production command evidence; no blind repetition of an untriggered method')
    dest=SP/'decision_scopes_v2'/f'{bid}.json'
    if dest.exists() and read(dest)!=result:raise LabError('Versioned derived scope changed')
    if not dest.exists():write(dest,result)
    return result

if __name__=='__main__':
    import sys
    r=review(sys.argv[1]);print(r['batch'],r['history']['history_batches']);print(r['history']['original_decision']);print(r['history']['effective_decision'])
