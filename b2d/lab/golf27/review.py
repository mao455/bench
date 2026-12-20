"""Isolated post-run scoring; never read by a controller."""
import os,subprocess,time,fcntl,threading
import numpy as np,h5py
from collections import Counter
from b2d.lab.core import *
from .state import SP,mutex,live_pids
from .joints import audit as joint_audit, joint_details


def intersection(*values):
    if any(value is False for value in values):return False
    if any(value is None for value in values):return None
    return True



def _score(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id']
    if any(r['card_id']==cid for r in lines(SP/'results.jsonl')):return dict(already_harvested=c['run_id'])
    if any(pid!=os.getpid() for pid in live_pids(run)):raise LabError('Run still active')
    if not (run/'status.json').exists():raise LabError('Not started; preserve reservation')
    with (run/'harvest.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        verify_snapshot(Path(c['snapshot']));status=read(run/'status.json')
        from b2d.lab.evaluation import audit_run
        from .audit import audit_first_ball
        try:
            audit_run(run);summary=read(run/'audit/summary.json')
            for episode in summary['episodes']:
                recording=next((run/'recordings').rglob(f"episode_{episode['episode']:06d}.hdf5"))
                episode['prefix']=audit_first_ball(recording,run/f"audit/layout_episode_{episode['episode']:06d}.json")
        except Exception as e:summary=dict(episodes=[],error=repr(e));write(run/'audit/scoring_error.json',summary)
        ep=c['episodes'][0];native=next((e for e in summary.get('episodes',[]) if e['episode']==ep),{});gp=SP/'geometry'/f'{run.name}_{ep}.json'
        if not gp.exists():
            from .geometry import audit_episode
            try:write(gp,audit_episode(run,ep))
            except Exception as error:write(gp,dict(M='unknown',geometry='unknown',error=repr(error)))
        g=read(gp) if gp.exists() else dict(M='unknown',geometry='unknown');prefix=native.get('prefix',{});engineering=dict(M='unknown')
        try:
            layout=read(run/f'audit/layout_episode_{ep:06d}.json')
            with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:engineering=verdict(layout,f['action/commanded'][:400],g)
            joints=joint_audit(run,ep,status.get('state')=='executed');write(run/'audit/joints.json',joints)
        except Exception as e:joints=dict(J400={'status':'unknown'},Jfull={'status':'unknown'},error=repr(e))
        events=native.get('strict_audit',{}).get('events',[]);ordered=0;last=-1
        for e in events:
            s=e.get('first_stable_start')
            if s is None or s<=last:break
            ordered+=1;last=s
        terminal_known=native.get('native_success') is not None
        settlement='complete' if terminal_known else 'audit_error' if summary.get('error') and status.get('state')=='executed' else 'interrupted' if status.get('simulator_pid') else 'deployment_failure'
        row=dict(card_id=cid,run_id=run.name,episode=ep,
            version=Path(c['candidate']).name if c['candidate'] else 'P0',role=c['role'],selection=c['selection'],
            native=native.get('native_success'),strict=native.get('strict_success'),strict_status=native.get('strict_status','unknown'),
            G360=prefix.get('G360'),Q1=prefix.get('Q1','unknown'),M=engineering['M'],
            ordered_stages=ordered if events or terminal_known else None,
            retained_stages=retained_ordered_count(events) if terminal_known else None,
            full_geometry=g.get('geometry','unknown'),J400=joints['J400']['status'],Jfull=joints['Jfull']['status'],
            wall_seconds=status.get('wall_seconds'),launch_failure=not terminal_known and status.get('simulator_pid') is None,
            settlement=settlement,terminal_known=terminal_known,time=time.time())
        known=lambda status:True if status=='pass' else False if status=='fail' else None
        row['Q1_M_J400']=intersection(*(known(row[key]) for key in ('Q1','M','J400')))
        row['native_strict_Jfull']=intersection(row['native'],row['strict'],known(row['Jfull']))
        row.update(source_hash=c['source_hash'],parameters=c['parameters'],
            protocol_version=c['binding']['protocol_version'],framework_version=c['binding']['framework_version'])
        with mutex():
            if any(r['card_id']==cid for r in lines(SP/'results.jsonl')):return dict(already_harvested=c['run_id'])
            append(SP/'results.jsonl',row);status.update(harvested=True,stage='harvest_finished');status.pop('owner_pid',None);status.pop('owner_created_at',None);write(run/'status.json',status)
            register('run',run.name,run,'completed' if status['state']=='executed' else status['state'],{'study':'golf27','split':'paired','allocated_steps':1190,'allocated_episodes':1,'condition':'B'})
        return row


def harvest(cid):
    """Resume joint/decision harvest even if official score was already appended."""
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id']
    if any(pid!=os.getpid() for pid in live_pids(run)):raise LabError('Run active')
    if not c.get('binding'):
        existing=SP/'records'/f'golf27_{cid}.json'
        if existing.exists():return read(existing)
        raise LabError('Historical card requires its matching isolated source reader')
    row=_score(cid)
    if 'already_harvested' in row:row=next(r for r in lines(SP/'results.jsonl') if r['card_id']==cid)
    from .signals import extract
    from .audit import audit_record
    from .review import update_batch
    dest=SP/'records'/f'golf27_{cid}.json'
    try:
        if dest.exists() and read(dest).get('status')!='audit_error':record=read(dest)
        else:
            if list((run/'recordings').rglob('*.hdf5')):extract(run,c['episodes'][0])
            record=audit_record(dict(card=cid,study='golf27',run=run.name,layout=c['episodes'][0],aliases=[cid],registration=c,score=row))
    except Exception as e:
        record=dict(card=cid,study='golf27',run=run.name,layout=c['episodes'][0],status='audit_error',error=repr(e),joint_event_success=None)
        write(dest,record)
    if record.get('status')!='audit_error':
        series=SP/'series'/f'golf27_{cid}.npz'
        if series.exists():
            try:
                details=joint_details(dict(np.load(series)),read(run/f"audit/layout_episode_{c['episodes'][0]:06d}.json"),record.get('confirmations',[None,None])[1])
                write(SP/'joint_records'/f'golf27_{cid}.json',dict(card=cid,joints=details))
            except Exception as error:
                record=dict(record,joint_detail_error=repr(error))
    update_batch(c['batch'])
    return dict(row,joint_event_success=record.get('joint_event_success'),joint_audit_status=record.get('status'))

def verdict(layout,commands,geometry):
    frames=geometry.get('frames',[])[:400]
    if any(row.get('intersections') for row in frames):return dict(M='fail',participating_hands=[],reason='measured nominal selfintersection')
    a=np.asarray(commands);names=layout['active_joint_names'];participants=[]
    if len(frames)!=400 or a.ndim!=2 or len(a)<400 or a.shape[1]!=len(names) or not np.isfinite(a[:400]).all():return dict(M='unknown',participating_hands=[],reason='incomplete measured prefix')
    for side in ('right','left'):
        ix=[names.index(n) for group in (side+'_arm',side+'_hand') for n in layout['groups'][group]]
        if np.max(abs(a[:400,ix]-a[0,ix]))>.03:participants.append(side)
    complete=bool(participants) and all(geometry.get('withdraw_ticks',{}).get(side) is not None for side in participants)
    return dict(M='pass' if complete else 'unknown',participating_hands=participants,withdraw_ticks=geometry.get('withdraw_ticks',{}),reason='all participating hands checked' if complete else 'participating withdrawal unverified')


def retained_ordered_count(events):
    known=[e.get('first_stable_start') for e in events if e.get('first_stable_start') is not None]
    if any(a>=b for a,b in zip(known,known[1:])):return 0
    count=0
    for event in events:
        if event.get('first_stable_start') is None or event.get('last_10_good') is not True:break
        count+=1
    return count



def review_records(cards,records,telemetry,plan,history=(),comparisons=None):
    from .decisions import first_physical_failure, assess_handoff, handoff, discrimination, decide, next_action
    per_run=[]
    for card,record,observed in zip(cards,records,telemetry):
        failure=first_physical_failure(observed.get('physical_events',[]))
        refuted=bool(observed.get('measured_closure_ticks') and observed.get('empty_lift') is True)
        per_run.append(dict(card=card['id'],first_failure=failure,single_refutation=refuted,
            arrivals=observed.get('arrivals'),measured_motion=observed.get('measured_motion',0),
            coverage_complete=observed.get('coverage_complete') is True,
            terminal_known=record.get('status')=='complete'))
    distribution=Counter(':'.join(str(part) for part in row['first_failure']['signature']) for row in per_run if row['first_failure'])
    gains=[]
    for reference,candidate,comparable in comparisons or []:
        gains.append(assess_handoff(handoff(records[reference]),handoff(records[candidate]),comparable))
    gain=next((row for row in gains if row['value'] is True),None)
    if gain is None:gain=next((row for row in gains if row['value'] is False),dict(value=None,reason='no comparable prefix and successor record'))
    kinds={row['first_failure']['signature'][0] for row in per_run if row['first_failure']}
    outcome='executed_empty_lift' if any(row['single_refutation'] for row in per_run) else next(iter(kinds)) if len(kinds)==1 and all(row['coverage_complete'] for row in per_run) else None
    discriminated=discrimination(plan.get('discrimination'),{'batch_outcome':outcome})
    entry=dict(batch=plan.get('id','unregistered_offline'),complete_batch=all(row['terminal_known'] for row in per_run),
        coverage_complete=bool(per_run) and all(row['coverage_complete'] for row in per_run),
        arrivals=None if any(row['arrivals'] is None for row in per_run) else sum(row['arrivals'] for row in per_run),
        measured_motion=None if any(row['measured_motion'] is None for row in per_run) else sum(row['measured_motion'] for row in per_run),
        failure_distribution=dict(distribution),per_run_failures=per_run,
        single_refutation=any(row['single_refutation'] for row in per_run),
        domain=plan.get('domain','this executed grasp configuration'),return_to=plan.get('return_to','localization_following_or_contact_support'),
        dependents=plan.get('dependents',[]),joint_failure=any(record.get('joint60')=='fail' for record in records),
        new_explanation=discriminated.get('value'),discrimination=discriminated,handoff=gain)
    decision=decide([*history,entry])
    return dict(entry=entry,per_run=per_run,history_decision=decision,
        next_experiment=dict(action=next_action(decision,discriminated),missing_evidence=decision.get('missing_evidence',[]),return_to=decision.get('return_to')))


def update_batch(bid):
    from .segment_analysis import telemetry, command_rows
    from .decisions import prefix, mechanism_key
    batch=read(SP/'batches'/f'{slug(bid)}.json')
    cards=batch['cards'];dest=SP/'batch_reviews'/f'{bid}.json'
    if dest.exists():return read(dest)
    paths=[SP/'records'/f"golf27_{card['id']}.json" for card in cards]
    if not all(path.exists() for path in paths):return dict(state='awaiting_evidence')
    records=[read(path) for path in paths]
    observed=[telemetry(card,record) for card,record in zip(cards,records)]
    comparisons=[]
    for reference,left in enumerate(cards):
        for candidate,right in enumerate(cards):
            if left.get('arm')!='A' or right.get('arm')!='B' or left['episodes']!=right['episodes']:continue
            cutoff=observed[candidate].get('first_command_tick')
            common=prefix(command_rows(LAB/'runs'/left['run_id'],left['episodes'][0]),command_rows(LAB/'runs'/right['run_id'],right['episodes'][0]),cutoff)
            comparisons.append((reference,candidate,common['comparable']))
    plan=dict(batch['plan'],id=bid)
    plan['mechanism_key']=mechanism_key(plan)
    historical=[read(path) for path in sorted((SP/'auto_history').glob('*.json'))]
    history=[row['entry'] for row in historical if mechanism_key(dict(mechanism_key=row['mechanism']))==plan['mechanism_key']]
    result=review_records(cards,records,observed,plan,history,comparisons)
    result.update(batch=bid,input_hashes={card['id']:sha(path) for card,path in zip(cards,paths)},telemetry=observed)
    write(dest,result)
    from .state import record_history
    record_history(bid,result['entry'],dest,plan['mechanism_key'])
    return result


import operator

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
