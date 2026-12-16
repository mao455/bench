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

def strict_audit(task,recording,scene=None):
    # 12/34 expose evidence-window and annotation interfaces without pretending that tilt proves handoff.
    if str(task)!='27':return {'status':'unknown','reason':'Requires verified hand ownership/contact and ordered event annotations','task':str(task),'required_events':protocol()['audit']['task'+str(task)],'annotation_schema':{'event':'string','start_s':'number','end_s':'number','status':'pass|fail|unknown','evidence':'path+hash','reviewer':'string'}}
    if recording is None:return {'status':'unknown','reason':'No original object trajectory recording'}
    taskcfg=yaml.safe_load(Path(scene or PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text())
    events=[]
    with h5py.File(recording,'r') as f:
        for stage in taskcfg['metrics']['stages']:
            zone=next(c for c in stage['success_condition']['conditions'] if c['type']=='object_in_container_zone');oid=zone['object'];cid=zone['container']
            if f'objects/{oid}/pose_world' not in f:return {'status':'unknown','reason':'Missing object states'}
            obj=f[f'objects/{oid}/pose_world'][:];container=f[f'objects/{cid}/pose_world'][:];vel=f[f'objects/{oid}/lin_vel_world'][:]
            inside=[];upright=[]
            for op,cp in zip(obj,container):
                R=rot(cp[3:]);world=op[:3]+rot(op[3:])@np.array(zone['object_center_offset']);local=R.T@(world-cp[:3])-np.array(zone['container_center_offset'])
                inside.append(bool(np.all(local>=zone['zone_lo']) and np.all(local<=zone['zone_hi'])))
                upright.append(float((R@np.array([0,1,0]))[2])>=np.cos(np.deg2rad(30)))
            inside=np.array(inside);stable=inside & np.array(upright) & (np.linalg.norm(vel,axis=1)<.05)
            first=first_stable(stable);exits=np.flatnonzero(inside[:-1]&~inside[1:])+1
            events.append({'stage':stage['id'],'object':oid,'first_stable_policy_tick':first,'first_stable_s':None if first is None else first/20,'entry_exit_ticks':exits.tolist(),'stable_at_end':bool(len(stable)>=10 and stable[-10:].all()),'max_height_delta_m':float(np.max(obj[:,2])-obj[0,2]),'below_initial_by_10cm':bool(np.any(obj[:,2]<obj[0,2]-.1))})
    ticks=[x['first_stable_policy_tick'] for x in events]
    if any(x is None for x in ticks):status='fail';reason='At least one required stable entry not observed'
    elif len(set(ticks))<4:status='unknown';reason='Simultaneous entries do not establish order'
    elif ticks!=sorted(ticks):status='fail';reason='Required order violated'
    elif not all(x['stable_at_end'] for x in events):status='fail';reason='Final stable state absent'
    else:status='pass';reason='Four ordered stable entries and final retention verified at 20 Hz'
    return {'status':status,'reason':reason,'events':events,'window_s':.5,'sample_hz':20,'quaternion':'wxyz','source_sha256':sha(recording),'limits':'20 Hz sampling may miss sub-frame bounces; no continuous contact inference'}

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
        strict=strict_audit(m['task'],recording)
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
