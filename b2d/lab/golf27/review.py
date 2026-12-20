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
    existing=[row for row in lines(SP/'results.jsonl') if row['card_id']==cid]
    if existing:
        expected=dict(run_id=c['run_id'],episode=c['episodes'][0],source_hash=c['source_hash'],parameters=c['parameters'])
        if len(existing)!=1 or any(existing[0].get(key,value)!=value for key,value in expected.items()):
            raise LabError('Conflicting score identity')
        return existing[0]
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
    dest=SP/'records'/f'golf27_{cid}.json'
    with mutex():
        if not dest.exists():
            try:
                if list((run/'recordings').rglob('*.hdf5')):extract(run,c['episodes'][0])
                audit_record(dict(card=cid,study='golf27',run=run.name,layout=c['episodes'][0],aliases=[cid],registration=c,score=row))
            except Exception as error:
                if not dest.exists():
                    write(dest,dict(card=cid,study='golf27',run=run.name,layout=c['episodes'][0],score=row,
                        status='audit_error',error=repr(error),joint_event_success=None))
        record=read(dest)
        expected=dict(card=cid,run=c['run_id'],layout=c['episodes'][0],score=row)
        if any(record.get(key,value)!=value for key,value in expected.items()):raise LabError('Conflicting audit identity or score')
        series=SP/'series'/f'golf27_{cid}.npz'
        details_path=SP/'joint_records'/f'golf27_{cid}.json'
        if record.get('status')!='audit_error' and series.exists() and not details_path.exists():
            try:
                details=joint_details(dict(np.load(series)),read(run/f"audit/layout_episode_{c['episodes'][0]:06d}.json"),record.get('confirmations',[None,None])[1])
                write(details_path,dict(card=cid,joints=details))
            except Exception as error:
                write(details_path,dict(card=cid,status='audit_error',joints=None,error=repr(error)))
    update_batch(c['batch'])
    return dict(row,joint_event_success=record.get('joint_event_success'),joint_audit_status=record.get('status'))


