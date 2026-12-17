"""Sequential, resumable queue of preregistered experiments; one inherited worker lease."""
from b2d.lab.core import *
from .runner import execute
from b2d.lab.storage import heartbeat

def run_cards(ids):
 from .tree import SP
 for cid in ids:
  card=next(c for c in lines(SP/'experiment_cards.jsonl') if c['id']==cid)
  results=[r for r in lines(SP/'results.jsonl') if r['card_id']==cid]
  if results:print(json.dumps({'skip_existing_card':cid,'results':[r['run_id'] for r in results]}),flush=True);continue
  args=dict(study='domain27',task='27',policy='candidate' if card['candidate'] else 'act',candidate=Path(card['candidate']) if card['candidate'] else None,split=card['split'],start=card['episodes'][0],episodes=len(card['episodes']),steps=card.get('steps'))
  while True:
   try:result=execute(**args);break
   except LabError as e:
    if e.kind!='worker_busy':raise
    heartbeat(SP);time.sleep(5)
  print(json.dumps({'card':cid,'run_id':result['run_id'],'state':result['state'],'audit':result.get('audit'),'seconds':result.get('wall_seconds')}),flush=True)
  if result['state']!='completed':raise LabError('Batch stops at infrastructure failure; inspect before retry')
if __name__=='__main__':
 import sys
 run_cards(sys.argv[1:])
