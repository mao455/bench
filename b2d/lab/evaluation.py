"""Read-only evaluator; simulator truth never enters the deployed policy."""
import collections,csv,json,time
from pathlib import Path
import numpy as np
import h5py,yaml
from .core import *

def rot(q):
    w,x,y,z=np.asarray(q,dtype=float);n=w*w+x*x+y*y+z*z
    if n<1e-12:raise ValueError('Invalid quaternion')
    s=2/n
    return np.array([[1-s*(y*y+z*z),s*(x*y-z*w),s*(x*z+y*w)],[s*(x*y+z*w),1-s*(x*x+z*z),s*(y*z-x*w)],[s*(x*z-y*w),s*(y*z+x*w),1-s*(x*x+y*y)]])
def first_stable(mask,window=10):
    count=0
    for i,v in enumerate(mask):
        count=count+1 if v else 0
        if count>=window:return i-window+1
    return None

def strict_audit(task,recording,scene=None,native=None,plan=None):
    if str(task)!='27':
        return {'status':'unknown','reason':'Requires verified hand ownership/contact and ordered event annotations','task':str(task),'required_events':protocol()['audit']['task'+str(task)],'annotation_schema':{'event':'string','start_s':'number','end_s':'number','status':'pass|fail|unknown','evidence':'path+hash','reviewer':'string'}}
    if native is None:
        return {'status':'unknown','reason':'Original native terminal evidence required','events':[]}
    return strict_recording(recording,native,plan)

def camera_audit(rows):
    expected=('cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right');issues=[]
    for r in rows:
        sources=r['source_frames']
        for n in expected:
            c=sources.get(n)
            if not c or not c.get('present') or c.get('black') or c.get('shape')!=[480,640,3] or c.get('dtype')!='uint8':issues.append({'episode':r['episode'],'physics_step':r['physics_step'],'camera':n,'detail':c})
    return {'samples':len(rows),'issues':issues[:100],'issue_count':len(issues),'timestamp_synchronization':'unmeasured','fallback_alias_risk':bool(issues),'source':'native capture hook before RPC aliases'}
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
        strict=strict_audit(m['task'],recording,native=r,plan=p)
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

def compare_runs(a,b):
    A=read(Path(a)/'audit/summary.json')['episodes'];B=read(Path(b)/'audit/summary.json')['episodes']
    ax={e['seed']:e for e in A};bx={e['seed']:e for e in B}
    if ax.keys()!=bx.keys():raise LabError('Pairing refuses missing samples','pairing_incomplete')
    table={'both_success':0,'old_only':0,'new_only':0,'both_failure':0}
    for key in ax:
        x,y=ax[key],bx[key]
        if x['layout_fingerprint']!=y['layout_fingerprint'] or x['full_budget']!=y['full_budget']:raise LabError('Paired layout/horizon mismatch','pairing_drift')
        label='both_success' if x['native_success'] and y['native_success'] else 'old_only' if x['native_success'] else 'new_only' if y['native_success'] else 'both_failure';table[label]+=1
    oldfail=table['new_only']+table['both_failure'];oldpass=table['both_success']+table['old_only']
    return {**table,'recovery':table['new_only']/oldfail if oldfail else None,'regression':table['old_only']/oldpass if oldpass else None,'n':len(ax),'inference':'Engineering paired sample only; no LLM causal conclusion'}


import sys

def triage(up, recording):
    up = Path(up).resolve()
    sys.path.insert(0, str(up))
    from success import condition_evaluator as ce, state_utils as su
    for module in (ce, su):
        if not Path(module.__file__).resolve().is_relative_to(up):
            raise ValueError("wrong upstream module")
    cfg = yaml.safe_load((up/"scenes/27_ball_box_loading.yaml").read_text())
    check = lambda node, state: ce.evaluate_condition_tree(node, state, {"dt": .05})
    first = lambda x: next((i for i, v in enumerate(x) if v), None)
    events = []
    with h5py.File(recording, "r") as f:
        n = int(f["meta/frame_count"][()])
        def read(obj, key, d):
            a = f[f"objects/{obj}/{key}"][:]
            if n < 1 or a.shape != (n, d) or not np.isfinite(a).all():
                raise ValueError(f"bad {obj} {key}")
            if d == 7 and (abs(np.linalg.norm(a[:, 3:], axis=1)-1) > .005).any():
                raise ValueError("invalid xyzw")
            return a
        for stage in cfg["metrics"]["stages"]:
            cond = stage["success_condition"]
            zone = next(v for v in cond["conditions"] if v["type"] == "object_in_container_zone")
            a, b = zone["object"], zone["container"]
            p, box = read(a, "pose_world", 7), read(b, "pose_world", 7)
            vel = read(a, "lin_vel_world", 3)
            xyz, inside, good = [], [], []
            for op, cp, v in zip(p, box, vel):
                s = {a:dict(pose_world=op, lin_vel_world=v), b:dict(pose_world=cp)}
                xyz.append(su.quat_rotate_vector(op, zone["object_center_offset"]))
                inside.append(bool(check(zone, s)))
                good.append(bool(check(cond, s)))
            dz = np.asarray(xyz)[:, 2] - xyz[0][2]
            windows = [all(good[t:t+10]) for t in range(n-9)]
            events.append(dict(stage=stage["id"], peak_dz_mm=round(float(dz.max())*1000, 2),
                peak_tick=int(dz.argmax()), first_above_20mm=first(dz >= .02),
                first_inside=first(inside), first_stable_start=first(windows),
                exits=[t for t in range(1,n) if inside[t-1] and not inside[t]],
                last_10_good=all(good[-10:]) if n >= 10 else None))
    return dict(file=str(recording), n=n, frames="pre-action, 20 Hz, zero-based",
                events=events, source="recorded states only, no native score")


def strict_recording(recording,native,plan):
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


def prefix_score(events,n,H=360,clearance=None):
    first=events[0]['first_stable_start']; g=first is not None and first+9<360
    base=dict(G360=g,H=H,n=n,Q1='not_evaluated',reason='prefix shorter than H+40')
    if n<H+40:return base
    starts=[e['first_stable_start'] for e in events]
    if first is None or first+9>=H:return dict(base,Q1='fail',reason='No first-ball stable window before H')
    if any(s is not None and s<first for s in starts[1:]):return dict(base,Q1='fail',reason='Wrong first stable order')
    if first in starts[1:]:return dict(base,Q1='unknown',reason='Simultaneous stable entry')
    if clearance is None:return dict(base,Q1='unknown',reason='Release/withdrawal and extended retention require independent geometry audit')
    return dict(base,**clearance)