def harvest_complete(card):
    path=SP/'records'/f"golf27_{card['id']}.json"
    if not path.exists():return False
    record=read(path)
    if record.get('card')!=card['id'] or record.get('run')!=card['run_id']:
        raise LabError('Conflicting audit identity')
    score=_score(card['id'])
    if record.get('score',score)!=score:raise LabError('Conflicting audit score')
    return (record.get('status')=='audit_error' or
        not (SP/'series'/f"golf27_{card['id']}.npz").exists() or
        (SP/'joint_records'/f"golf27_{card['id']}.json").exists())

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
    from .decisions import first_physical_failure, assess_handoff, handoff, discrimination, decide, next_action, mechanism_key
    if not len(cards)==len(records)==len(telemetry):raise LabError('Incomplete card/evidence pairing')
    arms={card.get('arm') for card in cards}
    target_arm=plan.get('target_arm','B' if 'B' in arms else next(iter(arms)) if len(arms)==1 else None)
    declared=plan.get('discrimination',{}).get('registered_before_observation') is True
    per_run=[]
    for card,record,observed in zip(cards,records,telemetry):
        specification=plan.get('candidates',{}).get(card.get('arm'),{})
        targeted=target_arm is not None and card.get('arm')==target_arm
        prediction=specification.get('load_prediction',plan.get('load_prediction') if targeted else None)
        if prediction is None and targeted and 'measured close with no ball lift or sustained comotion' in plan.get('early_falsifiers',[]):
            prediction=plan.get('preferred_hypothesis')
        matches=(specification.get('parameters',card.get('parameters'))==card.get('parameters') and
            specification.get('sha256',card.get('candidate_hash'))==card.get('candidate_hash'))
        matches=matches and record.get('card',card['id'])==card['id'] and record.get('run',card.get('run_id'))==card.get('run_id')
        scope=dict(arm=card.get('arm'),source_hash=card.get('source_hash'),candidate_hash=card.get('candidate_hash'),
            parameters=card.get('parameters'),prediction=prediction)
        refutations=[];executed_failures=[]
        first_fault=record.get('joint60_data',{}).get('first_formal')
        for attempt in observed.get('attempts',[]):
            close=attempt.get('measured_closure_ticks',[]);lift=attempt.get('trial_lift_ticks',[])
            failures=[event for event in attempt.get('physical_events',[]) if event.get('attempt')==attempt['attempt']]
            if (attempt.get('measured_motion') or 0)>0:
                failure=first_physical_failure(failures)
                onset=attempt.get('motion_onset_step')
                if failure and onset is not None and onset+2<=failure['physics_step']:
                    executed_failures.append(dict(failure,attempt=attempt['attempt']))
            evidence=first_physical_failure([event for event in failures if event.get('kind')=='empty_lift'])
            compliant=record.get('joint60')=='pass' or (evidence is not None and first_fault is not None and first_fault['physics_step']>evidence['physics_step'])
            if (declared and matches and specification and scope['source_hash'] and prediction and
                attempt['attempt'] not in (None,'unresolved') and close and lift and min(close)<min(lift) and
                attempt.get('empty_lift') is True and evidence is not None and compliant and
                3*min(lift)-1<=evidence['physics_step']<=3*max(lift)-1):
                refutations.append(dict(card=card['id'],attempt=attempt['attempt'],scope=scope,
                    assertion=prediction,evidence=evidence))
        failure=first_physical_failure(observed.get('physical_events',[]))
        per_run.append(dict(card=card['id'],scope=scope,matches=matches,targeted=targeted and matches,
            first_failure=failure,single_refutation=bool(refutations),refutations=refutations,
            executed_failures=executed_failures,attempts=observed.get('attempts',[]),
            arrivals=observed.get('arrivals'),measured_motion=observed.get('measured_motion'),
            coverage_complete=observed.get('coverage_complete') is True,
            terminal_known=record.get('status')=='complete'))
    selected=[row for row in per_run if row['targeted']]
    distribution=Counter(':'.join(str(part) for part in row['first_failure']['signature']) for row in selected if row['first_failure'])
    gains=[]
    for reference,candidate,comparable in comparisons or []:
        if not per_run[candidate]['targeted'] or per_run[reference]['targeted'] or not per_run[reference]['matches']:continue
        if cards[reference].get('episodes')!=cards[candidate].get('episodes'):continue
        gains.append(assess_handoff(handoff(records[reference]),handoff(records[candidate]),comparable))
    gain=next((row for row in gains if row['value'] is True),None)
    if gain is None:gain=next((row for row in gains if row['value'] is False),dict(value=None,reason='no comparable prefix and successor record'))
    outcomes={'executed_empty_lift' if row['single_refutation'] else row['first_failure']['signature'][0] if row['first_failure'] else None for row in selected}
    outcome=next(iter(outcomes)) if len(outcomes)==1 and all(row['coverage_complete'] for row in selected) else None
    discriminated=discrimination(plan.get('discrimination'),{'batch_outcome':outcome})
    entry=dict(batch=plan.get('id','unregistered_offline'),complete_batch=bool(selected) and all(row['terminal_known'] for row in selected),
        coverage_complete=bool(selected) and all(row['coverage_complete'] for row in selected),
        arrivals=None if not selected or any(row['arrivals'] is None for row in selected) else sum(row['arrivals'] for row in selected),
        measured_motion=None if not selected or any(row['measured_motion'] is None for row in selected) else sum(row['measured_motion'] for row in selected),
        history_scope=dict(arm=target_arm,mechanism=mechanism_key(plan),domain=plan.get('domain'),
            predictions=sorted({row['scope']['prediction'] for row in selected if row['scope']['prediction']})),
        failure_distribution=dict(distribution),per_run_failures=selected,
        executed_failure_distribution=dict(Counter(':'.join(str(part) for part in failure['signature'])
            for row in selected for failure in row['executed_failures'])),
        single_refutation=any(row['single_refutation'] for row in selected),
        refutations=[refutation for row in selected for refutation in row['refutations']],
        domain=plan.get('domain','this executed grasp configuration'),return_to=plan.get('return_to','localization_following_or_contact_support'),
        dependents=plan.get('dependents',[]),joint_failure=any(record.get('joint60')=='fail' for record,row in zip(records,per_run) if row['targeted']),
        new_explanation=discriminated.get('value'),discrimination=discriminated,handoff=gain)
    decision=decide([*history,entry])
    return dict(entry=entry,per_run=per_run,refuted_assertions=[refutation for row in per_run for refutation in row['refutations']],history_decision=decision,
        next_experiment=dict(action=next_action(decision,discriminated),missing_evidence=decision.get('missing_evidence',[]),return_to=decision.get('return_to')))


def repair_missing_history():
    """Finish durable predecessor reviews before any admission or dispatch."""
    settled={row['card_id'] for row in lines(SP/'results.jsonl')}
    for path in sorted((SP/'batches').glob('*.json')):
        batch=read(path);bid=batch['id']
        if not (SP/'batch_reviews'/f'{bid}.json').exists():continue
        if all(card['id'] in settled for card in batch['cards']):update_batch(bid)


def update_batch(bid):
    from .segment_analysis import telemetry, command_rows
    from .decisions import prefix, mechanism_key
    batch=read(SP/'batches'/f'{slug(bid)}.json')
    from .state import record_history
    cards=batch['cards'];dest=SP/'batch_reviews'/f'{bid}.json'
    paths=[SP/'records'/f"golf27_{card['id']}.json" for card in cards]
    plan=dict(batch['plan'],id=bid)
    plan['mechanism_key']=mechanism_key(plan)
    if dest.exists():
        result=read(dest)
        expected={card['id']:sha(path) for card,path in zip(cards,paths) if path.exists()}
        if result.get('batch')!=bid or len(expected)!=len(cards) or result.get('input_hashes')!=expected:
            raise LabError('Frozen batch review inputs changed')
        record_history(bid,result['entry'],dest,plan['mechanism_key'])
        return result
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
    historical=[read(path) for path in sorted((SP/'auto_history').glob('*.json'))]
    history=[row['entry'] for row in historical if mechanism_key(dict(mechanism_key=row['mechanism']))==plan['mechanism_key']]
    result=review_records(cards,records,observed,plan,history,comparisons)
    result.update(batch=bid,input_hashes={card['id']:sha(path) for card,path in zip(cards,paths)},telemetry=observed)
    with mutex():
        if dest.exists() and read(dest)!=result:raise LabError('Conflicting batch review')
        if not dest.exists():write(dest,result)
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
