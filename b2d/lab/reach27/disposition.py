"""Cancel only an unstarted reserved card, retaining its original allocation."""
import time
from . import state as s

def cancel_reserved(cid,reason):
    if not reason.strip():raise s.LabError('Cancellation needs an evidence-based reason')
    s.verify_tools()
    with s.mutex():
        old=next((r for r in s.lines(s.SP/'dispositions.jsonl') if r['card_id']==cid),None)
        if old:return dict(old,already_recorded=True)
        c=s.read(s.SP/'cards'/f'{cid}.json')
        if (s.LAB/'runs'/c['run_id']).exists() or any(r['card_id']==cid for r in s.lines(s.SP/'results.jsonl')):raise s.LabError('Started/completed runs must be harvested, never canceled')
        row=dict(card_id=cid,run_id=c['run_id'],status='canceled_before_execution',reason=reason,time=time.time(),allocation_retained=True,allocated_episodes=c['allocated_episodes'],allocated_steps=c['allocated_steps'])
        s.append(s.SP/'dispositions.jsonl',row)
        s.register('reach27_card',cid,s.SP/'cards'/f'{cid}.json','canceled_before_execution',dict(study='reach27',run_id=c['run_id'],allocation_retained=True))
    s.render();return row
