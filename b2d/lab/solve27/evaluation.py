"""Independent xyzw audit. No simulator truth reaches the policy process."""
from b2d.lab.evaluation import camera_audit
from b2d.lab.core import *
from .triage27 import triage
import collections
import numpy as np

def strict_audit(recording,native,plan):
    if recording is None:return {'status':'unknown','reason':'missing original trajectory','events':[]}
    try:r=triage(PROJECT/'data/Bench2Dex',recording)
    except Exception as exc:return {'status':'unknown','reason':str(exc),'events':[]}
    starts=[x['first_stable_start'] for x in r['events']]
    known=[x for x in starts if x is not None]
    complete=(r['n']>=1190 or bool(native['success'])) and r['n']==native.get('policy_query_count')
    if any(a>b for a,b in zip(known,known[1:])):status,reason='fail','Observed reverse first stable order'
    elif len(known)!=len(set(known)):status,reason='unknown','Simultaneous first stable entry'
    elif not complete:status,reason='unknown','Censored or missing tail; pre-action samples cannot be filled'
    elif len(known)<4:status,reason=('unknown','Native success but pre-action stable window incomplete') if native['success'] else ('fail','Full horizon without four stable entries')
    elif not all(x['last_10_good'] for x in r['events']):status,reason='fail','Final retention not demonstrated'
    elif not native['success']:status,reason='fail','Native success required'
    else:status,reason='pass','Native success, ordered ten-point windows and final retention'
    for x in r['events']:
        x['first_stable_policy_tick']=x['first_stable_start'];x['first_stable_confirm_tick']=None if x['first_stable_start'] is None else x['first_stable_start']+9
    return {**r,'status':status,'reason':reason,'complete_recording':complete,'quaternion':'xyzw','source_sha256':sha(recording),'limits':'pre-action 20 Hz; no contact inference; native scores are post-physics'}

def audit_run(run):
    run=Path(run);m=read(run/'manifest.json');p=m['plan'];trace=lines(run/'audit/action_trace.jsonl');native=[];seen=set()
    for f in sorted((run/'metrics').rglob('per_episode.jsonl')):
        for r in lines(f):
            ep=int(r['episode_index'])
            if ep in seen:raise LabError('Duplicate episode metric row','duplicate_episode')
            seen.add(ep);native.append(r)
    expected=set(range(p['start'],p['start']+p['episodes']))
    if seen!=expected:raise LabError('Missing or unexpected native episodes','missing_episode')
    grouped=collections.defaultdict(list)
    for r in trace:grouped[int(r['episode'])].append(r)
    result=[]
    for r in native:
        ep=int(r['episode_index']);rows=grouped[ep];keys=[x['physics_step'] for x in rows]
        if len(keys)!=len(set(keys)) or keys!=list(range(len(keys))):raise LabError('Duplicate or missing physics steps','action_trace_gap')
        expected_seed=p['namespace']+int(m['task'])*100000+ep-1
        if r.get('episode_seed',r.get('seed'))!=expected_seed:raise LabError('Actual seed mismatch','seed_mismatch')
        layout=read(run/f'audit/layout_episode_{ep:06d}.json');indices=layout['active_indices'];max_raw=0;max_mimic=0
        for x in rows:
            full=np.asarray(x['full_target']);raw=np.asarray(x['raw_action']).reshape(-1)
            if raw.size!=len(indices):raise LabError('Unexpected active action width')
            max_raw=max(max_raw,float(np.max(np.abs(full[indices]-raw))))
            for target,source,mult,offset in layout['mimic_rules']:max_mimic=max(max_mimic,abs(float(full[target]-full[source]*mult-offset)))
        if not rows or max_raw>1e-5 or max_mimic>1e-5:raise LabError('Action application or mimic mismatch','action_mismatch')
        recording=next(iter(sorted((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))),None)
        strict=strict_audit(recording,r,p)
        # Full-budget failure or native early stable-success are complete; short checks remain short.
        full=p['policy_steps']==protocol()['tasks'][m['task']]
        result.append({'episode':ep,'seed':expected_seed,'native_success':bool(r['success']),'strict_status':strict['status'],'strict_success':bool(r['success']) and strict['status']=='pass','lscr':r.get('latched_stage_completion_rate'),'stage_completion':r.get('stage_completion'),'stage_first_completion_step':r.get('stage_first_completion_step'),'policy_queries':r.get('policy_query_count'),'physics_steps':len(rows),'max_raw_target_error':max_raw,'max_mimic_error':max_mimic,'full_budget':full,'layout_fingerprint':digest(r.get('scene_generalization_sample')),'scene_generalization_sample':r.get('scene_generalization_sample'),'strict_audit':strict,'source_metrics':r})
    decisions=lines(run/'audit/decisions.jsonl');dt=[x['decision_rpc_dispatch_s'] for x in decisions if x['command']=='get_action_chunk']
    latency={'p50_s':float(np.percentile(dt,50)),'p95_s':float(np.percentile(dt,95)),'p99_s':float(np.percentile(dt,99)),'over_50ms_fraction':float(np.mean(np.array(dt)>.05))} if dt else None
    report={'run_id':m['id'],'episodes':result,'camera':camera_audit(lines(run/'audit/camera_trace.jsonl')),'decision_dispatch_latency':latency,'wire_rpc_latency':'not separately instrumented; official logs retained','official_score_eligible':p['official_score_eligible'],'evaluation_scope':p['evaluation_scope'],'protocol_match':p['protocol_match']}
    write(run/'audit/summary.json',report)
    for e in result:
        if any(x.get('episode')==e['episode'] for x in lines(run/'agent/outcomes.jsonl')):continue
        append(run/'agent/outcomes.jsonl',{'time':time.time(),'sample_key':digest([m['task'],e['seed']]),'episode':e['episode'],'native_success':e['native_success'],'strict_status':e['strict_status'],'producer':'separate evaluator process after policy execution'})
    return {'episodes':len(result),'native_successes':sum(e['native_success'] for e in result),'strict_passes':sum(e['strict_success'] for e in result),'camera_issues':report['camera']['issue_count']}
