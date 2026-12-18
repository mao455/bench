"""Append-only choices and allocations, using the original reserve/snapshot chain."""
from datetime import datetime
import contextlib, fcntl, sqlite3, time
from b2d.lab.core import *
from b2d.lab.reach27.state import live_pids
SP=study_path('attempt27')
CANDIDATES=PROJECT/'research/work/attempt27/B/rep1'

@contextlib.contextmanager
def mutex():
    with (SP/'ledger.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);yield

def budget():
    a=read(SP/'authorization.json');end=datetime.fromisoformat(a['deadline']).timestamp()
    cards=lines(SP/'experiments.jsonl')
    return dict(started_at=a['started_at'],deadline=end,remaining_wall_s=max(0,end-time.time()),reserved=len(cards),reserved_steps=sum(c['steps'] for c in cards),training_steps=0)

def candidate_hash(path):
    if path is None:return 'official_ACT_unmodified'
    p=within(path,CANDIDATES,True)
    return digest({str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts})

def verify_tools():
    from b2d.lab.reach27.state import verify_tools as parent_verify
    parent=parent_verify()
    return dict(parent=parent,attempt27=digest({str(p.relative_to(PROJECT)):sha(p) for p in (PROJECT/'b2d/lab/attempt27').glob('*.py')}))

def family(method):
    return digest({k:method[k] for k in ('goal','first_failure','decision','inputs','freedoms','ownership','assumptions','trigger')})

def eligibility(method,evidence):
    """Evidence changes eligibility independently of display name or run identifier."""
    key=family(method);reasons=[]
    from .research_loop import mechanism_key
    semantic=mechanism_key(method)
    relevant=[e for e in evidence if e.get('family')==key or e.get('mechanism_key')==semantic]
    groups={e['batch']:e for e in relevant if e.get('complete_batch')}
    tail=list(groups.values())[-2:]
    if len(tail)==2 and all(e.get('arrivals',0)==0 for e in tail):reasons.append('two complete groups did not reach the branch; backtrack to arrival')
    if len(tail)==2 and all(e.get('effective',False) and not e.get('new_discrimination',False) and not e.get('handoff_progress',False) for e in tail) and tail[0].get('first_failure')==tail[1].get('first_failure'):reasons.append('two effective groups repeat first failure without discrimination or handoff')
    if any(e.get('severe_unexplained_joint_anomaly') for e in relevant):reasons.append('unexplained joint anomaly: reference allowed, deployment qualification revoked')
    return dict(family=key,eligible=not reasons,reasons=reasons,priority='upstream_execution' if any(e.get('severe_unexplained_joint_anomaly') for e in relevant) else 'box_preservation' if any(e.get('final_box_tip') for e in relevant) else 'arrival' if any('did not reach' in s for s in reasons) else 'comparative_control',visual_benefit_attributable=not any(e.get('visual_command_changes')==0 for e in relevant))

def select(spec):
    required=('id','options','chosen','evidence','without_new_evidence_next','outcomes_change_next','common_result','fork','prediction','order','hard_stop')
    for k in required:
        if k not in spec:raise LabError('Selection missing '+k)
    if (SP/'selections'/f"{slug(spec['id'])}.json").exists():raise LabError('Immutable selection exists')
    from .problems import validate_selection
    problem_evidence=read(SP/'problem_evidence.json')
    frozen_evidence=SP/'evidence_snapshots'/(sha(SP/'problem_evidence.json')+'.json')
    if not frozen_evidence.exists():write(frozen_evidence,problem_evidence)
    spec=dict(spec,discovery=validate_selection(spec,problem_evidence),problem_snapshot=str(frozen_evidence.relative_to(PROJECT)))
    spec['evidence']=[str(frozen_evidence.relative_to(PROJECT)) if x=='runs/lab/studies/attempt27/problem_evidence.json' else x for x in spec['evidence']]
    proof={p:sha(within(PROJECT/p,PROJECT,True)) for p in spec['evidence']}
    ev=lines(SP/'evidence.jsonl');assess={o['name']:eligibility(o['method'],ev) for o in spec['options']}
    for name in spec['chosen']:
        if name not in assess:raise LabError('Unknown selected method')
        option=next(o for o in spec['options'] if o['name']==name)
        from .qualification import first400_assessment
        prefix_assessment=first400_assessment(spec,option)
        if not assess[name]['eligible'] and option.get('role') not in ('frozen_reference','AA') and not prefix_assessment:raise LabError('Suspended method: '+str(assess[name]['reasons']))
    spec=dict(spec,time=time.time(),evidence_hashes=proof,eligibility=assess)
    with mutex():
        write(SP/'selections'/f"{spec['id']}.json",spec);append(SP/'selections.jsonl',spec)
    return spec

def next_layout(count=1):
    with sqlite3.connect('file:'+str(LAB/'registry.sqlite')+'?mode=ro',uri=True) as db:
        used={x[0] for x in db.execute('select episode from samples where task=? and split=?',('27','paired'))}
    for p in (LAB/'studies').glob('*/assessments.jsonl'):
        for a in lines(p):
            if a.get('split','paired')=='paired':used.update(a.get('episodes',[]))
    lo,hi=protocol()['splits']['paired']
    for start in range(lo,hi-count+2):
        if all(i not in used for i in range(start,start+count)):return list(range(start,start+count))
    raise LabError('Development layouts exhausted')

def preregister(spec):
    verify_tools();selection=read(SP/'selections'/f"{spec['selection']}.json")
    with mutex():
        if any(c['id']==spec['id'] for c in lines(SP/'experiments.jsonl')):raise LabError('Immutable card exists')
        option=next(o for o in selection['options'] if o['name']==spec['option'])
        if option['name'] not in selection['chosen']:raise LabError('Option not selected')
        role=spec['role']
        current=eligibility(option['method'],lines(SP/'evidence.jsonl'))
        from .qualification import first400_assessment
        prefix_assessment=role=='assessment' and first400_assessment(selection,option)
        if not current['eligible'] and role not in ('AA','frozen_reference') and not prefix_assessment:
            raise LabError('Latest evidence suspended selected method; reselect with a concrete changed action: '+str(current['reasons']))
        if prefix_assessment and candidate_hash(spec['candidate'])!=selection['qualification']['candidate_hash']:raise LabError('Qualification candidate code changed')
        for name,h in spec.get('prediction_sources',{}).items():
            if sha(within(PROJECT/name,PROJECT/'b2d/lab/attempt27',True))!=h:raise LabError('Prospective source drift')
        if role not in ('AA','frozen_reference','intervention','assessment','retry'):raise LabError('Invalid experimental role')
        candidate=spec['candidate'];h=candidate_hash(candidate)
        if candidate and Path(candidate).name!=option['name']:raise LabError('Selected option and candidate disagree')
        if spec.get('prospective_sidecar') and spec.get('prediction_sha256')!=sha(PROJECT/'b2d/lab/attempt27/service.py'):raise LabError('Prediction source not frozen')
        if role=='intervention':
            d=read(PROJECT/spec['divergence'])
            if d.get('candidate_hash')!=h or not d.get('legal_inputs_only') or not d.get('actual_offline_command_divergence'):raise LabError('Missing genuine frozen offline behavioral divergence')
        if budget()['remaining_wall_s']<1800:raise LabError('Not enough reserved maximum run time')
        if len(spec['episodes'])!=1 or spec.get('steps',1190)!=1190:raise LabError('One worker, continuous full episodes only')
        if spec['id'] not in selection['order']:raise LabError('Not in locked batch order')
        rid=time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]
        reserve('attempt27','27','paired',spec['episodes'],'B',digest([h,spec['id']]),rid)
        snap=snapshot(candidate)
        c=dict(spec,divergence_sha256=sha(PROJECT/spec['divergence']) if role=='intervention' else None,run_id=rid,candidate_hash=h,snapshot=str(snap),source_hash=snap.name,tools=verify_tools(),selection_sha256=sha(SP/'selections'/f"{spec['selection']}.json"),weight_hashes=read(Path(candidate)/'act_component.json')['files'] if candidate else {},scoring_hashes={str(p.relative_to(PROJECT)):sha(p) for p in [PROJECT/'b2d/lab/attempt27/review.py',PROJECT/'b2d/lab/choice27/joints.py',PROJECT/'b2d/lab/skill27/evaluation.py',PROJECT/'b2d/lab/solve27/evaluation.py',PROJECT/'configs/research/choice27/joint-audit-v1.json']},time=time.time(),steps=1190,split='paired',allocated_steps=1190,allocated_episodes=1)
        append(SP/'experiments.jsonl',c);write(SP/'cards'/f"{c['id']}.json",c)
        register('attempt27_card',c['id'],SP/'cards'/f"{c['id']}.json",'reserved',{'study':'attempt27','run_id':rid})
        return c

