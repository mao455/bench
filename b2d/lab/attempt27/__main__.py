import argparse,json
from . import state
from b2d.lab.core import read
p=argparse.ArgumentParser();p.add_argument('operation',choices=['status','next','select','register','run','harvest','resume','monitor']);p.add_argument('argument',nargs='?');a=p.parse_args()
if a.operation=='status':result=state.status()
elif a.operation=='next':result=state.next_action()
elif a.operation=='select':result=state.select(read(a.argument))
elif a.operation=='register':result=state.preregister(read(a.argument))
elif a.operation in ('run','monitor'):
 from . import runner
 result=(runner.execute if a.operation=='run' else runner.monitor)(a.argument)
elif a.operation=='harvest':
 from .review import harvest
 result=harvest(a.argument)
else:
 result=state.next_action()
 if result['action']=='harvest':
  from .review import harvest
  result=harvest(result['card'])
print(json.dumps(result,ensure_ascii=False,indent=2))
