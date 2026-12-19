import argparse,json
from . import state
p=argparse.ArgumentParser();p.add_argument('operation',choices=['prepare','status','register','run','harvest','review','joints']);p.add_argument('card',nargs='?');a=p.parse_args()
if a.operation=='prepare':r=state.prepare()
elif a.operation=='status':r=state.status()
elif a.operation=='register':r=state.register_batch()
elif a.operation=='run':
 from .runner import execute
 r=execute(a.card)
elif a.operation=='harvest':
 from .review import harvest
 r=harvest(a.card)
elif a.operation=='review':
 from .decisions import update_batch
 r=update_batch(a.card or 'G001')
else:
 from .joints import main
 r=main()
print(json.dumps(r,ensure_ascii=False,indent=2))
