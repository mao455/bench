"""Independent harvest: numerical solver flags never substitute for measured delivery."""
import operator,subprocess,sys,time,csv,os,fcntl,psutil
from collections import Counter
from b2d.lab.core import *
from .state import SP,mutex,live_pids,render

def release_eligible(measured_error_m,has_box,solver_success=None):
    return has_box and measured_error_m is not None and measured_error_m<.015

def engineering_verdict(q1,intersections,complete,participating_withdrawn):
    M='fail' if intersections else ('pass' if complete and participating_withdrawn else 'unknown')
    return dict(Q1=q1,M=M,Q1_and_M=q1=='pass' and M=='pass')

def retained_ordered_count(events):
    known=[e.get('first_stable_start') for e in events if e.get('first_stable_start') is not None]
    if any(a>=b for a,b in zip(known,known[1:])):return 0
    count=0
    for event in events:
        if event.get('first_stable_start') is None or event.get('last_10_good') is not True:break
        count+=1
    return count

def choose_action(history,horizon=1190):
    if any(x.get('intersection_episodes',0)>0 for x in history[-1:]):return '回溯','硬约束反例：回到抓姿/路径选择，保留原Q1'
    if len(history)>=2 and all(x.get('closed_episodes')==0 and x.get('visible_decisions',0)>0 for x in history[-2:]):return '回溯','连续两批未闭合，返回可改变接近/交接的父决策'
    if history and history[-1].get('max_ordered_stages',0)>1:return '继续','后续阶段已有独立稳定进入，继续检查整局和几何'
    if horizon==1190 and history and history[-1].get('later_policy_decisions',0)>0 and history[-1].get('max_ordered_stages',0)<=1:return '回溯','后续控制已执行但没有第二球交付；检查接管和释放的上游选择'
    if history and history[-1].get('Q1_and_M_count',0)>0:return '继续','有实测交付，需检验保留能力与新布局'
    return '换法','未建立下游收益，按首故障选择上游干预'

def next_decision(card,history,judgment):
    metrics=history[-1] if history else {}
    if card.get('category')=='five_new_basis':
        qualified=metrics.get('episodes')==5 and metrics.get('Q1_count',0)>=4 and metrics.get('Q1_and_M_count',0)>=4
        if qualified:return '考核','同版连续五新布局同时满足原Q1与工程门槛，锁定二十新布局',f".envs/policy/bin/python -m b2d.lab.reach27.assessment begin {card['id']}"
        return '回溯','连续五新布局尚未同时满足原Q1与工程门槛，按实测首故障回开发',card['on_refute']
    kind,reason=choose_action(history,horizon=card.get('steps',1190))
    command=card['on_refute'] if judgment['verdict']=='refuted' or kind=='回溯' else card.get('on_support',card['on_refute'])
    return kind,reason,command

def predicate(spec,metrics):
    if spec['metric']=='full_strict_count' and metrics.get('full_strict_unknown_count',0):
        value=metrics.get('full_strict_count',0);unknown=metrics['full_strict_unknown_count'];op={'>=':operator.ge,'<=':operator.le,'==':operator.eq}[spec['op']];possibilities={op(value+i,spec['value']) for i in range(unknown+1)}
        if len(possibilities)>1:return dict(verdict='unknown',metric=spec['metric'],observed=value,unknown_episodes=unknown,reason='Original native success may end before the recorded pre-action strict stable window; do not infer strict failure or pass')
        return dict(verdict='supported' if possibilities.pop() else 'refuted',metric=spec['metric'],observed=value,unknown_episodes=unknown,predicted=spec)
    if metrics.get('native_evidence_missing_count',0) and spec['metric'] in ('max_retained_ordered_stages','max_ordered_stages','full_native_count','full_strict_count'):return dict(verdict='unknown',metric=spec['metric'],reason='Native trajectory or terminal result missing; cannot infer measured failure from absent evidence')
    if spec['metric']=='intersection_episodes' and metrics.get('geometry_unknown_count',0):return dict(verdict='unknown',metric=spec['metric'],reason='Some geometry windows are unverified')
    value=metrics.get(spec['metric'])
    if value is None:return dict(verdict='unknown',metric=spec['metric'],reason='所需原始量缺失')
    hit={'>=':operator.ge,'<=':operator.le,'==':operator.eq}[spec['op']](value,spec['value'])
    return dict(verdict='supported' if hit else 'refuted',metric=spec['metric'],observed=value,predicted=spec)