def unfinished():
    done={r['card_id'] for r in lines(SP/'results.jsonl')}
    return [c for c in lines(SP/'experiments.jsonl') if c['id'] not in done]

def status():
    pending=unfinished();return dict(budget=budget(),pending=[dict(card=c['id'],run=c['run_id'],pids=live_pids(LAB/'runs'/c['run_id'])) for c in pending],completed=len(lines(SP/'results.jsonl')))

def next_action():
    pending=unfinished()
    if not pending and (SP/'FINAL_RECEIPT.json').exists():
        sealed=read(SP/'FINAL_RECEIPT.json')
        return dict(action='stop',reason=sealed['reason'],budget=budget(),final_report='docs/research/attempt27/published/FINAL_REPORT.md',clock_reset=False)
    if not pending:
        choices=lines(SP/'choices_after_evidence.jsonl');selections=lines(SP/'selections.jsonl');evidence=lines(SP/'evidence.jsonl')
        current=selections[-1] if selections else None
        options=[] if current is None else [dict(name=o['name'],role=o.get('role'),**eligibility(o['method'],evidence)) for o in current['options']]
        latest=choices[-1] if choices else None
        return dict(action='select',reason='Use completed evidence; do not repeat a suspended behavior',
                    recommendation=None if latest is None else latest.get('selected_next'),
                    evidence_update=latest,options=options)
    c=pending[0];run=LAB/'runs'/c['run_id'];return dict(action='monitor' if live_pids(run) else 'harvest' if run.exists() else 'run',card=c['id'])

def render():
    return status()
