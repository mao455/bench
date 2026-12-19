"""Isolated post-run scoring; never read by a controller."""
import os,subprocess,time,fcntl,threading
import numpy as np,h5py
from collections import Counter
from b2d.lab.core import *
from .state import SP,mutex,live_pids
from b2d.lab.choice27.joints import audit as joint_audit
from b2d.lab.reach27.prefix_engineering import verdict
from b2d.lab.reach27.review import retained_ordered_count

def _score(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id']
    if any(r['card_id']==cid for r in lines(SP/'results.jsonl')):return dict(already_harvested=c['run_id'])
    if any(pid!=os.getpid() for pid in live_pids(run)):raise LabError('Run still active')
    if not (run/'status.json').exists():raise LabError('Not started; preserve reservation')
    with (run/'harvest.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        verify_snapshot(Path(c['snapshot']));status=read(run/'status.json')
        from b2d.lab.skill27.evaluation import audit_run
        try:summary=audit_run(run)
        except Exception as e:summary=dict(episodes=[],error=repr(e));write(run/'audit/attempt27_error.json',summary)
        ep=c['episodes'][0];native=next((e for e in summary.get('episodes',[]) if e['episode']==ep),{});gp=SP/'geometry'/f'{run.name}_{ep}.json'
        if not gp.exists():
            proc=subprocess.run([str(PROJECT/'.envs/policy/bin/python'),'-m','b2d.lab.golf27.geometry',run.name,str(ep)],cwd=PROJECT,capture_output=True,text=True)
            (run/'audit/attempt27_geometry.log').write_text(proc.stdout+proc.stderr)
        g=read(gp) if gp.exists() else dict(M='unknown',geometry='unknown');prefix=native.get('prefix',{});engineering=dict(M='unknown')
        try:
            layout=read(run/f'audit/layout_episode_{ep:06d}.json')
            with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:engineering=verdict(layout,f['action/commanded'][:400],g)
            joints=joint_audit(run,ep,status.get('state')=='executed');write(run/'audit/attempt27_joints.json',joints)
        except Exception as e:joints=dict(J400={'status':'unknown'},Jfull={'status':'unknown'},error=repr(e))
        events=native.get('strict_audit',{}).get('events',[]);ordered=0;last=-1
        for e in events:
            s=e.get('first_stable_start')
            if s is None or s<=last:break
            ordered+=1;last=s
        row=dict(card_id=cid,run_id=run.name,episode=ep,version=Path(c['candidate']).name if c['candidate'] else 'P0',role=c['role'],selection=c['selection'],native=native.get('native_success'),strict=native.get('strict_success'),strict_status=native.get('strict_status','unknown'),G360=prefix.get('G360'),Q1=prefix.get('Q1','unknown'),M=engineering['M'],ordered_stages=ordered,retained_stages=retained_ordered_count(events),full_geometry=g.get('geometry','unknown'),J400=joints['J400']['status'],Jfull=joints['Jfull']['status'],wall_seconds=status.get('wall_seconds'),launch_failure=not bool(native),time=time.time())
        row['Q1_M_J400']=row['Q1']=='pass' and row['M']=='pass' and row['J400']=='pass';row['native_strict_Jfull']=row['native'] is True and row['strict'] is True and row['Jfull']=='pass'
        with mutex():
            if any(r['card_id']==cid for r in lines(SP/'results.jsonl')):return dict(already_harvested=c['run_id'])
            append(SP/'results.jsonl',row);status.update(harvested=True,stage='harvest_finished');status.pop('owner_pid',None);status.pop('owner_created_at',None);write(run/'status.json',status)
            register('run',run.name,run,'completed' if status['state']=='executed' else status['state'],{'study':'golf27','split':'paired','allocated_steps':1190,'allocated_episodes':1,'condition':'B'})
        return row


def harvest(cid):
    """Resume joint/decision harvest even if official score was already appended."""
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id']
    if any(pid!=os.getpid() for pid in live_pids(run)):raise LabError('Run active')
    row=_score(cid)
    if 'already_harvested' in row:row=next(r for r in lines(SP/'results.jsonl') if r['card_id']==cid)
    from .signals import extract
    from .audit import audit_record
    from .decisions import update_batch
    dest=SP/'records'/f'golf27_{cid}.json'
    try:
        if dest.exists() and read(dest).get('status')!='audit_error':record=read(dest)
        else:
            extract(run,c['episodes'][0])
            record=audit_record(dict(card=cid,study='golf27',run=run.name,layout=c['episodes'][0],aliases=[cid],registration=c,score=row))
    except Exception as e:
        record=dict(card=cid,study='golf27',run=run.name,layout=c['episodes'][0],status='audit_error',error=repr(e),joint_event_success=None)
        write(dest,record)
    if record.get('status')!='audit_error':
        from .postprocess import process
        process(record)
    update_batch(c['batch'])
    return dict(row,joint_event_success=record.get('joint_event_success'),joint_audit_status=record.get('status'))