def _harvest(cid):
    c=read(SP/'cards'/f'{cid}.json');done=[r for r in lines(SP/'results.jsonl') if r['card_id']==cid]
    if done:return dict(already_harvested=c['run_id'])
    run=LAB/'runs'/c['run_id']
    if any(pid!=os.getpid() for pid in live_pids(run)):raise LabError('Run still active, cannot harvest')
    if not (run/'manifest.json').exists():raise LabError('Run manifest missing; preserve allocation and investigate')
    status=read(run/'status.json');m=read(run/'manifest.json')
    if m['card_id']!=cid or m['candidate_hash']!=c['candidate_hash']:raise LabError('Version/card mismatch')
    verify_snapshot(Path(m['snapshot']))
    from b2d.lab.skill27.evaluation import audit_run
    try:
        summary=audit_run(run)
    except Exception as e:
        summary={'episodes':[],'error':repr(e)};write(run/'audit/reach27_audit_error.json',summary)
    from b2d.video import convert_directory
    if (run/'recordings').exists() and not (run/'videos/index.json').exists():
        try:
            videos=convert_directory(run/'recordings',run/'videos')
            for v in videos:v.update(source_sha256=sha(v['source']),run_id=run.name,candidate_hash=c['candidate_hash'])
            write(run/'videos/index.json',videos)
        except Exception as e:write(run/'audit/video_error.json',dict(error=repr(e)))
    out=[]
    for ep in c['episodes']:
        gp=SP/'geometry'/f'{run.name}_{ep}.json'
        proc=subprocess.run([str(PROJECT/'.envs/policy/bin/python'),'-m','b2d.lab.reach27.geometry',run.name,str(ep)],cwd=PROJECT,capture_output=True,text=True)
        (run/f'audit/reach27_geometry_{ep}.log').write_text(proc.stdout+proc.stderr)
        g=read(gp) if gp.exists() else dict(M='unknown',geometry='unknown',error='Geometry subprocess failed')
        # Only log parsing is shared, not policy execution or target construction.
        ev=[];block=-1;last=-1
        for line in (run/'policy.log').read_text(errors='replace').splitlines():
            try:e=json.loads(line)
            except ValueError:continue
            if 'skill_event' not in e:continue
            if e['tick']<last:block+=1
            if block<0:block=0
            last=e['tick']
            if block==ep-c['episodes'][0]:ev.append(e)
        dec=[e for e in ev if e['skill_event']=='decision'];trans=[e for e in ev if e['skill_event']=='transition']
        native=next((e for e in summary.get('episodes',[]) if e['episode']==ep),{});p=native.get('prefix',{})
        phases=Counter(e['mode'] for e in dec);first_fault='none' if p.get('Q1')=='pass' and g.get('M')=='pass' else 'not_reached'
        if g.get('anomaly_ticks',0):first_fault='self_intersection'
        elif p.get('Q1')!='pass':
            first_fault='no_closure' if not phases.get('close') else ('no_release' if not phases.get('release') else p.get('reason','unknown'))
        release=next((e['tick'] for e in trans if e.get('next_mode')=='release'),None)
        import numpy as np
        transport=[float(np.linalg.norm(np.array(e['palm'])-np.array(e['goal']))) for e in dec if e['mode']=='transport' and e.get('goal')]
        starts=[e.get('first_stable_start') for e in native.get('strict_audit',{}).get('events',[])]
        ordered=0;previous=-1
        for start in starts:
            if start is None or start<=previous:break
            ordered+=1;previous=start
        if c['steps']==1190 and p.get('Q1')=='pass' and not native.get('strict_success') and first_fault!='self_intersection':first_fault=f'ball_{ordered+1}_not_delivered'
        first_frames=g.get('frames',[])[:400]
        from .prefix_engineering import verdict as prefix_verdict
        try:
            import h5py
            layout=read(run/f'audit/layout_episode_{ep:06d}.json')
            with h5py.File(next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as source:prefix_engineering=prefix_verdict(layout,source['action/commanded'][:400],g)
        except Exception as error:prefix_engineering=dict(M='unknown',reason=repr(error))
        first_M=prefix_engineering['M']
        full_M='fail' if g.get('geometry')=='intersection' else 'unknown'
        row=dict(prefix_engineering=prefix_engineering,retained_ordered_stages=retained_ordered_count(native.get('strict_audit',{}).get('events',[])),ordered_stages=ordered,later_policy_decisions=sum(e['mode']=='act_downstream' or e['mode'].startswith('second_') for e in dec),first_prefix_M=first_M,M_scope='first400 measured window; full self geometry reported separately and final all-ball withdrawal unknown',card_id=cid,run=run.name,episode=ep,split=c['split'],category=c['category'],version=Path(c['candidate']).name if c['candidate'] else 'P0',candidate_hash=c['candidate_hash'],steps=c['steps'],G360=p.get('G360'),Q1=p.get('Q1','unknown'),Q1_reason=p.get('reason',summary.get('error','missing')),M=g.get('M','unknown') if c['steps']==400 else first_M,M_full=full_M if c['steps']==1190 else 'not_evaluated',Q1_and_M=p.get('Q1')=='pass' and (g.get('M')=='pass' if c['steps']==400 else first_M=='pass'),first_fault=first_fault,geometry=g.get('geometry'),anomaly_ticks=g.get('anomaly_ticks'),phases=dict(phases),closed=bool(phases.get('close')),released=release is not None,release_tick=release,visible_decisions=sum(bool(e['visible']) for e in dec),changed_decisions=sum(e.get('actual_delta_rad',0)>1e-5 for e in dec),minimum_transport_error_mm=min(transport)*1000 if transport else None,full_native=native.get('native_success') if c['steps']==1190 else 'not_evaluated',full_strict=native.get('strict_success') if c['steps']==1190 else 'not_evaluated',full_strict_status=native.get('strict_status','unknown') if c['steps']==1190 else 'not_evaluated',geometry_evidence=str(gp.relative_to(PROJECT)))
        out.append(row)
    metrics=dict(episodes=len(out),native_evidence_missing_count=sum(r['full_native'] is None for r in out),max_retained_ordered_stages=max((r['retained_ordered_stages'] for r in out),default=0),max_ordered_stages=max((r['ordered_stages'] for r in out),default=0),full_native_count=sum(r['full_native'] is True for r in out),full_strict_count=sum(r['full_strict'] is True for r in out),full_strict_unknown_count=sum(r['full_strict_status']=='unknown' for r in out),later_policy_decisions=sum(r['later_policy_decisions'] for r in out),geometry_unknown_count=sum(r['geometry'] in (None,'unknown') for r in out),Q1_count=sum(r['Q1']=='pass' for r in out),M_count=sum(r['M']=='pass' for r in out),Q1_and_M_count=sum(r['Q1_and_M'] for r in out),intersection_episodes=sum(r['geometry']=='intersection' for r in out),closed_episodes=sum(r['closed'] for r in out),released_episodes=sum(r['released'] for r in out),visible_decisions=sum(r['visible_decisions'] for r in out))
    judgment=predicate(c['prediction'],metrics);kind,reason,nxt=next_decision(c,[x.get('metrics',{}) for x in lines(SP/'reviews.jsonl')]+[metrics],judgment)
    review=dict(card_id=cid,node=c['node'],freedom=c['freedom'],prediction=c['prediction'],judgment=judgment,metrics=metrics,first_fault=Counter(r['first_fault'] for r in out).most_common(1)[0][0],next_kind=kind,reason=reason,next_command=nxt,parent_decision=c['parent_decision'],proxy_only=(metrics['closed_episodes']==0 and metrics['visible_decisions']>0) or (c['steps']==1190 and metrics['later_policy_decisions']>0 and metrics['max_ordered_stages']<=1),score=f"Q1={metrics['Q1_count']}/{len(out)}，M={metrics['M_count']}/{len(out)}，Q1且M={metrics['Q1_and_M_count']}/{len(out)}",time=time.time())
    result=dict(card_id=cid,run_id=run.name,candidate_hash=c['candidate_hash'],rows=out,metrics=metrics,judgment=judgment,wall_seconds=status.get('wall_seconds'),time=time.time())
    with mutex():
        if any(r['card_id']==cid for r in lines(SP/'results.jsonl')):return dict(already_harvested=run.name)
        append(SP/'results.jsonl',result);append(SP/'reviews.jsonl',review)
        for row in out:append(SP/'episodes.jsonl',row)
        status['harvested']=True;write(run/'status.json',status)
        register('run',run.name,run,'completed' if status['state']=='executed' else status['state'],{k:m[k] for k in ('study','split','allocated_steps','allocated_episodes','condition')})
        render()
    return dict(card_id=cid,run_id=run.name,metrics=metrics,judgment=judgment,next_command=nxt)


def harvest(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id']
    if any(r['card_id']==cid for r in lines(SP/'results.jsonl')):return dict(already_harvested=c['run_id'])
    with (run/'harvest.lock').open('a') as lease:
        try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise LabError('Original harvest process still owns this run')
        if any(pid!=os.getpid() for pid in live_pids(run)):raise LabError('Run still active, cannot harvest')
        status=read(run/'status.json');status.update(owner_pid=os.getpid(),owner_created_at=psutil.Process(os.getpid()).create_time(),stage='harvesting');write(run/'status.json',status)
        import threading
        from b2d.lab.storage import heartbeat
        stop=threading.Event()
        def watch():
            while not stop.wait(30):heartbeat(run)
        watcher=threading.Thread(target=watch,daemon=True);watcher.start()
        try:return _harvest(cid)
        finally:
            stop.set();watcher.join(timeout=1)
            status=read(run/'status.json');status.pop('owner_pid',None);status.pop('owner_created_at',None);status['stage']='harvest_finished' if status.get('harvested') else 'harvest_interrupted';status['total_wall_seconds']=time.time()-status.get('started',time.time());write(run/'status.json',status)
